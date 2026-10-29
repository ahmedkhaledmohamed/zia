"""Conditional profile edits against real, isolated PostgreSQL transactions."""
import unittest
from uuid import uuid4

import psycopg
import test_retry_persistence as persistence

from gateway.services.profile_review import META, ContextConflict
from gateway.store import profile


@unittest.skipUnless(persistence.DSN, "Set ZIA_TEST_DATABASE_URL for isolated PostgreSQL checks")
class ProfileReviewPersistenceTests(unittest.TestCase):
    fetch = persistence.RetryPersistenceTests.fetch
    concurrent = persistence.RetryPersistenceTests.concurrent

    @classmethod
    def setUpClass(cls):
        persistence.RetryPersistenceTests.setUpClass.__func__(cls)

    @classmethod
    def tearDownClass(cls):
        persistence.RetryPersistenceTests.tearDownClass.__func__(cls)

    def setUp(self):
        persistence.RetryPersistenceTests.setUp(self)
        with psycopg.connect(self.dsn, autocommit=True) as conn:
            conn.execute("""
                ALTER TABLE user_profiles
                    ADD COLUMN consent_ai BOOLEAN DEFAULT TRUE,
                    ADD COLUMN consent_analytics BOOLEAN DEFAULT FALSE,
                    ADD COLUMN household JSONB DEFAULT '{"adults":2,"kids":[]}',
                    ADD COLUMN schedule JSONB DEFAULT '{}',
                    ADD COLUMN preferences JSONB DEFAULT '{"allergies":["Peanuts"],"diet":{"avoid_ingredients":["sesame"]}}';
            """)

    def test_parallel_retries_apply_one_revision_and_keep_one_receipt(self):
        before = profile.get_or_create_profile(1); key = uuid4()
        def save():
            return profile.update_profile(1, {"household": {"notes": "Synthetic note"}},
                expected_revision=before["context_revision"], request_id=key, reviewed=["meals"])
        replies = self.concurrent([save for _ in range(5)])
        self.assertEqual(len({r["context_revision"] for r in replies}), 1)
        raw = self.fetch("SELECT preferences FROM user_profiles WHERE user_id=1")[0]
        self.assertEqual(raw[META]["version"], 1)
        self.assertEqual(len(raw[META]["receipts"]), 1)
        self.assertTrue(all(r["context_reviews"]["meals"] for r in replies))
        self.assertTrue(all(r["context_write_receipt"]["is_current"] for r in replies))

    def test_two_stale_editors_cannot_overwrite_each_others_exclusions(self):
        before = profile.get_or_create_profile(1)
        def save(name):
            try:
                return profile.update_profile(1, {"preferences": {"allergies": [name]}},
                    expected_revision=before["context_revision"], request_id=uuid4(), reviewed=["meals"])
            except ContextConflict:
                return None
        replies = self.concurrent([lambda: save("Milk"), lambda: save("Peanuts")])
        self.assertEqual(sum(r is not None for r in replies), 1)
        winner = next(r for r in replies if r is not None)
        self.assertEqual(profile.get_or_create_profile(1)["preferences"]["allergies"], winner["preferences"]["allergies"])

    def test_legacy_disjoint_writers_merge_against_locked_row(self):
        self.concurrent([
            lambda: profile.update_profile(1, {"household": {"notes": "Synthetic note"}}),
            lambda: profile.update_profile(1, {"preferences": {"theme": "dark"}}),
        ])
        result = profile.get_or_create_profile(1)
        self.assertEqual(result["household"]["notes"], "Synthetic note")
        self.assertEqual(result["preferences"]["theme"], "dark")
        self.assertEqual(result["preferences"]["diet"]["avoid_ingredients"], ["sesame"])

    def test_pantry_write_and_conditional_context_write_both_survive(self):
        before = profile.get_or_create_profile(1)
        self.concurrent([
            lambda: profile.update_profile(1, {"household": {"notes": "Synthetic note"}},
                expected_revision=before["context_revision"], request_id=uuid4(), reviewed=["meals"]),
            lambda: profile.update_profile(1, {"pantry": {"items": [{"name": "rice", "quantity": 0.75}]}}),
        ])
        result = profile.get_or_create_profile(1)
        self.assertEqual(result["pantry"]["items"][0]["quantity"], 0.75)
        self.assertEqual(result["household"]["notes"], "Synthetic note")
        self.assertTrue(result["context_reviews"]["meals"])

    def test_replay_after_another_device_edit_acknowledges_original_without_replacing_current(self):
        before = profile.get_or_create_profile(1); key = uuid4(); patch = {"household": {"notes": "Original"}}
        first = profile.update_profile(1, patch, expected_revision=before["context_revision"], request_id=key, reviewed=["meals"])
        profile.update_profile(1, {"household": {"notes": "Later"}})
        replay = profile.update_profile(1, patch, expected_revision=before["context_revision"], request_id=key, reviewed=["meals"])
        self.assertEqual(replay["household"]["notes"], "Later")
        self.assertEqual(replay["context_write_receipt"]["applied_revision"], first["context_revision"])
        self.assertFalse(replay["context_write_receipt"]["is_current"])

    def test_failed_write_rolls_back_receipt_and_retries_with_original_revision(self):
        before = profile.get_or_create_profile(1); key = uuid4(); patch = {"household": {"notes": "Reject"}}
        with psycopg.connect(self.dsn, autocommit=True) as conn:
            conn.execute("""
                CREATE FUNCTION reject_context() RETURNS TRIGGER AS $$ BEGIN
                    IF NEW.household->>'notes'='Reject' THEN RAISE EXCEPTION 'synthetic rollback'; END IF;
                    RETURN NEW; END; $$ LANGUAGE plpgsql;
                CREATE TRIGGER reject_context BEFORE UPDATE ON user_profiles FOR EACH ROW EXECUTE FUNCTION reject_context();
            """)
        with self.assertRaises(psycopg.Error):
            profile.update_profile(1, patch, expected_revision=before["context_revision"], request_id=key, reviewed=["meals"])
        self.assertEqual(profile.get_or_create_profile(1)["context_revision"], before["context_revision"])
        with psycopg.connect(self.dsn, autocommit=True) as conn:
            conn.execute("DROP TRIGGER reject_context ON user_profiles")
        result = profile.update_profile(1, patch, expected_revision=before["context_revision"], request_id=key, reviewed=["meals"])
        self.assertEqual(result["household"]["notes"], "Reject")

    def test_same_request_id_is_scoped_to_authenticated_profile(self):
        key = uuid4()
        for user_id in (1, 3):
            before = profile.get_or_create_profile(user_id)
            result = profile.update_profile(user_id, {"household": {"notes": f"Synthetic {user_id}"}},
                expected_revision=before["context_revision"], request_id=key, reviewed=["meals"])
            self.assertEqual(result["user_id"], user_id)
        self.assertEqual(profile.get_or_create_profile(1)["household"]["notes"], "Synthetic 1")
