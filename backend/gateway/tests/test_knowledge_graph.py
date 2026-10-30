"""Exercise extraction validation before any household memory is persisted."""

import json
from unittest.mock import MagicMock

import pytest

from gateway.services import knowledge_graph as kg


def fact(**updates):
    return {"subject": "Mira", "predicate": "likes", "object": "rice",
            "category": "preference", "confidence": 0.9,
            "evidence": "Mira likes rice.", **updates}


@pytest.fixture
def extraction(monkeypatch):
    provider = MagicMock(return_value={"text": json.dumps({"facts": [fact()]})})
    store = MagicMock(return_value=12)
    monkeypatch.setattr(kg, "ai_memory_allowed", lambda _: True)
    monkeypatch.setattr(kg, "structured_chat", provider)
    monkeypatch.setattr(kg, "upsert_memory", store)
    return provider, store


def test_explicit_fact_is_stored_for_requesting_user_with_evidence(extraction):
    provider, store = extraction
    assert kg.extract_and_store(7, "Mira likes rice.", "Try pasta instead") == 1
    assert provider.call_args.args[0] == "memory_extraction"
    assert "Try pasta instead" not in json.dumps(provider.call_args.args)
    assert store.call_args.kwargs["user_id"] == 7
    assert store.call_args.kwargs["value"]["evidence"] == "Mira likes rice."
    assert store.call_args.kwargs["kind"] == "kg_preference"
    assert store.call_args.kwargs["ttl_days"] == 180
    assert store.call_args.kwargs["require_ai_consent"] is True


@pytest.mark.parametrize("message", [
    "What does Mira like?", "Does Mira like rice?", "Mira does not like rice.",
    "Maybe Mira likes rice.", "I wonder whether Mira likes rice.",
    "If Mira likes rice, what should we cook?", "Forget that Mira likes rice.",
    "Delete the fact that Mira likes rice.", "Plan dinner.",
])
def test_unsupported_model_fact_cannot_be_saved(extraction, message):
    _, store = extraction
    assert kg.extract_and_store(7, message, "Mira likes rice.") == 0
    store.assert_not_called()


@pytest.mark.parametrize("updates", [
    {"confidence": 0.2}, {"confidence": 1.1}, {"confidence": "high"},
    {"category": "medical"}, {"subject": ""}, {"object": "pasta"},
    {"evidence": "Mira likes pasta."}, {"unexpected": "injected"},
])
def test_invalid_or_unsupported_fields_fail_without_partial_writes(extraction, updates):
    provider, store = extraction
    provider.return_value = {"text": json.dumps({"facts": [fact(), fact(**updates)]})}
    assert kg.extract_and_store(7, "Mira likes rice.", "") == 0
    store.assert_not_called()


def test_negation_is_preserved_in_saved_statement(extraction):
    provider, store = extraction
    provider.return_value = {"text": json.dumps({"facts": [fact(
        predicate="does not like", evidence="Mira does not like rice.",
    )]})}
    assert kg.extract_and_store(7, "Mira does not like rice.", "") == 1
    assert store.call_args.kwargs["value"]["predicate"] == "does not like"


@pytest.mark.parametrize("response", ["bad JSON", '[]', '{"facts":[]}', '{"facts":[null]}'])
def test_empty_or_malformed_batch_never_writes(extraction, response):
    provider, store = extraction
    provider.return_value = {"text": response}
    assert kg.extract_and_store(7, "Mira likes rice.", "") == 0
    store.assert_not_called()


def test_provider_error_does_not_log_private_content(extraction, caplog):
    provider, store = extraction
    provider.side_effect = RuntimeError("secret-key private household message")
    assert kg.extract_and_store(7, "Mira likes rice.", "") == 0
    assert "memory_extraction_unavailable" in caplog.text
    assert "secret-key" not in caplog.text
    assert "private household message" not in caplog.text
    store.assert_not_called()


def test_no_request_is_made_for_empty_or_overlong_input(extraction):
    provider, _ = extraction
    assert kg.extract_facts(7, "", "An assistant suggested rice") == []
    assert kg.extract_facts(7, "a" * 4001, "") == []
    provider.assert_not_called()


def test_non_latin_facts_keep_distinct_stable_keys_and_can_be_stored(extraction):
    provider, store = extraction
    provider.return_value = {"text": json.dumps({"facts": [fact(
        subject="سمير", predicate="يحب", object="الأرز", evidence="سمير يحب الأرز.",
    )]})}
    assert kg.extract_and_store(7, "سمير يحب الأرز.", "") == 1
    first = kg._make_key("سمير", "يحب", "الأرز")
    assert store.call_args.kwargs["key"] == "kg/" + first
    assert first == kg._make_key("سمير", "يحب", "الأرز")
    assert first != kg._make_key("سمير", "يحب", "الحليب")
    assert kg._make_key("Mira", "likes", "rice") == "mira_likes_rice"
    assert kg._make_key("Mira", "likes", "a" * 200) != kg._make_key("Mira", "likes", "a" * 199 + "b")


@pytest.mark.parametrize("consent", [False, None, "true", 1])
def test_current_opt_out_blocks_provider_call_even_with_stale_profile(extraction, monkeypatch, consent):
    provider, store = extraction
    monkeypatch.setattr(kg, "ai_memory_allowed", lambda _: consent is True)
    assert kg.extract_and_store(7, "Mira likes rice.", "", {"consent_ai": True}) == 0
    provider.assert_not_called()
    store.assert_not_called()


def test_unverifiable_consent_fails_closed_without_private_logs(extraction, monkeypatch, caplog):
    provider, store = extraction
    def unavailable(_):
        raise RuntimeError("private household and secret-key")
    monkeypatch.setattr(kg, "ai_memory_allowed", unavailable)
    assert kg.extract_and_store(7, "Mira likes rice.", "") == 0
    provider.assert_not_called()
    store.assert_not_called()
    assert "secret-key" not in caplog.text


def test_opt_out_keeps_learned_facts_out_of_prompt_context(monkeypatch):
    query = MagicMock()
    monkeypatch.setattr(kg, "query_memories", query)
    monkeypatch.setattr(kg, "ai_memory_allowed", lambda _: False)
    assert kg.get_graph_context(7) == ""
    query.assert_not_called()
