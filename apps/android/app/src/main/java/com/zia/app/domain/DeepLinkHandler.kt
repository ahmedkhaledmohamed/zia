package com.zia.app.domain

import android.content.Intent
import android.net.Uri
import javax.inject.Inject
import javax.inject.Singleton

enum class DeepLinkDestination {
    Home, Chat, MealPlanner, BedtimeRoutine, Chores, GroceryChecklist, Profile, Briefing, WeeklyReview, SavedArtifacts
}

@Singleton
class DeepLinkHandler @Inject constructor() {

    fun resolve(intent: Intent?): DeepLinkDestination? {
        val uri = intent?.data ?: return null
        return resolve(uri)
    }

    fun resolve(uri: Uri): DeepLinkDestination? {
        if (uri.scheme != "zia") return null
        return when (uri.host) {
            "home" -> DeepLinkDestination.Home
            "chat" -> DeepLinkDestination.Chat
            "meals", "mealplanner" -> DeepLinkDestination.MealPlanner
            "routines", "bedtime" -> DeepLinkDestination.BedtimeRoutine
            "chores" -> DeepLinkDestination.Chores
            "grocery" -> DeepLinkDestination.GroceryChecklist
            "profile" -> DeepLinkDestination.Profile
            "briefing" -> DeepLinkDestination.Briefing
            "review" -> DeepLinkDestination.WeeklyReview
            "saved", "artifacts" -> DeepLinkDestination.SavedArtifacts
            else -> null
        }
    }

    fun toRoute(destination: DeepLinkDestination): String {
        return when (destination) {
            DeepLinkDestination.Home -> "home"
            DeepLinkDestination.Chat -> "chat"
            DeepLinkDestination.MealPlanner -> "meal_planner"
            DeepLinkDestination.BedtimeRoutine -> "bedtime_routine"
            DeepLinkDestination.Chores -> "chores"
            DeepLinkDestination.GroceryChecklist -> "grocery_checklist"
            DeepLinkDestination.Profile -> "profile"
            DeepLinkDestination.Briefing -> "home"
            DeepLinkDestination.WeeklyReview -> "weekly_review"
            DeepLinkDestination.SavedArtifacts -> "saved_artifacts"
        }
    }
}
