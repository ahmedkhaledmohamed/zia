"""Real PostgreSQL rollback/concurrency checks in a disposable, unique schema.

Run with PYTHONPATH=backend/gateway ZIA_TEST_DATABASE_URL pointing to an isolated
local PostgreSQL database, then `python -m unittest discover -s backend/gateway/integration_tests`.
Unlike gateway/tests, this directory does not load the unit suite's DB stubs.
"""
import json
import os
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from uuid import uuid4

import psycopg
from psycopg import sql

DSN = os.getenv("ZIA_TEST_DATABASE_URL")


@unittest.skipUnless(DSN, "Set ZIA_TEST_DATABASE_URL for the isolated PostgreSQL checks")
class RetryPersistenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parsed = urlsplit(DSN)
        if parsed.hostname not in ("127.0.0.1", "localhost"):
            raise ValueError("Integration tests require a local disposable PostgreSQL database")
        cls.schema = "zia_retry_" + uuid4().hex
        with psycopg.connect(DSN, autocommit=True) as conn:
            conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(cls.schema)))
        query = dict(parse_qsl(parsed.query)); query["options"] = "-csearch_path=" + cls.schema
        cls.dsn = urlunsplit(parsed._replace(query=urlencode(query)))
        cls.old_url = os.environ.get("DATABASE_URL")
        os.environ["DATABASE_URL"] = cls.dsn.replace("postgresql://", "postgresql+psycopg://", 1)
        from gateway.store import artifacts, grocery_sessions
        cls.artifacts = artifacts
        cls.groceries = grocery_sessions

    @classmethod
    def tearDownClass(cls):
        with psycopg.connect(DSN, autocommit=True) as conn:
            conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(cls.schema)))
        if cls.old_url is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = cls.old_url

    def setUp(self):
        with psycopg.connect(self.dsn, autocommit=True) as conn:
            conn.execute("""
                DROP TABLE IF EXISTS grocery_sessions, ai_artifacts, user_profiles, household_members, user_memories CASCADE;
                CREATE TABLE ai_artifacts (id BIGSERIAL PRIMARY KEY,user_id BIGINT,artifact_type TEXT,title TEXT,payload JSONB,created_at TIMESTAMPTZ DEFAULT NOW());
                CREATE TABLE grocery_sessions (id BIGSERIAL PRIMARY KEY,user_id BIGINT,artifact_id BIGINT,status TEXT DEFAULT 'in_progress',started_at TIMESTAMPTZ DEFAULT NOW(),completed_at TIMESTAMPTZ,items JSONB,items_total INT,items_checked INT DEFAULT 0,auto_add_to_pantry BOOLEAN DEFAULT TRUE,store_name TEXT,notes TEXT);
                CREATE TABLE user_profiles (user_id BIGINT PRIMARY KEY,pantry JSONB DEFAULT '{"items":[]}',updated_at TIMESTAMPTZ DEFAULT NOW());
                CREATE TABLE household_members (household_id BIGINT,user_id BIGINT);
                CREATE TABLE user_memories (id BIGSERIAL PRIMARY KEY,user_id BIGINT,kind TEXT,key TEXT,value TEXT,expires_at TIMESTAMPTZ,created_at TIMESTAMPTZ DEFAULT NOW(),UNIQUE(user_id,key));
                CREATE OR REPLACE FUNCTION touch_user_profile(p_user_id BIGINT) RETURNS VOID AS $$
                BEGIN INSERT INTO user_profiles(user_id) VALUES(p_user_id) ON CONFLICT(user_id) DO NOTHING; END; $$ LANGUAGE plpgsql;
                INSERT INTO household_members VALUES(10,1),(10,2),(20,3);
                INSERT INTO user_profiles(user_id,pantry) VALUES(1,'{"items":[{"name":"rice","quantity":0.25,"unit":"cup"}]}'),(2,'{"items":[]}'),(3,'{"items":[]}');
            """)
        self.items = [{"name": "rice", "quantity": 0.75, "unit": "cup"},
                      {"name": "beans", "quantity": 1.5, "unit": "can"},
                      {"name": "salt", "quantity": None, "unit": ""}]

    def fetch(self, query, params=()):
        with psycopg.connect(self.dsn, autocommit=True) as conn:
            return conn.execute(query, params).fetchone()

    def pantry(self):
        return self.fetch("SELECT pantry FROM user_profiles WHERE user_id=1")[0]

    def start(self):
        return self.groceries.create_grocery_session(1, self.items, artifact_id=12)

    def concurrent(self, jobs):
        barrier = Barrier(len(jobs))
        def run(job):
            barrier.wait(timeout=10)
            return job()
        with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
            return list(pool.map(run, jobs))

    def test_same_save_key_concurrently_creates_one_artifact_and_memory(self):
        key = str(uuid4())
        payload = {"plan_text": "Synthetic dinner"}
        results = self.concurrent([lambda: self.artifacts.create_artifact(1, "meal_plan", "Dinner", payload, key) for _ in range(6)])
        self.assertEqual(len(set(results)), 1)
        self.assertEqual(self.fetch("SELECT count(*) FROM ai_artifacts")[0], 1)
        self.assertEqual(self.fetch("SELECT count(*) FROM user_memories")[0], 1)
        self.assertEqual(payload, {"plan_text": "Synthetic dinner"})
        self.assertEqual(self.artifacts.create_artifact(1, "meal_plan", "Dinner", payload, key), results[0])

    def test_reused_key_with_different_content_conflicts_and_other_user_is_separate(self):
        key = str(uuid4())
        first = self.artifacts.create_artifact(1, "meal_plan", "Dinner", {"x": 1}, key)
        with self.assertRaises(self.artifacts.ArtifactRequestConflict):
            self.artifacts.create_artifact(1, "meal_plan", "Dinner", {"x": 2}, key)
        other = self.artifacts.create_artifact(3, "meal_plan", "Dinner", {"x": 2}, key)
        self.assertNotEqual(first, other)
        self.assertIsNone(self.artifacts.get_artifact(first, 3))

    def test_concurrent_household_starts_reuse_one_trip(self):
        jobs = [lambda uid=uid: self.groceries.create_grocery_session(uid, self.items, artifact_id=12) for uid in [1, 2, 1, 2, 1, 2]]
        results = self.concurrent(jobs)
        self.assertEqual(len(set(results)), 1)
        self.assertEqual(self.fetch("SELECT count(*) FROM grocery_sessions")[0], 1)
        with self.assertRaises(self.groceries.ActiveSessionExists):
            self.groceries.create_grocery_session(2, self.items, artifact_id=13)

    def test_start_waits_for_a_finishing_trip_and_creates_a_new_one(self):
        sid = self.start()
        with ThreadPoolExecutor(max_workers=1) as pool:
            with psycopg.connect(self.dsn, autocommit=True) as conn, conn.transaction():
                conn.execute("SELECT id FROM grocery_sessions WHERE id=%s FOR UPDATE", (sid,))
                future = pool.submit(self.groceries.create_grocery_session, 1, self.items, 12)
                waiting = False
                deadline = time.monotonic() + 3
                while time.monotonic() < deadline and not future.done():
                    waiting = self.fetch("""SELECT count(*) FROM pg_stat_activity
                        WHERE wait_event_type='Lock' AND strpos(query,'SELECT id, artifact_id FROM grocery_sessions') > 0""")[0] > 0
                    if waiting:
                        break
                    time.sleep(.01)
                self.assertTrue(waiting, "A new start must wait for the locked active trip")
                conn.execute("UPDATE grocery_sessions SET status='completed' WHERE id=%s", (sid,))
            self.assertNotEqual(future.result(timeout=5), sid)
        self.assertEqual(self.fetch("SELECT count(*) FROM grocery_sessions WHERE status='in_progress'")[0], 1)

    def test_failed_save_rolls_back_and_the_same_operation_can_retry(self):
        key = str(uuid4())
        with psycopg.connect(self.dsn, autocommit=True) as conn:
            conn.execute("""CREATE OR REPLACE FUNCTION fail_save() RETURNS TRIGGER AS $$
                BEGIN RAISE EXCEPTION 'synthetic save failure'; END; $$ LANGUAGE plpgsql;
                CREATE TRIGGER save_failure BEFORE INSERT ON ai_artifacts FOR EACH ROW EXECUTE FUNCTION fail_save();""")
        with self.assertRaises(psycopg.errors.RaiseException):
            self.artifacts.create_artifact(1, "meal_plan", "Dinner", {}, key)
        self.assertEqual(self.fetch("SELECT count(*) FROM ai_artifacts")[0], 0)
        with psycopg.connect(self.dsn, autocommit=True) as conn:
            conn.execute("DROP TRIGGER save_failure ON ai_artifacts")
        self.artifacts.create_artifact(1, "meal_plan", "Dinner", {}, key)
        self.assertEqual(self.fetch("SELECT count(*) FROM ai_artifacts")[0], 1)

    def test_missing_amount_and_null_unit_do_not_become_one_item(self):
        original = self.pantry()
        sid = self.groceries.create_grocery_session(1, [{"name": "salt", "unit": None}])
        item = self.groceries.get_session(sid, 1)["items"][0]
        self.assertIsNone(item["quantity"])
        self.assertEqual(item["unit"], "")
        self.assertNotIn("error", self.groceries.check_item(sid, 1, "salt", unit=""))
        self.groceries.complete_session(sid, 1)
        self.assertEqual(self.pantry(), original)

    def test_concurrent_item_updates_do_not_overwrite_each_other(self):
        sid = self.start()
        with psycopg.connect(self.dsn, autocommit=True) as conn:
            conn.execute("""CREATE OR REPLACE FUNCTION slow_item_write() RETURNS TRIGGER AS $$
                BEGIN PERFORM pg_sleep(0.1); RETURN NEW; END; $$ LANGUAGE plpgsql;
                CREATE TRIGGER slow_items BEFORE UPDATE ON grocery_sessions FOR EACH ROW EXECUTE FUNCTION slow_item_write();""")
        results = self.concurrent([lambda: self.groceries.check_item(sid, 1, "rice", unit="cup"),
                                   lambda: self.groceries.check_item(sid, 2, "beans", unit="can")])
        self.assertTrue(all("error" not in result for result in results))
        session = self.groceries.get_session(sid, 1)
        self.assertEqual(session["items_checked"], 2)
        self.assertEqual([i["checked"] for i in session["items"]], [True, True, False])

    def test_concurrent_completion_and_lost_response_replay_add_stock_once(self):
        sid = self.start()
        self.groceries.check_item(sid, 1, "rice", unit="cup")
        self.groceries.check_item(sid, 1, "salt", unit="")
        results = self.concurrent([lambda: self.groceries.complete_session(sid, 1) for _ in range(6)])
        self.assertTrue(all(result["status"] == "completed" for result in results))
        self.assertTrue(all(result["items_added_to_pantry"] == ["rice"] for result in results))
        first = self.pantry()
        self.assertEqual(first["items"], [{"name": "rice", "quantity": 1.0, "unit": "cup"}])
        self.groceries.complete_session(sid, 1)  # The original response was lost.
        self.assertEqual(self.pantry(), first)

    def test_failure_after_pantry_write_rolls_back_both_changes(self):
        sid = self.start()
        self.groceries.check_item(sid, 1, "rice", unit="cup")
        original = self.pantry()
        with psycopg.connect(self.dsn, autocommit=True) as conn:
            conn.execute("""CREATE OR REPLACE FUNCTION fail_completion() RETURNS TRIGGER AS $$
                BEGIN IF NEW.status='completed' THEN RAISE EXCEPTION 'synthetic failure'; END IF; RETURN NEW; END; $$ LANGUAGE plpgsql;
                CREATE TRIGGER completion_failure BEFORE UPDATE ON grocery_sessions FOR EACH ROW EXECUTE FUNCTION fail_completion();""")
        with self.assertRaises(psycopg.errors.RaiseException):
            self.groceries.complete_session(sid, 1)
        self.assertEqual(self.pantry(), original)
        self.assertEqual(self.groceries.get_session(sid, 1)["status"], "in_progress")
        with psycopg.connect(self.dsn, autocommit=True) as conn:
            conn.execute("DROP TRIGGER completion_failure ON grocery_sessions")
        self.groceries.complete_session(sid, 1)
        self.assertEqual(self.pantry()["items"][0]["quantity"], 1.0)

    def test_two_existing_trips_merge_stock_without_lost_updates(self):
        ids = []
        with psycopg.connect(self.dsn, autocommit=True) as conn:
            for quantity in [.75, .5]:
                item = [{"name": "rice", "quantity": quantity, "unit": "cup", "checked": True}]
                ids.append(conn.execute("INSERT INTO grocery_sessions(user_id,items,items_total,items_checked) VALUES(1,%s,1,1) RETURNING id", (json.dumps(item),)).fetchone()[0])
        self.concurrent([lambda sid=sid: self.groceries.complete_session(sid, 1) for sid in ids])
        self.assertEqual(self.pantry()["items"][0]["quantity"], 1.5)

    def test_completed_trip_cannot_be_abandoned_and_unknown_amounts_stay_unknown(self):
        sid = self.start()
        self.groceries.check_item(sid, 1, "salt", unit="")
        original = self.pantry()
        result = self.groceries.complete_session(sid, 1)
        self.assertEqual(result["items_added_to_pantry"], [])
        self.assertEqual(self.pantry(), original)
        self.assertIn("error", self.groceries.abandon_session(sid, 1))
        self.assertEqual(self.groceries.get_session(sid, 1)["status"], "completed")

    def test_other_household_cannot_modify_or_complete_trip(self):
        sid = self.start()
        self.assertIn("error", self.groceries.check_item(sid, 3, "rice", unit="cup"))
        self.assertIn("error", self.groceries.complete_session(sid, 3))
        self.assertIn("error", self.groceries.abandon_session(sid, 3))
        self.assertEqual(self.groceries.get_session(sid, 1)["status"], "in_progress")

    def test_completion_racing_abandonment_has_one_consistent_outcome(self):
        sid = self.start()
        self.groceries.check_item(sid, 1, "rice", unit="cup")
        self.concurrent([lambda: self.groceries.complete_session(sid, 1), lambda: self.groceries.abandon_session(sid, 2)])
        session = self.groceries.get_session(sid, 1)
        self.assertEqual(self.pantry()["items"][0]["quantity"], 1.0 if session["status"] == "completed" else .25)


if __name__ == "__main__":
    unittest.main()
