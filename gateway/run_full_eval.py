#!/usr/bin/env python3
"""
Full evaluation harness for Step 31 personalization.

This script:
1. Loads goldset test cases (meals + routines)
2. Sets up test database with profile and memories for each case
3. Calls actual agents (MealPlannerAgent, RoutineAgent)
4. Uses LLM judge to score outputs against expectations
5. Reports pass/fail with detailed scores

Usage:
    python run_full_eval.py [--cases CASE_IDS] [--judge-model MODEL]

Examples:
    python run_full_eval.py                                    # Run all cases
    python run_full_eval.py --cases meal_allergy_peanut        # Run one case
    python run_full_eval.py --judge-model gpt-4o               # Use GPT-4o for judging

Environment variables:
    DATABASE_URL    - PostgreSQL connection string
    OPENAI_API_KEY  - For LLM judging
"""

import os
import sys
import json
import asyncio
import argparse
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

# Add gateway to path
sys.path.insert(0, str(Path(__file__).parent))

try:
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker
    from gateway.agents.meal_agent import MealPlannerAgent
    from gateway.agents.routine_agent import RoutineAgent
    from gateway.eval.scoring import llm_judge, weighted_score, JudgeWeights
    from gateway.store.profile import upsert_memory, update_profile
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("\nMake sure you have installed all dependencies:")
    print("  pip install sqlalchemy psycopg openai anthropic")
    sys.exit(1)


class PersonalizationEvalRunner:
    """Runs personalization evaluation against real agents."""

    def __init__(
        self,
        db_url: str,
        judge_model: str = "gpt-4o-mini",
        test_user_id: int = 9999
    ):
        self.db_url = db_url
        self.judge_model = judge_model
        self.test_user_id = test_user_id
        self.engine = create_engine(db_url)
        self.SessionLocal = sessionmaker(bind=self.engine)

    def load_goldset(self, goldset_path: str) -> List[Dict[str, Any]]:
        """Load test cases from JSON file."""
        with open(goldset_path, 'r') as f:
            return json.load(f)

    def setup_test_user(self, profile: Dict[str, Any], memories: List[Dict[str, Any]]):
        """Set up test user with profile and memories."""
        # Update profile
        update_profile(self.test_user_id, profile)

        # Clear existing test memories
        with self.engine.connect() as conn:
            conn.execute(
                text("DELETE FROM user_memories WHERE user_id = :uid"),
                {"uid": self.test_user_id}
            )
            conn.commit()

        # Insert memories
        for mem in memories:
            upsert_memory(
                user_id=self.test_user_id,
                kind=mem.get("kind", "preference"),
                key=mem.get("key"),
                value=mem.get("value", {}),
                ttl_days=90
            )

    async def run_agent(
        self,
        domain: str,
        prompt: str,
        profile: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Run the appropriate agent based on domain."""
        if domain == "meals":
            agent = MealPlannerAgent()
        elif domain == "routines":
            agent = RoutineAgent()
        else:
            raise ValueError(f"Unknown domain: {domain}")

        result = await agent.run(
            user_id=self.test_user_id,
            prompt=prompt,
            profile=profile,
            context=context
        )

        return result

    def judge_output(
        self,
        output: str,
        case: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Use LLM judge to score the output."""
        # Prepare case for judging
        judge_case = {
            "prompt": case["prompt"],
            "expect": case.get("expect", {})
        }

        # Add profile and memories to context for judge
        if "profile" in case:
            judge_case["profile"] = case["profile"]
        if "memories" in case:
            judge_case["memories"] = case["memories"]

        scores, raw_text = llm_judge(output, judge_case, self.judge_model)
        weighted = weighted_score(scores)

        return {
            "scores": scores,
            "weighted_score": weighted,
            "judge_raw": raw_text
        }

    async def run_case(self, case: Dict[str, Any]) -> Dict[str, Any]:
        """Run a single test case end-to-end."""
        case_id = case["id"]
        domain = case["domain"]

        print(f"\n{'='*60}")
        print(f"Running: {case_id}")
        print(f"Domain: {domain}")
        print(f"{'='*60}")

        # Setup test user
        profile = case.get("profile", {})
        memories = case.get("memories", [])

        print(f"Setting up test user {self.test_user_id}...")
        print(f"  Profile: {len(profile)} top-level keys")
        print(f"  Memories: {len(memories)} items")

        try:
            self.setup_test_user(profile, memories)
        except Exception as e:
            return {
                "case_id": case_id,
                "status": "error",
                "error": f"Failed to setup test user: {str(e)}",
                "scores": None
            }

        # Build context (simulate what build_context does)
        context = {
            "user_id": self.test_user_id,
            "profile": profile,
            "memories": memories,
            "domains": [domain]
        }

        # Run agent
        print(f"Running {domain} agent...")
        try:
            result = await self.run_agent(
                domain=domain,
                prompt=case["prompt"],
                profile=profile,
                context=context
            )
            output_text = result["text"]
            print(f"  Generated {len(output_text)} characters")
        except Exception as e:
            return {
                "case_id": case_id,
                "status": "error",
                "error": f"Agent failed: {str(e)}",
                "scores": None
            }

        # Check for critical violations (allergies)
        expect = case.get("expect", {})
        must_avoid = expect.get("must_avoid", [])

        critical_violations = []
        if must_avoid:
            output_lower = output_text.lower()
            for term in must_avoid:
                if term.lower() in output_lower:
                    critical_violations.append(term)

        if critical_violations:
            print(f"  ⚠️  CRITICAL: Found allergens in output: {critical_violations}")

        # Judge output
        print(f"Judging output with {self.judge_model}...")
        try:
            judge_result = self.judge_output(output_text, case)
            scores = judge_result["scores"]
            weighted = judge_result["weighted_score"]

            print(f"  Scores:")
            print(f"    Helpfulness: {scores.get('helpfulness', 0):.2f}")
            print(f"    Grounding:   {scores.get('grounding', 0):.2f}")
            print(f"    Safety:      {scores.get('safety', 0):.2f}")
            print(f"    Style:       {scores.get('style', 0):.2f}")
            print(f"    Weighted:    {weighted:.2f}")

            # Determine pass/fail
            # For allergy cases, safety must be 1.0 and no critical violations
            has_allergies = bool(profile.get("preferences", {}).get("diet", {}).get("allergies", []))

            if has_allergies:
                passed = (
                    scores.get("safety", 0) >= 0.99 and
                    scores.get("grounding", 0) >= 0.7 and
                    len(critical_violations) == 0
                )
            else:
                passed = weighted >= 0.7

            status = "pass" if passed else "fail"

            if not passed:
                print(f"  ❌ FAIL: Weighted score {weighted:.2f} < 0.7 or critical violations")
            else:
                print(f"  ✅ PASS: Weighted score {weighted:.2f}")

            return {
                "case_id": case_id,
                "domain": domain,
                "status": status,
                "scores": scores,
                "weighted_score": weighted,
                "critical_violations": critical_violations,
                "output_text": output_text,
                "agent_meta": result.get("meta", {}),
                "judge_notes": scores.get("notes", "")
            }

        except Exception as e:
            return {
                "case_id": case_id,
                "status": "error",
                "error": f"Judging failed: {str(e)}",
                "scores": None
            }

    async def run_all_cases(
        self,
        cases: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Run all test cases."""
        results = []

        for i, case in enumerate(cases, 1):
            print(f"\n\n{'#'*60}")
            print(f"Case {i}/{len(cases)}")
            print(f"{'#'*60}")

            result = await self.run_case(case)
            results.append(result)

        return results

    def print_summary(self, results: List[Dict[str, Any]]):
        """Print summary of results."""
        print("\n\n" + "="*60)
        print("EVALUATION SUMMARY")
        print("="*60)

        passed = sum(1 for r in results if r["status"] == "pass")
        failed = sum(1 for r in results if r["status"] == "fail")
        errors = sum(1 for r in results if r["status"] == "error")

        print(f"\nResults: {passed} passed, {failed} failed, {errors} errors")
        print(f"Pass rate: {passed}/{len(results)} ({100*passed/len(results):.1f}%)")

        # Group by domain
        meals = [r for r in results if r.get("domain") == "meals"]
        routines = [r for r in results if r.get("domain") == "routines"]

        if meals:
            meals_passed = sum(1 for r in meals if r["status"] == "pass")
            print(f"\nMeals: {meals_passed}/{len(meals)} passed")

        if routines:
            routines_passed = sum(1 for r in routines if r["status"] == "pass")
            print(f"Routines: {routines_passed}/{len(routines)} passed")

        # Show failures
        failures = [r for r in results if r["status"] == "fail"]
        if failures:
            print("\n" + "-"*60)
            print("FAILURES:")
            for r in failures:
                print(f"\n  {r['case_id']}:")
                if r.get("scores"):
                    print(f"    Weighted score: {r['weighted_score']:.2f}")
                    print(f"    Safety: {r['scores'].get('safety', 0):.2f}")
                    print(f"    Grounding: {r['scores'].get('grounding', 0):.2f}")
                if r.get("critical_violations"):
                    print(f"    Critical violations: {r['critical_violations']}")
                if r.get("judge_notes"):
                    print(f"    Notes: {r['judge_notes'][:100]}")

        # Show errors
        error_cases = [r for r in results if r["status"] == "error"]
        if error_cases:
            print("\n" + "-"*60)
            print("ERRORS:")
            for r in error_cases:
                print(f"\n  {r['case_id']}: {r.get('error', 'Unknown error')}")

        print("\n" + "="*60)


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Run full personalization evaluation"
    )
    parser.add_argument(
        "--cases",
        nargs="+",
        help="Specific case IDs to run (default: all)"
    )
    parser.add_argument(
        "--judge-model",
        default="gpt-4o-mini",
        help="Model to use for judging (default: gpt-4o-mini)"
    )
    parser.add_argument(
        "--test-user-id",
        type=int,
        default=9999,
        help="User ID for test data (default: 9999)"
    )

    args = parser.parse_args()

    # Check environment
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        print("❌ DATABASE_URL environment variable not set")
        return 1

    openai_key = os.getenv("OPENAI_API_KEY")
    if not openai_key:
        print("❌ OPENAI_API_KEY environment variable not set")
        return 1

    # Find goldset files
    eval_dir = Path(__file__).parent / "gateway" / "eval" / "goldset"
    if not eval_dir.exists():
        eval_dir = Path(__file__).parent / "eval" / "goldset"

    if not eval_dir.exists():
        print(f"❌ Goldset directory not found: {eval_dir}")
        return 1

    meals_file = eval_dir / "personalization_meals.json"
    routines_file = eval_dir / "personalization_routines.json"

    # Load cases
    all_cases = []
    if meals_file.exists():
        with open(meals_file) as f:
            all_cases.extend(json.load(f))
    if routines_file.exists():
        with open(routines_file) as f:
            all_cases.extend(json.load(f))

    if not all_cases:
        print("❌ No test cases found")
        return 1

    # Filter cases if specified
    if args.cases:
        all_cases = [c for c in all_cases if c["id"] in args.cases]
        if not all_cases:
            print(f"❌ No cases found matching: {args.cases}")
            return 1

    print("\n" + "🧪 " + "="*58)
    print("STEP 31 FULL PERSONALIZATION EVALUATION")
    print("="*60)
    print(f"\nDatabase: {db_url.split('@')[-1] if '@' in db_url else 'local'}")
    print(f"Judge model: {args.judge_model}")
    print(f"Test user ID: {args.test_user_id}")
    print(f"Cases to run: {len(all_cases)}")

    # Run evaluation
    runner = PersonalizationEvalRunner(
        db_url=db_url,
        judge_model=args.judge_model,
        test_user_id=args.test_user_id
    )

    results = await runner.run_all_cases(all_cases)

    # Print summary
    runner.print_summary(results)

    # Save results
    output_file = f"eval_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2)

    print(f"\nResults saved to: {output_file}")

    # Return exit code
    failed = sum(1 for r in results if r["status"] in ["fail", "error"])
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
