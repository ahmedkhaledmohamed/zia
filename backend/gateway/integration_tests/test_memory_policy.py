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
            return httpx.Response(200, json={"choices": [{"message": {"content": output}}]})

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
