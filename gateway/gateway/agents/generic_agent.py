"""
GenericParentingAgent - handles general parenting questions.

This is a fallback agent for requests that don't fit into meal planning
or routine categories. It uses RAG to retrieve relevant parenting knowledge
and synthesizes helpful advice.
"""
import os
import json
from typing import Dict, Any

from gateway.agents.base import BaseAgent
from gateway.agents.llm_runtime import embed_and_retrieve
from gateway.agents.routing import run_synthesis_routed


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
        # Extract household info from profile
        household = profile.get("household", {})
        children = household.get("children", [])
        child_ages = [child.get("age") for child in children if child.get("age")]

        # Phase 1: RAG - retrieve relevant parenting knowledge
        # Search across all parenting domains (no domain filter)
        knowledge = await embed_and_retrieve(
            query=prompt,
            k=5,
            domain=None,  # Search all domains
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
            knowledge_snippets.append(content[:250] + "...")

        # Phase 2: Synthesis - generate helpful advice
        synthesis_system = """You are a knowledgeable, supportive parenting assistant.
Provide practical, evidence-based advice for parenting questions.

Guidelines:
- Be warm and encouraging
- Give specific, actionable suggestions
- Acknowledge that every child is different
- Cite general best practices when appropriate
- If the question involves medical concerns, gently suggest consulting a pediatrician
- Keep responses concise but helpful (3-5 paragraphs max)"""

        # Build knowledge string outside f-string to avoid backslash issue
        knowledge_str = "".join([f"- {s}\n" for s in knowledge_snippets])

        synthesis_user = f"""User question: {prompt}

Child ages: {child_ages if child_ages else "not specified"}

Relevant knowledge from our database:
{knowledge_str}
Provide helpful parenting advice."""

        synthesis_result = run_synthesis_routed(
            intent="generic",
            user_prompt=synthesis_user,
            system=synthesis_system,
            profile_snippet=json.dumps(profile),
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
