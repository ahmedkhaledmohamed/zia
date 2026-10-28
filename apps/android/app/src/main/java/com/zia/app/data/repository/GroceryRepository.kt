package com.zia.app.data.repository

import com.zia.app.data.api.ApiClient
import com.zia.app.data.api.models.*
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class GroceryRepository @Inject constructor(
    private val apiClient: ApiClient
) {
    suspend fun startSession(items: List<GroceryItemRequest>, artifactId: Int? = null): Result<GrocerySessionResponse> {
        return try {
            Result.success(apiClient.startGrocerySession(GrocerySessionCreateRequest(items, artifactId)))
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun getActiveSession(): Result<ActiveGrocerySessionResponse> {
        return try {
            Result.success(apiClient.getActiveGrocerySession())
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun checkItem(sessionId: Int, itemName: String, checked: Boolean): Result<GrocerySessionResponse> {
        return try {
            Result.success(apiClient.checkGroceryItem(sessionId, CheckItemRequest(itemName, checked)))
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun completeSession(sessionId: Int): Result<GrocerySessionResponse> {
        return try {
            Result.success(apiClient.completeGrocerySession(sessionId))
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun abandonSession(sessionId: Int): Result<Unit> {
        return try {
            apiClient.abandonGrocerySession(sessionId)
            Result.success(Unit)
        } catch (e: Exception) {
            Result.failure(e)
        }
    }
}
