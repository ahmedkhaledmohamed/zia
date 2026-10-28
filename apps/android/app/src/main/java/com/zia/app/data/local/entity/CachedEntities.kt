package com.zia.app.data.local.entity

import androidx.room.Entity
import androidx.room.PrimaryKey

@Entity(tableName = "cached_artifacts")
data class CachedArtifact(
    @PrimaryKey val id: Int,
    val userId: Int,
    val artifactType: String,
    val title: String,
    val payloadJson: String,
    val createdAt: String,
    val cachedAt: Long = System.currentTimeMillis()
)

@Entity(tableName = "cached_briefings")
data class CachedBriefing(
    @PrimaryKey val id: Int = 1,
    val text: String,
    val briefingType: String?,
    val hasMealPlan: Boolean?,
    val hasRoutine: Boolean?,
    val notificationTitle: String?,
    val notificationBody: String?,
    val cachedAt: Long = System.currentTimeMillis()
)

@Entity(tableName = "cached_profile")
data class CachedProfile(
    @PrimaryKey val userId: Int,
    val profileJson: String,
    val cachedAt: Long = System.currentTimeMillis()
)

@Entity(tableName = "cached_grocery_sessions")
data class CachedGrocerySession(
    @PrimaryKey val id: Int,
    val status: String,
    val itemsJson: String?,
    val itemsTotal: Int?,
    val itemsChecked: Int?,
    val cachedAt: Long = System.currentTimeMillis()
)

@Entity(tableName = "cached_suggestions")
data class CachedSuggestion(
    @PrimaryKey val id: Int,
    val text: String,
    val type: String?,
    val icon: String?,
    val cachedAt: Long = System.currentTimeMillis()
)
