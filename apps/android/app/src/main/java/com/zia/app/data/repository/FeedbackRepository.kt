package com.zia.app.data.repository

import com.zia.app.data.api.ApiClient
import com.zia.app.data.api.models.FeedbackSubmitRequest
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class FeedbackRepository @Inject constructor(
    private val apiClient: ApiClient
) {
    suspend fun submitFeedback(
        feedbackType: String,
        targetType: String,
        targetId: Int? = null,
        runId: Int? = null,
        intent: String? = null,
        reason: String? = null,
        reasonTags: List<String>? = null
    ): Result<Unit> {
        return try {
            apiClient.submitFeedback(
                FeedbackSubmitRequest(feedbackType, targetType, targetId, runId, intent, reason, reasonTags)
            )
            Result.success(Unit)
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun getReasonTags(): Result<Pair<List<String>, List<String>>> {
        return try {
            val tags = apiClient.getReasonTags()
            Result.success(tags.thumbsUp to tags.thumbsDown)
        } catch (e: Exception) {
            Result.failure(e)
        }
    }
}
