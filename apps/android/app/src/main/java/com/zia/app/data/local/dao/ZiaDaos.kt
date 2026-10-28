package com.zia.app.data.local.dao

import androidx.room.*
import com.zia.app.data.local.entity.*
import kotlinx.coroutines.flow.Flow

@Dao
interface ArtifactDao {
    @Query("SELECT * FROM cached_artifacts ORDER BY createdAt DESC")
    fun getAll(): Flow<List<CachedArtifact>>

    @Query("SELECT * FROM cached_artifacts WHERE artifactType = :type ORDER BY createdAt DESC")
    fun getByType(type: String): Flow<List<CachedArtifact>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertAll(artifacts: List<CachedArtifact>)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insert(artifact: CachedArtifact)

    @Query("DELETE FROM cached_artifacts WHERE id = :id")
    suspend fun deleteById(id: Int)

    @Query("DELETE FROM cached_artifacts")
    suspend fun deleteAll()
}

@Dao
interface BriefingDao {
    @Query("SELECT * FROM cached_briefings WHERE id = 1")
    suspend fun get(): CachedBriefing?

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insert(briefing: CachedBriefing)

    @Query("DELETE FROM cached_briefings")
    suspend fun deleteAll()
}

@Dao
interface ProfileDao {
    @Query("SELECT * FROM cached_profile LIMIT 1")
    suspend fun get(): CachedProfile?

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insert(profile: CachedProfile)

    @Query("DELETE FROM cached_profile")
    suspend fun deleteAll()
}

@Dao
interface GrocerySessionDao {
    @Query("SELECT * FROM cached_grocery_sessions WHERE status = 'active' LIMIT 1")
    suspend fun getActive(): CachedGrocerySession?

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insert(session: CachedGrocerySession)

    @Query("DELETE FROM cached_grocery_sessions")
    suspend fun deleteAll()
}

@Dao
interface SuggestionDao {
    @Query("SELECT * FROM cached_suggestions")
    suspend fun getAll(): List<CachedSuggestion>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertAll(suggestions: List<CachedSuggestion>)

    @Query("DELETE FROM cached_suggestions")
    suspend fun deleteAll()
}
