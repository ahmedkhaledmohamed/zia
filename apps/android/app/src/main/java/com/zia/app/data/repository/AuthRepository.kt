package com.zia.app.data.repository

import com.zia.app.data.api.ApiClient
import com.zia.app.data.api.models.GoogleSignInRequest
import com.zia.app.data.api.models.RefreshTokenRequest
import com.zia.app.domain.AppSession
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class AuthRepository @Inject constructor(
    private val apiClient: ApiClient,
    private val appSession: AppSession
) {
    suspend fun signInWithGoogle(idToken: String): Result<Int> {
        return try {
            val response = apiClient.signInWithGoogle(GoogleSignInRequest(idToken))
            appSession.signIn(response.userId, response.jwt)
            Result.success(response.userId)
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun refreshToken(): Result<Unit> {
        val currentJwt = appSession.jwt ?: return Result.failure(Exception("No token"))
        return try {
            val response = apiClient.refreshToken(RefreshTokenRequest(currentJwt))
            appSession.updateJwt(response.jwt)
            Result.success(Unit)
        } catch (e: Exception) {
            Result.failure(e)
        }
    }
}
