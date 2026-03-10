"""Family Knowledge Graph Service.

M4.1: Extracts structured facts from AI interactions and stores them
in user_memories with semantic categories. Facts are injected into
agent prompts for personalized responses.

Categories:
  kg_preference — likes, dislikes, dietary ("Emma loves dinosaurs")
  kg_schedule   — recurring events ("Thursday is soccer practice")
  kg_history    — one-off experiences ("Family tried Thai food last month")
  kg_pattern    — observed trends ("Bedtime drifting 20 min later")
"""
import json
import re
import traceback
from typing import List, Dict, Any, Optional

from gateway.agents.llm_runtime import call_llm_chat
from gateway.store.profile import upsert_memory, query_memories

# Map extraction categories to memory kinds
CATEGORY_TO_KIND = {
    "preference": "kg_preference",
    "schedule": "kg_schedule",
    "history": "kg_history",
    "pattern": "kg_pattern",
}

# TTL by kind (days)
KIND_TTL = {
    "kg_preference": 180,
    "kg_schedule": 90,
    "kg_history": 60,
    "kg_pattern": 30,
}

# Extraction model — cheap and fast
EXTRACTION_MODEL = "openai/gpt-4o-mini"

EXTRACTION_PROMPT = """You are a fact extractor for a family assistant app. Given a user's message and the AI response, extract structured facts about the family.

Rules:
- Only extract HIGH-CONFIDENCE facts explicitly stated or strongly implied.
- Skip generic statements ("I need help with dinner" is not a fact).
- Prefer specific over vague ("Emma loves dinosaurs" > "kid likes stuff").
- Each fact needs: subject, predicate, object, category.
- Categories: preference, schedule, history, pattern.
- Return a JSON array. If no facts, return [].

Examples of good facts:
- {"subject":"Emma","predicate":"loves","object":"dinosaurs","category":"preference","confidence":0.9}
- {"subject":"Thursday","predicate":"has","object":"soccer practice","category":"schedule","confidence":0.85}
- {"subject":"Family","predicate":"tried","object":"Thai food last month","category":"history","confidence":0.8}

Return ONLY a JSON array, no other text."""


def _make_key(subject: str, predicate: str, obj: str) -> str:
    """Generate a deduplication key from fact components."""
    parts = f"{subject}_{predicate}_{obj}".lower()
    # Normalize to alphanumeric + underscore
    key = re.sub(r"[^a-z0-9]+", "_", parts).strip("_")
    return key[:128]  # Max key length


def extract_facts(
    user_id: int,
    user_message: str,
    ai_response: str,
    profile: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Extract structured facts from an AI interaction.

    Uses a cheap LLM call to identify preferences, schedules,
    history, and patterns mentioned in the conversation.

    Returns list of extracted fact dicts.
    """
    # Build context about the family for better extraction
    family_ctx = ""
    if profile:
        kids = profile.get("household", {}).get("kids", [])
        if kids:
            kid_strs = [f"{k.get('name', 'Child')} (age {k.get('age', k.get('age_years', '?'))})" for k in kids]
            family_ctx = f"\nFamily members: {', '.join(kid_strs)}"

    user_prompt = f"""User message: {user_message[:500]}

AI response: {ai_response[:800]}{family_ctx}

Extract structured facts as JSON array:"""

    try:
        result = call_llm_chat(
            model=EXTRACTION_MODEL,
            messages=[
                {"role": "system", "content": EXTRACTION_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=500,
            temperature=0.1,
        )

        text = result.get("text", "").strip()

        # Handle markdown code blocks
        if "```" in text:
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
            text = text.strip()

        facts = json.loads(text)
        if not isinstance(facts, list):
            return []

        # Validate each fact has required fields
        valid_facts = []
        for fact in facts:
            if (
                isinstance(fact, dict)
                and fact.get("subject")
                and fact.get("predicate")
                and fact.get("object")
                and fact.get("category") in CATEGORY_TO_KIND
                and fact.get("confidence", 0.5) >= 0.7
            ):
                valid_facts.append(fact)

        return valid_facts

    except Exception:
        traceback.print_exc()
        return []


def upsert_fact(user_id: int, fact: Dict[str, Any]) -> Optional[int]:
    """Store a single fact in user_memories.

    Maps category to kind, generates dedup key, and upserts.
    Returns memory ID or None on failure.
    """
    category = fact.get("category", "preference")
    kind = CATEGORY_TO_KIND.get(category, "kg_preference")
    ttl = KIND_TTL.get(kind, 90)

    key = _make_key(
        fact.get("subject", ""),
        fact.get("predicate", ""),
        fact.get("object", ""),
    )
    if not key:
        return None

    # Prefix key with kg/ for namespace
    full_key = f"kg/{key}"

    value = {
        "subject": fact.get("subject", ""),
        "predicate": fact.get("predicate", ""),
        "object": fact.get("object", ""),
        "category": category,
        "confidence": fact.get("confidence", 0.8),
        "source": "auto_extracted",
    }

    # Include optional fields
    for optional in ("implication", "outcome", "when", "period"):
        if fact.get(optional):
            value[optional] = fact[optional]

    try:
        return upsert_memory(
            user_id=user_id,
            kind=kind,
            key=full_key,
            value=value,
            ttl_days=ttl,
        )
    except Exception:
        traceback.print_exc()
        return None


def extract_and_store(
    user_id: int,
    user_message: str,
    ai_response: str,
    profile: Optional[Dict[str, Any]] = None,
) -> int:
    """Extract facts from an interaction and store them.

    Convenience method that combines extract_facts + upsert_fact.
    Returns number of facts stored.
    """
    facts = extract_facts(user_id, user_message, ai_response, profile)
    stored = 0
    for fact in facts:
        mem_id = upsert_fact(user_id, fact)
        if mem_id:
            stored += 1
    return stored


def get_graph_context(
    user_id: int,
    domain: Optional[str] = None,
    limit: int = 15,
) -> str:
    """Fetch knowledge graph facts and format for prompt injection.

    Args:
        user_id: User ID
        domain: Optional domain filter (meals, routines, chores)
        limit: Max facts to return

    Returns:
        Formatted bullet list of facts, or empty string if none.
    """
    kg_kinds = list(CATEGORY_TO_KIND.values())

    try:
        memories = query_memories(
            user_id=user_id,
            kinds=kg_kinds,
            key_prefix="kg/",
            include_expired=False,
            limit=limit,
        )
    except Exception:
        traceback.print_exc()
        return ""

    if not memories:
        return ""

    lines = []
    for mem in memories:
        val = mem.get("value", {})
        if not isinstance(val, dict):
            continue

        subject = val.get("subject", "")
        predicate = val.get("predicate", "")
        obj = val.get("object", "")

        if subject and predicate and obj:
            line = f"- {subject} {predicate} {obj}"

            # Add extra context if available
            if val.get("implication"):
                line += f" → {val['implication']}"
            if val.get("outcome"):
                line += f" (outcome: {val['outcome']})"
            if val.get("when"):
                line += f" ({val['when']})"
            if val.get("period"):
                line += f" ({val['period']})"

            lines.append(line)

    return "\n".join(lines)


def list_facts_for_user(user_id: int, limit: int = 50) -> List[Dict[str, Any]]:
    """List all knowledge graph facts for a user (for profile display).

    Returns list of facts with id, category, summary text, and raw value.
    """
    kg_kinds = list(CATEGORY_TO_KIND.values())

    try:
        memories = query_memories(
            user_id=user_id,
            kinds=kg_kinds,
            key_prefix="kg/",
            include_expired=False,
            limit=limit,
        )
    except Exception:
        return []

    facts = []
    for mem in memories:
        val = mem.get("value", {})
        if not isinstance(val, dict):
            continue

        subject = val.get("subject", "")
        predicate = val.get("predicate", "")
        obj = val.get("object", "")

        if subject and predicate and obj:
            facts.append({
                "id": mem["id"],
                "category": val.get("category", "preference"),
                "summary": f"{subject} {predicate} {obj}",
                "subject": subject,
                "predicate": predicate,
                "object": obj,
                "confidence": val.get("confidence", 0.8),
                "created_at": mem.get("created_at"),
            })

    return facts
