package com.zia.app.data.repository

import com.google.gson.JsonObject
import com.zia.app.data.api.ApiClient
import com.zia.app.data.api.models.ArtifactCreateRequest
import com.zia.app.data.api.models.ArtifactResponse
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class ArtifactRepository @Inject constructor(
    private val apiClient: ApiClient
) {
    suspend fun getArtifacts(type: String? = null): Result<List<ArtifactResponse>> {
        return try {
            Result.success(apiClient.getArtifacts(type))
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun createArtifact(
        artifactType: String,
        title: String,
        payload: JsonObject
    ): Result<ArtifactResponse> {
        return try {
            Result.success(apiClient.createArtifact(ArtifactCreateRequest(artifactType, title, payload)))
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun deleteArtifact(id: Int): Result<Unit> {
        return try {
            apiClient.deleteArtifact(id)
            Result.success(Unit)
        } catch (e: Exception) {
            Result.failure(e)
        }
    }
}
