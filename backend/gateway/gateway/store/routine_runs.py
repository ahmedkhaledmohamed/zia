"""Routine run tracking storage layer."""
import json
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional

from gateway.db.connection import get_connection
from gateway.store.profile import upsert_memory


def start_routine_run(
    user_id: int,
    artifact_id: Optional[int],
    routine_type: str,
    total_steps: int,
) -> int:
    """
    Start a new routine run.

    Returns the run ID.
    """
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO routine_runs
                (user_id, artifact_id, routine_type, started_at, status, steps_completed, total_steps, step_times)
            VALUES (%s, %s, %s, %s, 'in_progress', 0, %s, %s)
            RETURNING id
            """,
            (
                user_id,
                artifact_id,
                routine_type,
                datetime.now(timezone.utc),
                total_steps,
                json.dumps([]),
            )
        )
        row = cur.fetchone()
        return row[0] if row else None


def update_step_progress(
    run_id: int,
    user_id: int,
    step_order: int,
    action: str,  # 'start', 'complete', 'skip'
) -> Dict[str, Any]:
    """
    Update progress on a specific step.

    Returns updated run data.
    """
    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as _conn, _conn.cursor() as cur:
        # Get current run
        cur.execute(
            """
            SELECT step_times, steps_completed, total_steps, status
            FROM routine_runs
            WHERE id = %s AND user_id = %s
            """,
            (run_id, user_id)
        )
        row = cur.fetchone()
        if not row:
            return {"error": "Run not found"}

        step_times = row[0] if isinstance(row[0], list) else json.loads(row[0]) if row[0] else []
        steps_completed = row[1]
        total_steps = row[2]
        status = row[3]

        if status != "in_progress":
            return {"error": "Run is not in progress"}

        # Find or create step entry
        step_entry = next((s for s in step_times if s.get("step_order") == step_order), None)

        if action == "start":
            if step_entry:
                step_entry["started_at"] = now
            else:
                step_times.append({
                    "step_order": step_order,
                    "started_at": now,
                    "completed_at": None,
                    "skipped": False,
                })

        elif action == "complete":
            if step_entry:
                step_entry["completed_at"] = now
                step_entry["skipped"] = False
            else:
                step_times.append({
                    "step_order": step_order,
                    "started_at": now,
                    "completed_at": now,
                    "skipped": False,
                })
            steps_completed += 1

        elif action == "skip":
            if step_entry:
                step_entry["completed_at"] = now
                step_entry["skipped"] = True
            else:
                step_times.append({
                    "step_order": step_order,
                    "started_at": now,
                    "completed_at": now,
                    "skipped": True,
                })
            steps_completed += 1

        # Check if routine is complete
        new_status = status
        completed_at = None
        if steps_completed >= total_steps:
            new_status = "completed"
            completed_at = datetime.now(timezone.utc)

        # Update database
        cur.execute(
            """
            UPDATE routine_runs
            SET step_times = %s, steps_completed = %s, status = %s, completed_at = %s
            WHERE id = %s AND user_id = %s
            """,
            (
                json.dumps(step_times),
                steps_completed,
                new_status,
                completed_at,
                run_id,
                user_id,
            )
        )

    return {
        "run_id": run_id,
        "steps_completed": steps_completed,
        "total_steps": total_steps,
        "status": new_status,
        "step_times": step_times,
    }


def complete_routine_run(
    run_id: int,
    user_id: int,
    rating: Optional[int] = None,
    notes: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Mark a routine run as completed.

    Optionally include rating (1-5) and notes.
    Also writes a memory entry for tracking.
    """
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            """
            UPDATE routine_runs
            SET status = 'completed',
                completed_at = %s,
                rating = %s,
                notes = %s
            WHERE id = %s AND user_id = %s
            RETURNING artifact_id, routine_type, started_at, steps_completed, total_steps
            """,
            (
                datetime.now(timezone.utc),
                rating,
                notes,
                run_id,
                user_id,
            )
        )
        row = cur.fetchone()

    if not row:
        return {"error": "Run not found"}

    artifact_id, routine_type, started_at, steps_completed, total_steps = row

    # Write memory for streak tracking
    _write_routine_completion_memory(
        user_id, run_id, routine_type, started_at, rating
    )

    return {
        "run_id": run_id,
        "status": "completed",
        "artifact_id": artifact_id,
        "routine_type": routine_type,
        "steps_completed": steps_completed,
        "total_steps": total_steps,
        "rating": rating,
    }


def abandon_routine_run(run_id: int, user_id: int) -> Dict[str, Any]:
    """Mark a routine run as abandoned."""
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            """
            UPDATE routine_runs
            SET status = 'abandoned', completed_at = %s
            WHERE id = %s AND user_id = %s
            RETURNING steps_completed, total_steps
            """,
            (datetime.now(timezone.utc), run_id, user_id)
        )
        row = cur.fetchone()

    if not row:
        return {"error": "Run not found"}

    return {
        "run_id": run_id,
        "status": "abandoned",
        "steps_completed": row[0],
        "total_steps": row[1],
    }


def get_active_run(user_id: int) -> Optional[Dict[str, Any]]:
    """Get the user's currently active routine run, if any."""
    with get_connection() as _conn, _conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, artifact_id, routine_type, started_at, steps_completed, total_steps, step_times
            FROM routine_runs
            WHERE user_id = %s AND status = 'in_progress'
            ORDER BY started_at DESC
            LIMIT 1
            """,
            (user_id,)
        )
        row = cur.fetchone()

    if not row:
        return None

    return {
        "run_id": row[0],
        "artifact_id": row[1],
        "routine_type": row[2],
        "started_at": row[3].isoformat() if row[3] else None,
        "steps_completed": row[4],
        "total_steps": row[5],
        "step_times": row[6] if isinstance(row[6], list) else json.loads(row[6]) if row[6] else [],
    }


def get_routine_stats(user_id: int, days: int = 30) -> Dict[str, Any]:
    """
    Get routine completion statistics for the user.

    Returns streak info, completion rates, average duration, etc.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    with get_connection() as _conn, _conn.cursor() as cur:
        # Get completion counts
        cur.execute(
            """
            SELECT
                COUNT(*) as total,
                COUNT(*) FILTER (WHERE status = 'completed') as completed,
                COUNT(*) FILTER (WHERE status = 'abandoned') as abandoned,
                AVG(EXTRACT(EPOCH FROM (completed_at - started_at)) / 60)
                    FILTER (WHERE status = 'completed') as avg_duration_minutes,
                AVG(rating) FILTER (WHERE rating IS NOT NULL) as avg_rating
            FROM routine_runs
            WHERE user_id = %s AND started_at >= %s
            """,
            (user_id, cutoff)
        )
        row = cur.fetchone()
        total, completed, abandoned, avg_duration, avg_rating = row if row else (0, 0, 0, None, None)

        # Calculate current streak
        cur.execute(
            """
            SELECT DATE(started_at AT TIME ZONE 'UTC') as run_date
            FROM routine_runs
            WHERE user_id = %s AND status = 'completed'
            ORDER BY started_at DESC
            """,
            (user_id,)
        )
        dates = [row[0] for row in cur.fetchall()]

        streak = 0
        if dates:
            today = datetime.now(timezone.utc).date()
            expected_date = today
            for d in dates:
                if d == expected_date or d == expected_date - timedelta(days=1):
                    streak += 1
                    expected_date = d - timedelta(days=1)
                else:
                    break

    return {
        "total_runs": total,
        "completed_runs": completed,
        "abandoned_runs": abandoned,
        "completion_rate": round(completed / total * 100, 1) if total > 0 else 0,
        "avg_duration_minutes": round(avg_duration, 1) if avg_duration else None,
        "avg_rating": round(avg_rating, 1) if avg_rating else None,
        "current_streak": streak,
        "days_analyzed": days,
    }


def _write_routine_completion_memory(
    user_id: int,
    run_id: int,
    routine_type: str,
    started_at: datetime,
    rating: Optional[int],
) -> None:
    """Write a memory entry for routine completion."""
    memory_value = {
        "domain": "routines",
        "run_id": run_id,
        "routine_type": routine_type,
        "completed_date": started_at.date().isoformat() if started_at else None,
        "rating": rating,
    }

    key = f"routines/run/{run_id}"
    upsert_memory(
        user_id=user_id,
        kind="fact",
        key=key,
        value=memory_value,
        ttl_days=365  # Keep for a year for streak tracking
    )
