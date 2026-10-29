package com.zia.app.data.repository

import com.google.gson.Gson
import com.google.gson.JsonObject
import com.zia.app.data.api.ApiClient
import com.zia.app.data.api.models.ArtifactCreateRequest
import com.zia.app.data.api.models.ArtifactResponse
import com.zia.app.data.local.dao.ArtifactDao
import com.zia.app.data.local.entity.CachedArtifact
import kotlinx.coroutines.CancellationException
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class ArtifactRepository @Inject constructor(
    private val apiClient: ApiClient,
    private val artifactDao: ArtifactDao,
    private val gson: Gson
) {
    suspend fun getArtifacts(type: String? = null): Result<List<ArtifactResponse>> {
        return try {
            val artifacts = apiClient.getArtifacts(type)
            artifactDao.insertAll(artifacts.map { it.toCached(gson) })
            Result.success(artifacts)
        } catch (e: Exception) {
            val cached = if (type != null) {
                artifactDao.getByType(type)
            } else {
                artifactDao.getAll()
            }
            // Flow DAOs — collect once for fallback
            Result.failure(e)
        }
    }

    suspend fun getArtifact(id: Int): Result<ArtifactResponse> = try {
        val artifact = apiClient.getArtifact(id)
        require(artifact.id == id)
        artifactDao.insert(artifact.toCached(gson))
        Result.success(artifact)
    } catch (e: CancellationException) {
        throw e
    } catch (e: Exception) {
        Result.failure(e)
    }

    suspend fun createArtifact(
        artifactType: String,
        title: String,
        payload: JsonObject,
        requestId: String? = null
    ): Result<ArtifactResponse> {
        return try {
            val response = apiClient.createArtifact(ArtifactCreateRequest(artifactType, title, payload, requestId))
            // A successful server save must not become a duplicate retry if local caching fails.
            try {
                artifactDao.insert(response.toCached(gson))
            } catch (e: CancellationException) {
                throw e
            } catch (_: Exception) { /* The server remains authoritative. */ }
            Result.success(response)
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun deleteArtifact(id: Int): Result<Unit> {
        return try {
            val response = apiClient.deleteArtifact(id)
            if (!response.isSuccessful) throw retrofit2.HttpException(response)
            artifactDao.deleteById(id)
            Result.success(Unit)
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun clearCache() = artifactDao.deleteAll()
}

private fun ArtifactResponse.toCached(gson: Gson) = CachedArtifact(
    id = id,
    userId = userId,
    artifactType = artifactType,
    title = title,
    payloadJson = gson.toJson(payload),
    createdAt = createdAt
)
