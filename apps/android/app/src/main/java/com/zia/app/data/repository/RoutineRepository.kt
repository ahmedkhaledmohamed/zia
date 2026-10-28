package com.zia.app.data.repository

import com.zia.app.data.api.ApiClient
import com.zia.app.data.api.models.*
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class RoutineRepository @Inject constructor(
    private val apiClient: ApiClient
) {
    suspend fun startRun(artifactId: Int, routineType: String): Result<RoutineRunResponse> {
        return try {
            Result.success(apiClient.startRoutineRun(RoutineRunCreateRequest(artifactId, routineType)))
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun completeStep(runId: Int, stepOrder: Int, durationSeconds: Int? = null): Result<RoutineRunResponse> {
        return try {
            Result.success(apiClient.completeRoutineStep(runId, RoutineStepCompleteRequest(stepOrder, durationSeconds)))
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun completeRun(runId: Int): Result<RoutineRunResponse> {
        return try {
            Result.success(apiClient.completeRoutineRun(runId))
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun getStats(): Result<RoutineStatsResponse> {
        return try {
            Result.success(apiClient.getRoutineStats())
        } catch (e: Exception) {
            Result.failure(e)
        }
    }
}
