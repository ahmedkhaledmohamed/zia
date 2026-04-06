"""
Data export endpoint for GDPR compliance (M7.5).

Allows users to download all their data as a ZIP file containing
human-readable JSON files. Rate limited to 1 export per 24 hours.
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import text
from gateway.deps import get_db
from gateway.auth.dependencies import get_current_user
from datetime import datetime
import zipfile
import io
import json
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/account", tags=["account"])


@router.get("/export")
async def export_user_data(
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Export all user data as a ZIP file.

    Returns a ZIP containing:
    - profile.json: Household profile and preferences
    - artifacts.json: All saved meal plans, routines, chore schedules
    - conversations.json: Chat history
    - memories.json: Knowledge graph facts
    - usage_summary.json: AI interaction summary by feature
    - README.txt: Explains the data format

    Rate limited to 1 export per 24 hours per user.
    """
    # Rate limit check
    last_export = db.execute(
        text("""
            SELECT created_at FROM notification_logs
            WHERE user_id = :uid AND notification_type = 'data_export'
            ORDER BY created_at DESC LIMIT 1
        """),
        {"uid": user_id},
    ).fetchone()

    if last_export and (datetime.utcnow() - last_export.created_at).total_seconds() < 86400:
        raise HTTPException(
            status_code=429,
            detail="Data export is limited to once per 24 hours.",
        )

    export_data = {}

    # Profile
    try:
        profile_row = db.execute(
            text("SELECT profile_data FROM user_profiles WHERE user_id = :uid"),
            {"uid": user_id},
        ).fetchone()
        export_data["profile"] = (
            json.loads(profile_row.profile_data) if profile_row and profile_row.profile_data else {}
        )
    except Exception:
        export_data["profile"] = {}

    # Artifacts
    try:
        artifacts = db.execute(
            text("""
                SELECT id, artifact_type, title, payload, created_at, updated_at
                FROM ai_artifacts WHERE user_id = :uid ORDER BY created_at DESC
            """),
            {"uid": user_id},
        ).fetchall()
        export_data["artifacts"] = [
            {
                "id": a.id,
                "type": a.artifact_type,
                "title": a.title,
                "content": json.loads(a.payload) if a.payload else {},
                "created": a.created_at.isoformat() if a.created_at else None,
                "updated": a.updated_at.isoformat() if a.updated_at else None,
            }
            for a in artifacts
        ]
    except Exception:
        export_data["artifacts"] = []

    # Conversations
    try:
        conversations = db.execute(
            text("""
                SELECT id, title, created_at FROM conversations
                WHERE user_id = :uid AND deleted_at IS NULL
                ORDER BY created_at DESC
            """),
            {"uid": user_id},
        ).fetchall()

        conv_list = []
        for c in conversations:
            messages = db.execute(
                text("""
                    SELECT role, content, created_at FROM conversation_messages
                    WHERE conversation_id = :cid ORDER BY created_at ASC
                """),
                {"cid": c.id},
            ).fetchall()
            conv_list.append(
                {
                    "id": c.id,
                    "title": c.title,
                    "created": c.created_at.isoformat() if c.created_at else None,
                    "messages": [
                        {
                            "role": m.role,
                            "content": m.content,
                            "created": m.created_at.isoformat() if m.created_at else None,
                        }
                        for m in messages
                    ],
                }
            )
        export_data["conversations"] = conv_list
    except Exception:
        export_data["conversations"] = []

    # Memories / Knowledge Graph
    try:
        memories = db.execute(
            text("""
                SELECT kind, key, value, created_at, expires_at
                FROM user_memories WHERE user_id = :uid AND deleted_at IS NULL
            """),
            {"uid": user_id},
        ).fetchall()
        export_data["memories"] = [
            {
                "kind": m.kind,
                "key": m.key,
                "value": m.value,
                "created": m.created_at.isoformat() if m.created_at else None,
                "expires": m.expires_at.isoformat() if m.expires_at else None,
            }
            for m in memories
        ]
    except Exception:
        export_data["memories"] = []

    # Usage summary
    try:
        usage = db.execute(
            text("""
                SELECT intent, COUNT(*) as count,
                       COALESCE(SUM(total_tokens), 0) as tokens,
                       MIN(created_at) as first_use,
                       MAX(created_at) as last_use
                FROM agent_runs WHERE user_id = :uid
                GROUP BY intent ORDER BY count DESC
            """),
            {"uid": user_id},
        ).fetchall()
        export_data["usage_summary"] = [
            {
                "intent": u.intent,
                "count": u.count,
                "total_tokens": u.tokens,
                "first_use": u.first_use.isoformat() if u.first_use else None,
                "last_use": u.last_use.isoformat() if u.last_use else None,
            }
            for u in usage
        ]
    except Exception:
        export_data["usage_summary"] = []

    # Build ZIP
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for key, data in export_data.items():
            zf.writestr(
                f"{key}.json",
                json.dumps(data, indent=2, default=str, ensure_ascii=False),
            )

        zf.writestr(
            "README.txt",
            f"""Zia Data Export
===============
User ID: {user_id}
Exported: {datetime.utcnow().isoformat()}Z

This archive contains all data associated with your Zia account:

- profile.json: Your household profile, preferences, and settings
- artifacts.json: All saved meal plans, bedtime routines, and chore schedules
- conversations.json: Your full chat history with Zia
- memories.json: Knowledge graph facts Zia has learned about your family
- usage_summary.json: Summary of how you've used Zia (by feature)

For questions or to request data deletion, use the "Delete Account"
option in the app, or contact support.
""",
        )

    zip_buffer.seek(0)

    # Log the export for rate limiting
    try:
        db.execute(
            text("""
                INSERT INTO notification_logs (user_id, notification_type, title, body, created_at)
                VALUES (:uid, 'data_export', 'Data Export', 'User exported their data', NOW())
            """),
            {"uid": user_id},
        )
        db.commit()
    except Exception:
        pass  # Don't fail export if logging fails

    filename = f"zia-export-{user_id}-{datetime.utcnow().strftime('%Y%m%d')}.zip"
    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
