from sqlalchemy import Boolean, String, Integer, DateTime, JSON, ForeignKey, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import Optional
from .base import Base

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    apple_sub: Mapped[Optional[str]] = mapped_column(String(128), unique=True, nullable=True, index=True)
    google_id: Mapped[Optional[str]] = mapped_column(String(128), unique=True, nullable=True, index=True)
    email: Mapped[Optional[str]] = mapped_column(String(256), nullable=True)
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))

class Household(Base):
    __tablename__ = "households"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    prefs: Mapped[dict] = mapped_column(JSON)  # {adults,kidsAges,allergies,cuisines}
    user = relationship("User")

class AgentRun(Base):
    __tablename__ = "agent_runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    graph: Mapped[str] = mapped_column(String(64))
    state: Mapped[dict] = mapped_column(JSON)
    cost_cents: Mapped[int] = mapped_column(Integer, default=0)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0)
    models_used: Mapped[Optional[dict]] = mapped_column(JSON, default=None)
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))

# Optional ORM wrapper for vectors (we will mostly use SQL for ANN queries)
class Vector(Base):
    __tablename__ = "vectors"
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(32))
    doc_id: Mapped[str] = mapped_column(String(128))
    embedding: Mapped[str] = mapped_column(String)  # store as text; use SQL for vector ops
    meta: Mapped[Optional[dict]] = mapped_column(JSON, default=None)

class Feedback(Base):
    __tablename__ = "feedback"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer)
    run_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    signal: Mapped[str] = mapped_column(String(16))  # up/down/edit
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))

class RunMetric(Base):
    __tablename__ = "run_metrics"
    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(Integer)
    latency_ms: Mapped[int] = mapped_column(Integer)
    cost_cents: Mapped[int] = mapped_column(Integer)
    model_meta: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))

class AIArtifact(Base):
    __tablename__ = "ai_artifacts"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    artifact_type: Mapped[str] = mapped_column(String(32), index=True)  # meal_plan, bedtime_routine
    title: Mapped[str] = mapped_column(String(256))
    payload: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    user = relationship("User")


class UserFeedback(Base):
    """Enhanced user feedback on AI-generated content with reason tags."""
    __tablename__ = "user_feedback"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    feedback_type: Mapped[str] = mapped_column(String(50), nullable=False)  # 'thumbs_up', 'thumbs_down'
    target_type: Mapped[str] = mapped_column(String(50), nullable=False)    # 'artifact', 'chat_response', 'assist_response'
    target_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    run_id: Mapped[int | None] = mapped_column(ForeignKey("agent_runs.id", ondelete="SET NULL"), nullable=True)
    intent: Mapped[str | None] = mapped_column(String(50), nullable=True)
    reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    reason_tags: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    context: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    updated_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class RoutineRun(Base):
    """Tracks execution of a routine (bedtime, morning, etc.)."""
    __tablename__ = "routine_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    artifact_id: Mapped[int | None] = mapped_column(ForeignKey("ai_artifacts.id", ondelete="SET NULL"), nullable=True)
    routine_type: Mapped[str] = mapped_column(String(50), nullable=False)  # 'bedtime', 'morning', 'nap'
    started_at: Mapped[str] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[str | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'in_progress'"))
    steps_completed: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    total_steps: Mapped[int] = mapped_column(Integer, nullable=False)
    step_times: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # [{step_order, started_at, completed_at, skipped}]
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 1-5 star rating
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class GrocerySession(Base):
    """Tracks a grocery shopping trip with item checklist."""
    __tablename__ = "grocery_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    artifact_id: Mapped[int | None] = mapped_column(ForeignKey("ai_artifacts.id", ondelete="SET NULL"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'in_progress'"))
    started_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    completed_at: Mapped[str | None] = mapped_column(DateTime(timezone=True), nullable=True)
    items: Mapped[dict] = mapped_column(JSON, nullable=False)  # [{name, aisle, quantity, unit, checked, checked_at, skipped}]
    items_total: Mapped[int] = mapped_column(Integer, nullable=False)
    items_checked: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    auto_add_to_pantry: Mapped[bool] = mapped_column(server_default=text("true"))
    store_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class Conversation(Base):
    """A chat conversation/session for multi-turn memory."""
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'active'"))
    message_count: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    last_message_at: Mapped[str | None] = mapped_column(DateTime(timezone=True), nullable=True)
    extra_data: Mapped[dict | None] = mapped_column("metadata", JSON, nullable=True)  # Column named 'metadata' in DB
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    updated_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class ConversationMessage(Base):
    """A message in a conversation."""
    __tablename__ = "conversation_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # 'user', 'assistant'
    content: Mapped[str] = mapped_column(Text, nullable=False)
    intent: Mapped[str | None] = mapped_column(String(50), nullable=True)
    run_id: Mapped[int | None] = mapped_column(ForeignKey("agent_runs.id", ondelete="SET NULL"), nullable=True)
    artifact_id: Mapped[int | None] = mapped_column(ForeignKey("ai_artifacts.id", ondelete="SET NULL"), nullable=True)
    extra_data: Mapped[dict | None] = mapped_column("metadata", JSON, nullable=True)  # Column named 'metadata' in DB
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class HouseholdMember(Base):
    """Links users to shared households."""
    __tablename__ = "household_members"

    id: Mapped[int] = mapped_column(primary_key=True)
    household_id: Mapped[int] = mapped_column(ForeignKey("households.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'member'"))
    joined_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class HouseholdInvite(Base):
    """Shareable invite codes for household joining."""
    __tablename__ = "household_invites"

    id: Mapped[int] = mapped_column(primary_key=True)
    household_id: Mapped[int] = mapped_column(ForeignKey("households.id", ondelete="CASCADE"), nullable=False)
    invite_code: Mapped[str] = mapped_column(String(8), nullable=False, unique=True, index=True)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    accepted_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'pending'"))
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    accepted_at: Mapped[str | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[str] = mapped_column(DateTime(timezone=True), nullable=False)


class DeviceToken(Base):
    """Stores device push notification tokens."""
    __tablename__ = "device_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    device_token: Mapped[str] = mapped_column(String(512), nullable=False, unique=True, index=True)
    platform: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'ios'"))  # 'ios', 'android'
    app_version: Mapped[str | None] = mapped_column(String(20), nullable=True)
    is_active: Mapped[bool] = mapped_column(server_default=text("true"))
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    updated_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class NotificationLog(Base):
    """Tracks sent notifications for frequency limiting."""
    __tablename__ = "notification_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    notification_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    notification_id: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    body: Mapped[str | None] = mapped_column(String(500), nullable=True)
    deep_link: Mapped[str | None] = mapped_column(String(200), nullable=True)
    sent_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    delivered_at: Mapped[str | None] = mapped_column(DateTime(timezone=True), nullable=True)
    opened_at: Mapped[str | None] = mapped_column(DateTime(timezone=True), nullable=True)
    extra_data: Mapped[dict | None] = mapped_column("metadata", JSON, nullable=True)


class Referral(Base):
    """Referral program — invite a family, both get 1 month of Plus free."""
    __tablename__ = "referrals"

    id: Mapped[int] = mapped_column(primary_key=True)
    referrer_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    referral_code: Mapped[str] = mapped_column(String(12), nullable=False, unique=True, index=True)
    referee_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'pending'"))
    referrer_rewarded: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    referee_rewarded: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    redeemed_at: Mapped[str | None] = mapped_column(DateTime(timezone=True), nullable=True)
