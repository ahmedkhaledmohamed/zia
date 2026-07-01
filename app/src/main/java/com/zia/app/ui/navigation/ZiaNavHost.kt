package com.zia.app.ui.navigation

import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ChatBubble
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.outlined.ChatBubbleOutline
import androidx.compose.material.icons.outlined.Home
import androidx.compose.material.icons.outlined.Person
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.navigation.NavDestination.Companion.hierarchy
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import com.zia.app.ui.chat.ChatScreen
import com.zia.app.ui.chores.ChoresScreen
import com.zia.app.ui.home.HomeScreen
import com.zia.app.ui.home.WeeklyReviewScreen
import com.zia.app.ui.meals.GroceryChecklistScreen
import com.zia.app.ui.meals.MealPlannerScreen
import com.zia.app.ui.profile.ProfileScreen
import com.zia.app.ui.profile.SavedArtifactsScreen
import com.zia.app.ui.routines.BedtimeRoutineScreen

enum class ZiaTab(
    val route: String,
    val label: String,
    val selectedIcon: ImageVector,
    val unselectedIcon: ImageVector
) {
    Home("home", "Home", Icons.Filled.Home, Icons.Outlined.Home),
    Chat("chat", "Chat", Icons.Filled.ChatBubble, Icons.Outlined.ChatBubbleOutline),
    Profile("profile", "Profile", Icons.Filled.Person, Icons.Outlined.Person)
}

object Routes {
    const val MEAL_PLANNER = "meal_planner"
    const val GROCERY_CHECKLIST = "grocery_checklist"
    const val BEDTIME_ROUTINE = "bedtime_routine"
    const val CHORES = "chores"
    const val SAVED_ARTIFACTS = "saved_artifacts"
    const val WEEKLY_REVIEW = "weekly_review"
}

@Composable
fun ZiaNavHost() {
    val navController = rememberNavController()
    val navBackStackEntry by navController.currentBackStackEntryAsState()
    val currentDestination = navBackStackEntry?.destination

    val showBottomBar = ZiaTab.entries.any { tab ->
        currentDestination?.hierarchy?.any { it.route == tab.route } == true
    }

    Scaffold(
        bottomBar = {
            if (showBottomBar) {
                NavigationBar {
                    ZiaTab.entries.forEach { tab ->
                        val selected = currentDestination?.hierarchy?.any { it.route == tab.route } == true
                        NavigationBarItem(
                            icon = {
                                Icon(
                                    imageVector = if (selected) tab.selectedIcon else tab.unselectedIcon,
                                    contentDescription = tab.label
                                )
                            },
                            label = { Text(tab.label) },
                            selected = selected,
                            onClick = {
                                navController.navigate(tab.route) {
                                    popUpTo(navController.graph.findStartDestination().id) {
                                        saveState = true
                                    }
                                    launchSingleTop = true
                                    restoreState = true
                                }
                            }
                        )
                    }
                }
            }
        }
    ) { innerPadding ->
        NavHost(
            navController = navController,
            startDestination = ZiaTab.Home.route,
            modifier = Modifier.padding(innerPadding)
        ) {
            // Tab destinations
            composable(ZiaTab.Home.route) { HomeScreen() }
            composable(ZiaTab.Chat.route) { ChatScreen() }
            composable(ZiaTab.Profile.route) { ProfileScreen() }

            // Feature screens
            composable(Routes.MEAL_PLANNER) {
                MealPlannerScreen(onBack = { navController.popBackStack() })
            }
            composable(Routes.GROCERY_CHECKLIST) {
                GroceryChecklistScreen(onBack = { navController.popBackStack() })
            }
            composable(Routes.BEDTIME_ROUTINE) {
                BedtimeRoutineScreen(onBack = { navController.popBackStack() })
            }
            composable(Routes.CHORES) {
                ChoresScreen(onBack = { navController.popBackStack() })
            }
            composable(Routes.SAVED_ARTIFACTS) {
                SavedArtifactsScreen(onBack = { navController.popBackStack() })
            }
            composable(Routes.WEEKLY_REVIEW) {
                WeeklyReviewScreen(onBack = { navController.popBackStack() })
            }
        }
    }
}
