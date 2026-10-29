package com.zia.app.data.api.models

import com.google.gson.JsonObject
import com.google.gson.annotations.SerializedName

// Auth
data class GoogleSignInRequest(
    @SerializedName("id_token") val idToken: String
)

data class RefreshTokenRequest(
    @SerializedName("current_token") val currentToken: String
)

data class AuthResponse(
    @SerializedName("user_id") val userId: Int,
    val jwt: String
)

// Profile
data class ProfileResponse(
    @SerializedName("user_id") val userId: Int,
    @SerializedName("consent_ai") val consentAi: Boolean?,
    val household: JsonObject?,
    val pantry: JsonObject?,
    val schedule: JsonObject?,
    val preferences: JsonObject?,
    @SerializedName("context_revision") val contextRevision: String? = null,
    @SerializedName("context_reviews") val contextReviews: Map<String, Boolean>? = null,
    @SerializedName("context_write_receipt") val contextWriteReceipt: ContextWriteReceipt? = null
)

data class ProfilePatch(
    val household: JsonObject? = null,
    val pantry: JsonObject? = null,
    val schedule: JsonObject? = null,
    val preferences: JsonObject? = null,
    @SerializedName("consent_ai") val consentAi: Boolean? = null,
    @SerializedName("expected_context_revision") val expectedContextRevision: String? = null,
    @SerializedName("request_id") val requestId: String? = null,
    @SerializedName("review_context") val reviewContext: List<String>? = null
)

data class ContextWriteReceipt(
    @SerializedName("request_id") val requestId: String,
    @SerializedName("applied_revision") val appliedRevision: String,
    @SerializedName("is_current") val isCurrent: Boolean
)

// Conversations
data class ConversationResponse(
    val id: Int,
    val title: String?,
    val status: String,
    @SerializedName("message_count") val messageCount: Int,
    @SerializedName("last_message_at") val lastMessageAt: String?,
    @SerializedName("created_at") val createdAt: String
)

data class MessageResponse(
    val id: Int,
    val role: String,
    val content: String,
    val intent: String?,
    @SerializedName("artifact_id") val artifactId: Int?,
    @SerializedName("created_at") val createdAt: String
)

// Assist (SSE streaming)
data class AssistRequest(
    val goal: String,
    val mode: String? = null,
    @SerializedName("conversation_id") val conversationId: Int? = null,
    @SerializedName("budget_cents") val budgetCents: Int = 10,
    @SerializedName("plan_duration") val planDuration: Int? = null,
    val servings: Int? = null
)

// Artifacts
data class ArtifactResponse(
    val id: Int,
    @SerializedName("user_id") val userId: Int,
    @SerializedName("artifact_type") val artifactType: String,
    val title: String,
    val payload: JsonObject,
    @SerializedName("created_at") val createdAt: String
)

data class ArtifactCreateRequest(
    @SerializedName("artifact_type") val artifactType: String,
    val title: String,
    val payload: JsonObject,
    @SerializedName("request_id") val requestId: String? = null
)

// Briefing
data class BriefingRequest(
    @SerializedName("time_of_day") val timeOfDay: String? = null
)

data class BriefingResponse(
    val text: String,
    @SerializedName("briefing_type") val briefingType: String?,
    @SerializedName("has_meal_plan") val hasMealPlan: Boolean?,
    @SerializedName("has_routine") val hasRoutine: Boolean?,
    val notification: BriefingNotification?
)

data class BriefingNotification(
    val title: String,
    val body: String
)

// Grocery sessions
data class GrocerySessionCreateRequest(
    val items: List<GroceryItemRequest>,
    @SerializedName("artifact_id") val artifactId: Int? = null,
    @SerializedName("auto_add_to_pantry") val autoAddToPantry: Boolean = true,
    @SerializedName("use_pantry") val usePantry: Boolean = false
)

data class GroceryItemRequest(
    val name: String,
    val aisle: String? = null,
    val quantity: Double? = null,
    val unit: String? = null
)

data class GrocerySessionItem(
    val name: String,
    val aisle: String?,
    val quantity: Double?,
    val unit: String?,
    val checked: Boolean,
    @SerializedName("checked_at") val checkedAt: String?,
    val skipped: Boolean
)

data class GrocerySessionResponse(
    val id: Int,
    val status: String?,
    val items: List<GrocerySessionItem>?,
    @SerializedName("items_total") val itemsTotal: Int?,
    @SerializedName("items_checked") val itemsChecked: Int?,
    @SerializedName("artifact_id") val artifactId: Int? = null,
    @SerializedName("auto_add_to_pantry") val autoAddToPantry: Boolean = false,
    val error: String? = null,
    val message: String? = null,
    @SerializedName("active_session") val activeSession: GrocerySessionResponse? = null
)

data class GroceryProgressResponse(
    @SerializedName("session_id") val sessionId: Int,
    @SerializedName("items_checked") val itemsChecked: Int?,
    @SerializedName("items_total") val itemsTotal: Int?,
    val status: String? = null,
    @SerializedName("items_added_to_pantry") val itemsAddedToPantry: List<String>? = null
)

data class ActiveGrocerySessionResponse(
    @SerializedName("has_active_session") val hasActiveSession: Boolean,
    val session: GrocerySessionResponse?
)

data class CheckItemRequest(
    @SerializedName("item_name") val itemName: String,
    val checked: Boolean,
    val unit: String? = null
)

// Routine runs
data class RoutineRunCreateRequest(
    @SerializedName("artifact_id") val artifactId: Int,
    @SerializedName("routine_type") val routineType: String
)

data class RoutineRunResponse(
    val id: Int,
    val status: String,
    @SerializedName("total_steps") val totalSteps: Int?,
    @SerializedName("steps_completed") val stepsCompleted: Int?,
    val steps: List<JsonObject>?
)

data class RoutineStepCompleteRequest(
    @SerializedName("step_order") val stepOrder: Int,
    @SerializedName("duration_seconds") val durationSeconds: Int? = null
)

data class RoutineStatsResponse(
    @SerializedName("current_streak") val currentStreak: Int,
    @SerializedName("longest_streak") val longestStreak: Int,
    @SerializedName("total_completed") val totalCompleted: Int
)

// Suggestions
data class SuggestionResponse(
    val id: Int,
    val text: String,
    val type: String?,
    val icon: String?
)

data class DismissSuggestionRequest(
    @SerializedName("suggestion_id") val suggestionId: Int
)

// Feedback
data class FeedbackSubmitRequest(
    @SerializedName("feedback_type") val feedbackType: String,
    @SerializedName("target_type") val targetType: String,
    @SerializedName("target_id") val targetId: Int? = null,
    @SerializedName("run_id") val runId: Int? = null,
    val intent: String? = null,
    val reason: String? = null,
    @SerializedName("reason_tags") val reasonTags: List<String>? = null
)

data class FeedbackSubmitResponse(
    @SerializedName("feedback_id") val feedbackId: Int,
    val message: String
)

data class ReasonTagsResponse(
    @SerializedName("thumbs_down") val thumbsDown: List<String>,
    @SerializedName("thumbs_up") val thumbsUp: List<String>
)

// Usage
data class UsageSummaryResponse(
    @SerializedName("total_requests") val totalRequests: Int,
    @SerializedName("total_tokens") val totalTokens: Int,
    val tier: String?,
    @SerializedName("remaining_requests") val remainingRequests: Int?
)

// Weekly review
data class WeeklyReviewResponse(
    val text: String,
    val stats: JsonObject?,
    @SerializedName("week_start") val weekStart: String?,
    @SerializedName("week_end") val weekEnd: String?
)

// Account
data class DataSummaryResponse(
    @SerializedName("user_id") val userId: Int,
    @SerializedName("data_counts") val dataCounts: JsonObject
)

// Households
data class HouseholdUpsertRequest(
    val prefs: JsonObject
)

data class HouseholdResponse(
    val id: Int,
    @SerializedName("user_id") val userId: Int,
    val prefs: JsonObject
)

// Push
data class PushRegisterRequest(
    @SerializedName("device_token") val deviceToken: String,
    val platform: String = "android",
    @SerializedName("app_version") val appVersion: String = "1.6.0"
)

// App info
data class AppInfoResponse(
    val name: String,
    val tagline: String,
    val version: String,
    val features: List<AppFeature>?
)

data class AppFeature(
    val icon: String,
    val title: String,
    val description: String
)

// Health
data class HealthResponse(
    val status: String,
    val database: String
)
