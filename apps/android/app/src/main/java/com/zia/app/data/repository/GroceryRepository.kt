package com.zia.app.data.repository

import com.zia.app.data.api.ApiClient
import com.zia.app.data.api.models.*
import javax.inject.Inject
import javax.inject.Singleton
import kotlinx.coroutines.CancellationException

@Singleton
class GroceryRepository @Inject constructor(private val apiClient: ApiClient) {
    private suspend fun <T> request(block: suspend () -> T): Result<T> = try {
        Result.success(block())
    } catch (e: CancellationException) {
        throw e
    } catch (e: Exception) {
        Result.failure(e)
    }

    suspend fun startSession(artifactId: Int, usePantry: Boolean): Result<GrocerySessionResponse> = request {
        // The server reloads the household-authorized saved plan and derives current amounts.
        apiClient.startGrocerySession(GrocerySessionCreateRequest(emptyList(), artifactId, usePantry = usePantry))
    }

    suspend fun getActiveSession(): Result<ActiveGrocerySessionResponse> = request { apiClient.getActiveGrocerySession() }

    suspend fun getSession(id: Int): Result<GrocerySessionResponse> = request { apiClient.getGrocerySession(id) }

    suspend fun checkItem(sessionId: Int, itemName: String, unit: String, checked: Boolean): Result<GroceryProgressResponse> = request {
        apiClient.checkGroceryItem(sessionId, CheckItemRequest(itemName, checked, unit))
    }

    suspend fun completeSession(sessionId: Int): Result<GroceryProgressResponse> = request { apiClient.completeGrocerySession(sessionId) }

    suspend fun abandonSession(sessionId: Int): Result<Unit> = request {
        val response = apiClient.abandonGrocerySession(sessionId)
        if (!response.isSuccessful) throw retrofit2.HttpException(response)
    }
}
