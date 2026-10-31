"""
GenericParentingAgent - handles general parenting questions.

This is a fallback agent for requests that don't fit into meal planning
or routine categories. It uses RAG to retrieve relevant parenting knowledge
and synthesizes helpful advice.
"""
import json
import os
from typing import Any, AsyncGenerator, Dict, Optional, Tuple

from gateway.agents.base import BaseAgent
from gateway.agents.llm_runtime import embed_and_retrieve, stream_llm_chat
from gateway.agents.routing import choose_model, run_synthesis_routed
from gateway.services.localization import get_language_instruction
from gateway.services.profile_context import normalize_profile

_BEHAVIORAL_KEYWORDS = [
    "tantrum", "meltdown", "hitting", "biting", "behavior", "behaviour",
    "discipline", "punishment", "consequence", "time out", "timeout",
    "sibling", "fighting", "sharing", "emotion", "feeling", "angry",
    "frustrated", "calm down", "self-regulation", "screen time", "screens",
    "transition", "cooperat", "defiant", "whining", "lying", "stealing",
]

_SAFETY_KEYWORDS = [
    "childproof", "baby proof", "babyproof", "safety", "poison", "choking",
    "drowning", "car seat", "carseat", "helmet", "first aid", "burn",
    "emergency", "CPR", "fever", "injury", "fall", "swallow", "battery",
    "outlet", "gate", "lock", "cabinet", "water safety", "pool",
    "lead paint", "medication", "toxic",
]


def _detect_domain(prompt: str) -> str | None:
    """Detect RAG domain from user prompt keywords."""
    lower = prompt.lower()
    for kw in _BEHAVIORAL_KEYWORDS:
        if kw in lower:
            return "behavioral"
    for kw in _SAFETY_KEYWORDS:
        if kw in lower:
            return "safety"
    return None


class GenericParentingAgent(BaseAgent):
    """Agent for general parenting questions and advice."""

    name = "generic_parenting"

    async def run(
        self,
        user_id: int,
        prompt: str,
        profile: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Execute general parenting advice workflow.

        Steps:
        1. Retrieve relevant parenting knowledge from RAG
        2. Synthesize helpful advice based on retrieved knowledge

        Args:
            user_id: User ID
            prompt: Natural language parenting question
            profile: User profile with household info
            context: Additional context

        Returns:
            {
                "text": str (parenting advice),
                "usage": {...},
                "cost_usd": float,
                "meta": {"topics": [...]}
            }
        """
        profile = normalize_profile(profile)
        # Extract household info from profile
        household = profile.get("household", {})
        children = household["kids"]
        child_ages = [child["age_years"] for child in children if child.get("age_years") is not None]

        # Phase 1: RAG - retrieve relevant parenting knowledge
        # Domain-aware keyword detection for better retrieval
        domain_filter = _detect_domain(prompt)
        knowledge = await embed_and_retrieve(
            query=prompt,
            k=5,
            domain=domain_filter,
        )

        # Extract relevant context from retrieved knowledge
        knowledge_snippets = []
        topics = set()
        for item in knowledge[:4]:
            content = item.get("content", "")
            meta = item.get("meta", {})

            # Track topics from metadata
            if "domain" in meta:
                topics.add(meta["domain"])

            # Take first 250 chars of each snippet
            knowledge_snippets.append(content[:600] + "...")

        # Phase 2: Synthesis - generate helpful advice
        lang_instruction = get_language_instruction(context)
        synthesis_system = f"""You are a knowledgeable, supportive parenting assistant.
Provide practical, evidence-based advice for parenting questions.

Guidelines:
- Give the requested number of short actionable steps; keep the whole answer under 220 words
- Be warm and encouraging
- Give specific, actionable suggestions
- Acknowledge that every child is different
- Cite general best practices when appropriate
- If the question involves medical concerns, gently suggest consulting a pediatrician
- Keep responses concise but helpful (3-5 paragraphs max){lang_instruction}"""

        # Build knowledge string outside f-string to avoid backslash issue
        knowledge_str = "".join([f"- {s}\n" for s in knowledge_snippets])

        # M4.1: Build family knowledge note
        kg_note = ""
        if context.get("family_knowledge"):
            kg_note = f"\nFAMILY KNOWLEDGE (use this to personalize):\n{context['family_knowledge']}\n"

        synthesis_user = f"""User question: {prompt}

Child ages: {child_ages if child_ages else "not specified"}

Relevant knowledge from our database:
{knowledge_str}
Provide helpful parenting advice.
{kg_note}"""

        synthesis_result = run_synthesis_routed(
            intent="generic",
            user_prompt=synthesis_user,
            system=synthesis_system,
            user_id=user_id,
            max_tokens=800,
        )

        # Aggregate routing/cache metadata
        synthesis_meta = synthesis_result.get("meta", {})

        return {
            "text": synthesis_result["text"],
            "usage": synthesis_result["usage"],
            "cost_usd": synthesis_result["cost_usd"],
            "meta": {
                "topics": list(topics),
                "num_knowledge_items": len(knowledge),
                "synthesis_model": synthesis_meta.get("routed_model"),
                "synthesis_cache_hit": synthesis_meta.get("cache_hit", False),
            },
        }

    async def run_streaming(
        self,
        user_id: int,
        prompt: str,
        profile: Dict[str, Any],
        context: Dict[str, Any],
    ) -> AsyncGenerator[Tuple[str, Optional[Dict[str, Any]]], None]:
        """
        Execute streaming parenting advice workflow.

        Yields tokens as they're generated for real-time streaming to client.

        Yields:
            Tuple of (token_text, final_result_or_none)
            - During streaming: (token, None)
            - At end: ("", {text, usage, cost_usd, meta})
        """
        profile = normalize_profile(profile)
        # Extract household info from profile
        household = profile.get("household", {})
        children = household["kids"]
        child_ages = [child["age_years"] for child in children if child.get("age_years") is not None]

        # Phase 1: RAG - retrieve relevant parenting knowledge
        domain_filter = _detect_domain(prompt)
        knowledge = await embed_and_retrieve(
            query=prompt,
            k=5,
            domain=domain_filter,
        )

        # Extract relevant context from retrieved knowledge
        knowledge_snippets = []
        topics = set()
        for item in knowledge[:4]:
            content = item.get("content", "")
            meta = item.get("meta", {})
            if "domain" in meta:
                topics.add(meta["domain"])
            knowledge_snippets.append(content[:600] + "...")

        # Phase 2: Streaming synthesis
        lang_instruction = get_language_instruction(context)
        synthesis_system = f"""You are a knowledgeable, supportive parenting assistant.
Provide practical, evidence-based advice for parenting questions.

Guidelines:
- Give the requested number of short actionable steps; keep the whole answer under 220 words
- Be warm and encouraging
- Give specific, actionable suggestions
- Acknowledge that every child is different
- Cite general best practices when appropriate
- If the question involves medical concerns, gently suggest consulting a pediatrician
- Keep responses concise but helpful (3-5 paragraphs max){lang_instruction}"""

        knowledge_str = "".join([f"- {s}\n" for s in knowledge_snippets])

        # M4.1: Build family knowledge note
        kg_note = ""
        if context.get("family_knowledge"):
            kg_note = f"\nFAMILY KNOWLEDGE (use this to personalize):\n{context['family_knowledge']}\n"

        synthesis_user = f"""User question: {prompt}

Child ages: {child_ages if child_ages else "not specified"}

Relevant knowledge from our database:
{knowledge_str}
Provide helpful parenting advice.
{kg_note}"""

        messages = [
            {"role": "system", "content": synthesis_system},
            {"role": "user", "content": synthesis_user},
        ]

        # Choose model based on routing logic
        model = choose_model("synthesis", "generic", synthesis_user)

        # Stream tokens
        full_text = ""
        usage_data = None

        async for token, usage in stream_llm_chat(model, messages, max_tokens=800, temperature=0.7):
            if token:
                full_text += token
                yield (token, None)
            if usage:
                usage_data = usage

        # Yield final result
        yield ("", {
            "text": full_text,
            "usage": usage_data or {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0},
            "cost_usd": usage_data.get("cost_usd", 0.0) if usage_data else 0.0,
            "meta": {
                "topics": list(topics),
                "num_knowledge_items": len(knowledge),
                "synthesis_model": model,
                "streaming": True,
            },
        })
