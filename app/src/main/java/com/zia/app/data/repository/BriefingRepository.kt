package com.zia.app.data.repository

import com.zia.app.data.api.ApiClient
import com.zia.app.data.api.models.BriefingRequest
import com.zia.app.data.api.models.BriefingResponse
import com.zia.app.data.api.models.RoutineStatsResponse
import com.zia.app.data.api.models.SuggestionResponse
import com.zia.app.data.api.models.WeeklyReviewResponse
import com.zia.app.data.local.dao.BriefingDao
import com.zia.app.data.local.dao.SuggestionDao
import com.zia.app.data.local.entity.CachedBriefing
import com.zia.app.data.local.entity.CachedSuggestion
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class BriefingRepository @Inject constructor(
    private val apiClient: ApiClient,
    private val briefingDao: BriefingDao,
    private val suggestionDao: SuggestionDao
) {
    suspend fun getDailyBriefing(timeOfDay: String? = null): Result<BriefingResponse> {
        return try {
            val briefing = apiClient.getDailyBriefing(BriefingRequest(timeOfDay))
            briefingDao.insert(briefing.toCached())
            Result.success(briefing)
        } catch (e: Exception) {
            val cached = briefingDao.get()
            if (cached != null) {
                Result.success(cached.toResponse())
            } else {
                Result.failure(e)
            }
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
            val suggestions = apiClient.getSuggestions()
            suggestionDao.deleteAll()
            suggestionDao.insertAll(suggestions.map { it.toCached() })
            Result.success(suggestions)
        } catch (e: Exception) {
            val cached = suggestionDao.getAll()
            if (cached.isNotEmpty()) {
                Result.success(cached.map { it.toResponse() })
            } else {
                Result.failure(e)
            }
        }
    }

    suspend fun getWeeklyReview(): Result<WeeklyReviewResponse> {
        return try {
            Result.success(apiClient.getWeeklyReview())
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun clearCache() {
        briefingDao.deleteAll()
        suggestionDao.deleteAll()
    }
}

private fun BriefingResponse.toCached() = CachedBriefing(
    text = text,
    briefingType = briefingType,
    hasMealPlan = hasMealPlan,
    hasRoutine = hasRoutine,
    notificationTitle = notification?.title,
    notificationBody = notification?.body
)

private fun CachedBriefing.toResponse() = BriefingResponse(
    text = text,
    briefingType = briefingType,
    hasMealPlan = hasMealPlan,
    hasRoutine = hasRoutine,
    notification = if (notificationTitle != null) com.zia.app.data.api.models.BriefingNotification(notificationTitle, notificationBody ?: "") else null
)

private fun SuggestionResponse.toCached() = CachedSuggestion(id = id, text = text, type = type, icon = icon)
private fun CachedSuggestion.toResponse() = SuggestionResponse(id = id, text = text, type = type, icon = icon)
