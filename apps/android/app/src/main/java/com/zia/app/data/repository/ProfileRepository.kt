package com.zia.app.data.repository

import com.google.gson.JsonObject
import com.zia.app.data.api.ApiClient
import com.zia.app.data.api.models.HouseholdUpsertRequest
import com.zia.app.data.api.models.ProfilePatch
import com.zia.app.data.api.models.ProfileResponse
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class ProfileRepository @Inject constructor(
    private val apiClient: ApiClient
) {
    private var cachedProfile: ProfileResponse? = null

    suspend fun getProfile(forceRefresh: Boolean = false): Result<ProfileResponse> {
        if (!forceRefresh && cachedProfile != null) return Result.success(cachedProfile!!)
        return try {
            val profile = apiClient.getProfile()
            cachedProfile = profile
            Result.success(profile)
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun updateProfile(patch: ProfilePatch, jwt: String? = null): Result<ProfileResponse> {
        return try {
            val profile = apiClient.updateProfile(patch, jwt?.let { "Bearer $it" })
            cachedProfile = profile
            Result.success(profile)
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun upsertHousehold(prefs: JsonObject): Result<Unit> {
        return try {
            apiClient.upsertHousehold(HouseholdUpsertRequest(prefs))
            Result.success(Unit)
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    fun clearCache() { cachedProfile = null }
}
