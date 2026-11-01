"""Real account-scoped memory persistence with synthetic provider responses."""

import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
import psycopg
import test_retry_persistence as persistence

from gateway.agents import llm_runtime
from gateway.model_router.task_policy import QWEN
from gateway.services import knowledge_graph as kg
from gateway.store import profile


@unittest.skipUnless(persistence.DSN, "Set ZIA_TEST_DATABASE_URL for isolated PostgreSQL checks")
class MemoryPolicyPersistenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        persistence.RetryPersistenceTests.setUpClass.__func__(cls)

    @classmethod
    def tearDownClass(cls):
        persistence.RetryPersistenceTests.tearDownClass.__func__(cls)

    def setUp(self):
        persistence.RetryPersistenceTests.setUp(self)
        with psycopg.connect(self.dsn, autocommit=True) as conn:
            conn.execute("ALTER TABLE user_memories ALTER COLUMN value TYPE JSONB USING value::jsonb")
            conn.execute("ALTER TABLE user_profiles ADD COLUMN consent_ai BOOLEAN NOT NULL DEFAULT TRUE")

    def test_corpus_storage_isolation_deduplication_and_deletion(self):
        corpus = json.loads((Path(__file__).parents[1] /
            "gateway/eval/goldset/memory_extraction_v1.json").read_text())["cases"]
        expected = {case["user_message"]: case["expected_facts"] for case in corpus}
        real_client = httpx.Client

        def provider(request):
            payload = json.loads(request.content)
            self.assertEqual(payload["model"], "Qwen/Qwen3.5-9B")
            self.assertEqual(payload["reasoning"], {"enabled": False})
            self.assertEqual(payload["response_format"]["json_schema"]["name"], "memory_extraction")
            message = json.loads(payload["messages"][1]["content"])["user_message"]
            output = "invalid JSON" if message == "invalid-output" else json.dumps({"facts": expected[message]})
            return httpx.Response(200, json={"choices": [{"message": {"content": output}}],
                                                   "usage": {"prompt_tokens": 20, "completion_tokens": 20}})

        environment = {"TOGETHER_API_KEY": "synthetic-key", "MODEL_MEMORY_EXTRACTION": QWEN}
        # Only provider I/O is replaced. Policy, validation, SQL and ownership run.
        with patch.dict(os.environ, environment), patch.object(
            llm_runtime.httpx, "Client",
            lambda **kwargs: real_client(transport=httpx.MockTransport(provider), **kwargs),
        ):
            for case in corpus:
                with self.subTest(case=case["id"]):
                    self.assertEqual(kg.extract_and_store(1, case["user_message"], case["assistant_response"]),
                                     len(case["expected_facts"]))
            before = profile.query_memories(1)
            self.assertEqual(len(before), 12)
            self.assertEqual(profile.query_memories(3), [])
            self.assertEqual(kg.extract_and_store(1, corpus[0]["user_message"], ""), 1)
            self.assertEqual(len(profile.query_memories(1)), 12)
            self.assertEqual(kg.extract_and_store(3, corpus[0]["user_message"], ""), 1)
            self.assertEqual(len(profile.query_memories(3)), 1)
            self.assertFalse(profile.delete_memory(3, before[0]["id"]))
            self.assertEqual(kg.extract_and_store(1, "invalid-output", ""), 0)
            self.assertEqual(len(profile.query_memories(1)), 12)
            self.assertTrue(profile.delete_memory(1, before[0]["id"]))
            self.assertEqual(len(profile.query_memories(1)), 11)


    def test_opt_out_blocks_inference_and_context_but_preserves_owner_deletion(self):
        fact = {"subject": "Mira", "predicate": "likes", "object": "rice",
                "category": "preference", "confidence": 0.9, "evidence": "Mira likes rice."}
        mid = kg.upsert_fact(1, fact)
        self.assertIsInstance(mid, int)
        with psycopg.connect(self.dsn, autocommit=True) as conn:
            conn.execute("UPDATE user_profiles SET consent_ai=FALSE WHERE user_id=1")
        with patch.object(kg, "structured_chat") as provider:
            self.assertEqual(kg.extract_and_store(1, "Mira likes rice.", "", {"consent_ai": True}), 0)
            provider.assert_not_called()
        self.assertEqual(kg.get_graph_context(1), "")
        self.assertEqual(len(kg.list_facts_for_user(1)), 1)
        self.assertFalse(profile.delete_memory(3, mid))
        self.assertTrue(profile.delete_memory(1, mid))
        with psycopg.connect(self.dsn, autocommit=True) as conn:
            conn.execute("UPDATE user_profiles SET consent_ai=TRUE WHERE user_id=1")
        self.assertEqual(kg.get_graph_context(1), "")
        self.assertTrue(profile.ai_memory_allowed(3))
        self.assertFalse(profile.ai_memory_allowed(999))

    def test_consent_revoked_during_inference_prevents_later_write(self):
        fact = {"subject": "Mira", "predicate": "likes", "object": "rice",
                "category": "preference", "confidence": 0.9, "evidence": "Mira likes rice."}
        def revoke(*args):
            with psycopg.connect(self.dsn, autocommit=True) as conn:
                conn.execute("UPDATE user_profiles SET consent_ai=FALSE WHERE user_id=1")
            return {"text": json.dumps({"facts": [fact]})}
        with patch.object(kg, "structured_chat", side_effect=revoke) as provider:
            self.assertEqual(kg.extract_and_store(1, "Mira likes rice.", ""), 0)
            provider.assert_called_once()
        self.assertEqual(profile.query_memories(1), [])

    def test_guarded_write_serializes_with_pending_consent_revocation(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event
        started = Event()
        def write():
            started.set()
            return profile.upsert_memory(1, "kg_preference", "kg/test", {"subject": "Mira"},
                                         require_ai_consent=True)
        with ThreadPoolExecutor(max_workers=1) as executor:
            with psycopg.connect(self.dsn) as conn, conn.transaction():
                conn.execute("UPDATE user_profiles SET consent_ai=FALSE WHERE user_id=1")
                future = executor.submit(write)
                self.assertTrue(started.wait(timeout=5))
            self.assertIsNone(future.result(timeout=5))
        self.assertEqual(profile.query_memories(1), [])
        self.assertIsNone(profile.upsert_memory(999, "kg_preference", "kg/test", {},
                                               require_ai_consent=True))


    def test_forget_during_inference_blocks_recreation_without_erasing_other_facts(self):
        fact = {"subject": "Mira", "predicate": "likes", "object": "rice",
                "category": "preference", "confidence": 0.9, "evidence": "Mira likes rice."}
        mid = kg.upsert_fact(1, fact)
        other = {**fact, "object": "pears", "evidence": "Mira likes pears."}
        self.assertIsInstance(kg.upsert_fact(1, other), int)

        def forget(*args):
            self.assertTrue(profile.delete_memory(1, mid))
            return {"text": json.dumps({"facts": [fact]})}

        with patch.object(kg, "structured_chat", side_effect=forget):
            self.assertEqual(kg.extract_and_store(1, "Mira likes rice.", ""), 0)
        self.assertEqual([m["value"]["object"] for m in profile.query_memories(1)], ["pears"])
        self.assertNotIn("rice", kg.get_graph_context(1))
        self.assertIsNone(kg.upsert_fact(1, fact))
        self.assertIsInstance(kg.upsert_fact(3, fact), int)
        self.assertIn("rice", kg.get_graph_context(3))

        with psycopg.connect(self.dsn) as conn:
            markers = conn.execute("SELECT key,value,expires_at FROM user_memories WHERE kind=%s",
                                   (profile.RETRACTION_KIND,)).fetchall()
        self.assertEqual(len(markers), 1)
        key, value, expiry = markers[0]
        self.assertTrue(key.startswith("retracted/"))
        self.assertNotIn("mira", key)
        self.assertNotIn("rice", key)
        self.assertEqual(set(value), {"source", "forgotten_observed_at"})
        self.assertEqual(value["source"], "user_retraction")
        self.assertIsNone(expiry)
        self.assertEqual(profile.query_memories(1, kinds=[profile.RETRACTION_KIND],
                                               include_expired=True), [])
        self.assertFalse(profile.delete_memory(1, mid))

    def test_failed_retraction_rolls_back_deletion(self):
        mid = profile.upsert_memory(1, "kg_preference", "kg/mira_likes_rice", {"text": "rice"})
        with psycopg.connect(self.dsn, autocommit=True) as conn:
            conn.execute("""CREATE OR REPLACE FUNCTION fail_retraction() RETURNS TRIGGER AS $$
                BEGIN IF NEW.kind='memory_retraction' THEN
                    RAISE EXCEPTION 'synthetic retraction failure';
                END IF; RETURN NEW; END; $$ LANGUAGE plpgsql;
                CREATE TRIGGER retraction_failure BEFORE INSERT ON user_memories
                FOR EACH ROW EXECUTE FUNCTION fail_retraction();""")
        with self.assertRaises(psycopg.errors.RaiseException):
            profile.delete_memory(1, mid)
        self.assertEqual([m["id"] for m in profile.query_memories(1)], [mid])

    def test_non_knowledge_deletion_does_not_suppress_manual_memory(self):
        mid = profile.upsert_memory(1, "preference", "manual/rice", {"text": "rice"})
        self.assertFalse(profile.delete_memory(3, mid))
        self.assertTrue(profile.delete_memory(1, mid))
        with psycopg.connect(self.dsn) as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM user_memories").fetchone()[0], 0)
        self.assertIsInstance(profile.upsert_memory(1, "preference", "manual/rice", {"text": "rice"}), int)

    def test_guarded_writer_waits_for_retraction_transaction(self):
        import time
        from concurrent.futures import ThreadPoolExecutor
        from contextlib import nullcontext
        from threading import current_thread

        mid = profile.upsert_memory(1, "kg_preference", "kg/mira_likes_rice", {"text": "rice"})
        owner = current_thread()
        connection = profile.get_connection
        with ThreadPoolExecutor(max_workers=1) as pool:
            with psycopg.connect(self.dsn) as conn, conn.transaction(), patch.object(
                profile, "get_connection", side_effect=lambda:
                nullcontext(conn) if current_thread() is owner else connection(),
            ):
                self.assertTrue(profile.delete_memory(1, mid))
                future = pool.submit(profile.upsert_memory, 1, "kg_preference",
                                     "kg/mira_likes_rice", {"text": "rice"},
                                     require_ai_consent=True)
                waiting = False
                deadline = time.monotonic() + 3
                while time.monotonic() < deadline and not future.done():
                    with psycopg.connect(self.dsn, autocommit=True) as observer:
                        waiting = observer.execute("""SELECT count(*) FROM pg_stat_activity
                        WHERE wait_event_type='Lock'
                        AND strpos(query,'SELECT consent_ai FROM user_profiles') > 0""").fetchone()[0] > 0
                    if waiting:
                        break
                    time.sleep(.01)
                self.assertTrue(waiting, "Extraction writer must wait for the pending retraction")
            self.assertIsNone(future.result(timeout=5))
        self.assertEqual(profile.query_memories(1), [])


    def test_correction_uses_request_order_not_inference_completion_order(self):
        from datetime import UTC, datetime, timedelta
        first = datetime.now(UTC) - timedelta(minutes=1)
        positive = {"subject": "Mira", "predicate": "likes", "object": "rice",
                    "category": "preference", "confidence": 0.9, "evidence": "Mira likes rice."}
        negative = {**positive, "predicate": "does not like", "evidence": "Mira does not like rice."}
        unrelated = {**positive, "object": "pears", "evidence": "Mira likes pears."}
        # The older inference finishes last and must not displace a newer turn.
        kg.upsert_fact(1, negative, observed_at=first + timedelta(seconds=1))
        kg.upsert_fact(1, positive, observed_at=first)
        kg.upsert_fact(1, unrelated, observed_at=first)
        self.assertEqual(kg.get_graph_context(1), "- Mira does not like rice\n- Mira likes pears")
        # A subsequent explicit assertion can update an existing row (same ID).
        kg.upsert_fact(1, positive, observed_at=first + timedelta(seconds=2))
        self.assertEqual(kg.get_graph_context(1), "- Mira likes rice\n- Mira likes pears")
        # A stale completion cannot reset that row's observation time.
        self.assertIsNone(kg.upsert_fact(1, positive, observed_at=first))
        self.assertEqual(kg.get_graph_context(1), "- Mira likes rice\n- Mira likes pears")

    def test_forgetting_corrected_fact_does_not_resurrect_older_polarity(self):
        positive = {"subject": "Mira", "predicate": "likes", "object": "rice",
                    "category": "preference", "confidence": 0.9, "evidence": "Mira likes rice."}
        negative = {**positive, "predicate": "does not like", "evidence": "Mira does not like rice."}
        kg.upsert_fact(1, positive)
        mid = kg.upsert_fact(1, negative)
        self.assertEqual(kg.get_graph_context(1), "- Mira does not like rice")
        self.assertTrue(profile.delete_memory(1, mid))
        self.assertEqual(kg.get_graph_context(1), "")
        # Existing legacy rows remain inspectable/deletable by their owner.
        self.assertEqual(len(kg.list_facts_for_user(1)), 1)
        kg.upsert_fact(3, positive)
        self.assertEqual(kg.get_graph_context(3), "- Mira likes rice")

    def test_unsupported_legacy_facts_remain_manageable_but_are_not_injected(self):
        mid = profile.upsert_memory(1, "kg_preference", "kg/legacy",
                                    {"subject": "Mira", "predicate": "likes", "object": "rice"})
        self.assertEqual(kg.get_graph_context(1), "")
        self.assertEqual([f["id"] for f in kg.list_facts_for_user(1)], [mid])
        self.assertTrue(profile.delete_memory(1, mid))
        self.assertEqual(kg.list_facts_for_user(1), [])

    def test_arabic_correction_and_retraction_use_existing_evidence(self):
        fact = {"subject": "ليلى", "predicate": "تحب", "object": "التفاح",
                "category": "preference", "confidence": 0.9, "evidence": "ليلى تحب التفاح."}
        kg.upsert_fact(1, fact)
        mid = kg.upsert_fact(1, {**fact, "predicate": "لا تحب", "evidence": "ليلى لا تحب التفاح."})
        self.assertEqual(kg.get_graph_context(1), "- ليلى لا تحب التفاح")
        self.assertTrue(profile.delete_memory(1, mid))
        self.assertEqual(kg.get_graph_context(1), "")


    def test_deleting_older_polarity_preserves_newer_correction(self):
        from datetime import UTC, datetime, timedelta
        first = datetime.now(UTC) - timedelta(minutes=1)
        positive = {"subject": "Mira", "predicate": "likes", "object": "rice",
                    "category": "preference", "confidence": 0.9, "evidence": "Mira likes rice."}
        old = kg.upsert_fact(1, positive, observed_at=first)
        kg.upsert_fact(1, {**positive, "predicate": "does not like",
                          "evidence": "Mira does not like rice."}, observed_at=first + timedelta(seconds=1))
        self.assertTrue(profile.delete_memory(1, old))
        self.assertEqual(kg.get_graph_context(1), "- Mira does not like rice")

    def test_new_explicit_turn_after_forget_can_relearn_but_stale_inference_cannot(self):
        fact = {"subject": "Mira", "predicate": "likes", "object": "rice",
                "category": "preference", "confidence": 0.9, "evidence": "Mira likes rice."}
        mid = kg.upsert_fact(1, fact)
        with psycopg.connect(self.dsn) as conn:
            started = conn.execute("SELECT clock_timestamp()").fetchone()[0]
        self.assertTrue(profile.delete_memory(1, mid))
        with psycopg.connect(self.dsn) as conn:
            newer = conn.execute("SELECT clock_timestamp()").fetchone()[0]
        with patch.object(kg, "structured_chat", return_value={"text": json.dumps({"facts": [fact]})}):
            self.assertEqual(kg.extract_and_store(1, "Mira likes rice.", "", observed_at=started), 0)
            self.assertEqual(kg.extract_and_store(1, "Mira likes rice.", "", observed_at=newer), 1)
        self.assertEqual(kg.get_graph_context(1), "- Mira likes rice")
        mid = kg.list_facts_for_user(1)[0]["id"]
        self.assertTrue(profile.delete_memory(1, mid))
        self.assertIsNone(kg.upsert_fact(1, fact, observed_at=newer))
        self.assertEqual(kg.get_graph_context(1), "")

    def test_legacy_retraction_without_observation_time_stays_conservative(self):
        fact = {"subject": "Mira", "predicate": "likes", "object": "rice",
                "category": "preference", "confidence": 0.9, "evidence": "Mira likes rice."}
        old = kg.upsert_fact(1, fact)
        kg.upsert_fact(1, {**fact, "predicate": "does not like", "evidence": "Mira does not like rice."})
        self.assertTrue(profile.delete_memory(1, old))
        with psycopg.connect(self.dsn, autocommit=True) as conn:
            conn.execute("UPDATE user_memories SET value=%s WHERE kind=%s",
                         (json.dumps({"source": "user_retraction"}), profile.RETRACTION_KIND))
        self.assertEqual(kg.get_graph_context(1), "")
