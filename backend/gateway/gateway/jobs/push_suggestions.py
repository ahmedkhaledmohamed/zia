"""
Push Suggestion Job — M4.2 Proactive AI v2.

Generates and sends proactive push notifications with context-aware
suggestions. Designed to be called by a scheduler (cron, APScheduler,
or external trigger via /v1/admin/trigger-push-suggestions).

Sends at most 1 push per user per trigger to avoid notification fatigue.
"""
import traceback
from datetime import datetime, timezone
from typing import List, Dict, Any

from sqlalchemy import text

from gateway.db.session import SessionLocal
from gateway.services.suggestions import generate_suggestions
from gateway.services.push_notifications import (
    get_user_device_tokens,
    send_push_notification,
)
from gateway.services import analytics


def get_pushable_user_ids(db) -> List[int]:
    """Get user IDs that have push tokens and notifications enabled."""
    try:
        result = db.execute(
            text("""
                SELECT DISTINCT user_id FROM device_tokens
                WHERE updated_at > NOW() - INTERVAL '90 days'
            """)
        ).fetchall()
        return [row[0] for row in result]
    except Exception:
        traceback.print_exc()
        return []


async def run_push_suggestions(
    strategy: str = "conservative",
    dry_run: bool = False,
) -> Dict[str, Any]:
    """
    Generate and send proactive push notifications.

    Args:
        strategy: Suggestion strategy — "aggressive", "conservative", or "control".
            - aggressive: send if top suggestion score >= 0.3
            - conservative: send if top suggestion score >= 0.6
            - control: do not send (baseline)
        dry_run: If True, compute suggestions but don't send push.

    Returns:
        Summary dict: {users_checked, pushes_sent, suggestions_generated, errors}
    """
    score_threshold = {
        "aggressive": 0.3,
        "conservative": 0.6,
        "control": 999.0,  # Never send
    }.get(strategy, 0.6)

    stats = {
        "users_checked": 0,
        "pushes_sent": 0,
        "pushes_previewed": 0,
        "suggestions_generated": 0,
        "errors": 0,
        "strategy": strategy,
        "dry_run": dry_run,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    with SessionLocal() as db:
        user_ids = get_pushable_user_ids(db)
        stats["users_checked"] = len(user_ids)

        for user_id in user_ids:
            try:
                # Generate suggestions with relevance scoring
                suggestions = generate_suggestions(
                    user_id=user_id,
                    limit=1,
                    db=db,
                )

                if not suggestions:
                    continue

                top = suggestions[0]
                stats["suggestions_generated"] += 1

                # Check relevance score threshold
                relevance = top.get("relevance_score", 0.5)
                if relevance < score_threshold:
                    continue

                if dry_run:
                    stats["pushes_previewed"] += 1
                    continue

                # Get device tokens
                tokens = get_user_device_tokens(db, user_id)
                if not tokens:
                    continue

                # Build push payload
                notification = {
                    "title": top["title"],
                    "body": top["description"],
                    "deep_link": f"zia://{top.get('deep_link', 'chat')}",
                    "data": {
                        "type": "proactive_suggestion",
                        "suggestion_id": top["id"],
                        "action_prompt": top.get("context", {}).get("prompt", ""),
                    },
                }

                # Send to all registered devices
                delivered = 0
                for token_info in tokens:
                    sent = await send_push_notification(
                        device_token=token_info["token"],
                        platform=token_info.get("platform", "ios"),
                        notification=notification,
                    )
                    if sent:
                        stats["pushes_sent"] += 1
                        delivered += 1

                # Track analytics
                if delivered:
                    analytics.capture(user_id, "suggestion_push_sent", {
                        "suggestion_id": top["id"],
                        "suggestion_type": top["type"],
                        "relevance_score": relevance,
                        "strategy": strategy,
                        "devices_sent": delivered,
                    })

            except Exception:
                traceback.print_exc()
                stats["errors"] += 1

    return stats
