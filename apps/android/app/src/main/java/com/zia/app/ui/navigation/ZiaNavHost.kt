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
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.navigation.NavType
import androidx.navigation.navArgument
import androidx.navigation.NavDestination.Companion.hierarchy
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import androidx.hilt.navigation.compose.hiltViewModel
import com.zia.app.ui.chat.ChatScreen
import com.zia.app.ui.chores.ChoresScreen
import com.zia.app.ui.home.HomeScreen
import com.zia.app.ui.home.WeeklyReviewScreen
import com.zia.app.ui.meals.GroceryChecklistScreen
import com.zia.app.ui.meals.MealPlannerScreen
import com.zia.app.ui.profile.ProfileScreen
import com.zia.app.ui.profile.ProfileViewModel
import com.zia.app.ui.profile.HouseholdDetailsScreen
import com.zia.app.ui.profile.UsageScreen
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
    const val HOUSEHOLD = "household"
    const val USAGE = "usage"
}

@Composable
fun ZiaNavHost(initialMission: String? = null, onInitialMissionConsumed: () -> Unit = {}) {
    val navController = rememberNavController()
    val navBackStackEntry by navController.currentBackStackEntryAsState()
    val currentDestination = navBackStackEntry?.destination

    LaunchedEffect(initialMission) {
        val target = when (initialMission) {
            "meals" -> Routes.MEAL_PLANNER
            "routines" -> Routes.BEDTIME_ROUTINE
            "chores" -> Routes.CHORES
            else -> null
        }
        if (target != null) navController.navigate(target) { launchSingleTop = true }
        if (initialMission != null) onInitialMissionConsumed()
    }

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
            composable(ZiaTab.Home.route) {
                HomeScreen(
                    onMeals = { navController.navigate(Routes.MEAL_PLANNER) },
                    onRoutines = { navController.navigate(Routes.BEDTIME_ROUTINE) },
                    onChores = { navController.navigate(Routes.CHORES) },
                    onChat = { navController.navigate(ZiaTab.Chat.route) { launchSingleTop = true } },
                    onSavedPlans = { navController.navigate(Routes.SAVED_ARTIFACTS) },
                    onShopping = { navController.navigate(Routes.GROCERY_CHECKLIST) }
                )
            }
            composable(ZiaTab.Chat.route) { ChatScreen() }
            composable(ZiaTab.Profile.route) {
                ProfileScreen(
                    onHousehold = { navController.navigate(Routes.HOUSEHOLD) },
                    onSavedPlans = { navController.navigate(Routes.SAVED_ARTIFACTS) },
                    onUsage = { navController.navigate(Routes.USAGE) }
                )
            }

            // Feature screens
            composable("${Routes.MEAL_PLANNER}?artifactId={artifactId}",
                arguments = listOf(navArgument("artifactId") { type = NavType.IntType; defaultValue = -1 })) {
                MealPlannerScreen(onBack = { navController.popBackStack() }, onShopping = { id, usePantry ->
                    navController.navigate("${Routes.GROCERY_CHECKLIST}?artifactId=$id&usePantry=$usePantry") { launchSingleTop = true }
                })
            }
            composable("${Routes.GROCERY_CHECKLIST}?artifactId={artifactId}&usePantry={usePantry}",
                arguments = listOf(navArgument("artifactId") { type = NavType.IntType; defaultValue = -1 },
                    navArgument("usePantry") { type = NavType.BoolType; defaultValue = true })) {
                GroceryChecklistScreen(onBack = { navController.popBackStack() })
            }
            composable(Routes.BEDTIME_ROUTINE) {
                BedtimeRoutineScreen(onBack = { navController.popBackStack() })
            }
            composable(Routes.CHORES) {
                ChoresScreen(onBack = { navController.popBackStack() })
            }
            composable(Routes.SAVED_ARTIFACTS) {
                SavedArtifactsScreen(onBack = { navController.popBackStack() },
                    onOpen = { id -> navController.navigate("${Routes.MEAL_PLANNER}?artifactId=$id") },
                    onCreateMealPlan = { navController.navigate(Routes.MEAL_PLANNER) },
                    onResumeShopping = { navController.navigate(Routes.GROCERY_CHECKLIST) })
            }
            composable(Routes.WEEKLY_REVIEW) {
                WeeklyReviewScreen(onBack = { navController.popBackStack() })
            }
            composable(Routes.HOUSEHOLD) { entry ->
                val profileEntry = remember(entry) { navController.getBackStackEntry(ZiaTab.Profile.route) }
                val viewModel: ProfileViewModel = hiltViewModel(profileEntry)
                val state by viewModel.uiState.collectAsState()
                HouseholdDetailsScreen(state, onBack = { navController.popBackStack() }, onRetry = viewModel::loadProfile)
            }
            composable(Routes.USAGE) { entry ->
                val profileEntry = remember(entry) { navController.getBackStackEntry(ZiaTab.Profile.route) }
                val viewModel: ProfileViewModel = hiltViewModel(profileEntry)
                val state by viewModel.uiState.collectAsState()
                UsageScreen(state, onBack = { navController.popBackStack() }, onRetry = viewModel::loadProfile)
            }
        }
    }
}
