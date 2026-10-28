package com.zia.app.data.local

import android.content.Context
import androidx.room.Database
import androidx.room.Room
import androidx.room.RoomDatabase
import com.zia.app.data.local.dao.*
import com.zia.app.data.local.entity.*
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.android.qualifiers.ApplicationContext
import dagger.hilt.components.SingletonComponent
import javax.inject.Singleton

@Database(
    entities = [
        CachedArtifact::class,
        CachedBriefing::class,
        CachedProfile::class,
        CachedGrocerySession::class,
        CachedSuggestion::class
    ],
    version = 1,
    exportSchema = false
)
abstract class ZiaDatabase : RoomDatabase() {
    abstract fun artifactDao(): ArtifactDao
    abstract fun briefingDao(): BriefingDao
    abstract fun profileDao(): ProfileDao
    abstract fun grocerySessionDao(): GrocerySessionDao
    abstract fun suggestionDao(): SuggestionDao
}

@Module
@InstallIn(SingletonComponent::class)
object DatabaseModule {

    @Provides
    @Singleton
    fun provideDatabase(@ApplicationContext context: Context): ZiaDatabase {
        return Room.databaseBuilder(
            context,
            ZiaDatabase::class.java,
            "zia_cache.db"
        ).fallbackToDestructiveMigration().build()
    }

    @Provides fun provideArtifactDao(db: ZiaDatabase) = db.artifactDao()
    @Provides fun provideBriefingDao(db: ZiaDatabase) = db.briefingDao()
    @Provides fun provideProfileDao(db: ZiaDatabase) = db.profileDao()
    @Provides fun provideGrocerySessionDao(db: ZiaDatabase) = db.grocerySessionDao()
    @Provides fun provideSuggestionDao(db: ZiaDatabase) = db.suggestionDao()
}
