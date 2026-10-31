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
