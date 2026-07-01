package com.zia.app.data.repository

import com.zia.app.data.api.ApiClient
import com.zia.app.data.api.models.BriefingRequest
import com.zia.app.data.api.models.BriefingResponse
import com.zia.app.data.api.models.RoutineStatsResponse
import com.zia.app.data.api.models.SuggestionResponse
import com.zia.app.data.api.models.WeeklyReviewResponse
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class BriefingRepository @Inject constructor(
    private val apiClient: ApiClient
) {
    suspend fun getDailyBriefing(timeOfDay: String? = null): Result<BriefingResponse> {
        return try {
            Result.success(apiClient.getDailyBriefing(BriefingRequest(timeOfDay)))
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun getRoutineStats(): Result<RoutineStatsResponse> {
        return try {
            Result.success(apiClient.getRoutineStats())
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun getSuggestions(): Result<List<SuggestionResponse>> {
        return try {
            Result.success(apiClient.getSuggestions())
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun getWeeklyReview(): Result<WeeklyReviewResponse> {
        return try {
            Result.success(apiClient.getWeeklyReview())
        } catch (e: Exception) {
            Result.failure(e)
        }
    }
}
