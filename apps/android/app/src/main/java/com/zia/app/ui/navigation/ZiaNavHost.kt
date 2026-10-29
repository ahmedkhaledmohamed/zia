package com.zia.app.ui.navigation

import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.DateRange
import androidx.compose.material.icons.filled.ShoppingCart
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.outlined.DateRange
import androidx.compose.material.icons.outlined.ShoppingCart
import androidx.compose.material.icons.outlined.Home
import androidx.compose.material.icons.outlined.Person
import androidx.compose.material3.*
import androidx.compose.runtime.DisposableEffect
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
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
import com.zia.app.ui.meals.MealWeekScreen
import com.zia.app.ui.meals.MealWeekViewModel
import com.zia.app.ui.meals.WeekShopScreen
import com.zia.app.ui.meals.MealWeekDialogs
import com.zia.app.ui.profile.ProfileScreen
import com.zia.app.ui.profile.ProfileViewModel
import com.zia.app.ui.onboarding.HouseholdContextScreen
import com.zia.app.ui.onboarding.HouseholdContextGate
import com.zia.app.data.api.models.HouseholdContextTask
import com.zia.app.ui.profile.UsageScreen
import com.zia.app.ui.profile.SavedArtifactsScreen
import com.zia.app.ui.routines.BedtimeRoutineScreen

enum class ZiaTab(
    val route: String,
    val label: String,
    val selectedIcon: ImageVector,
    val unselectedIcon: ImageVector
) {
    Home("home", "Today", Icons.Filled.Home, Icons.Outlined.Home),
    Week("week", "Week", Icons.Filled.DateRange, Icons.Outlined.DateRange),
    Shop("shop", "Shop", Icons.Filled.ShoppingCart, Icons.Outlined.ShoppingCart),
    Profile("profile", "Household", Icons.Filled.Person, Icons.Outlined.Person)
}

object Routes {
    const val CHAT = "chat"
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
fun ZiaNavHost(initialMission: String? = null, onInitialMissionConsumed: () -> Unit = {}, accountId: Int? = null,
    openToday: Boolean = false, onTodayConsumed: () -> Unit = {}) {
    val navController = rememberNavController()
    val navBackStackEntry by navController.currentBackStackEntryAsState()
    val currentDestination = navBackStackEntry?.destination
    val weekViewModel: MealWeekViewModel = hiltViewModel(key = "meal-week-$accountId")
    val weekState by weekViewModel.state.collectAsState()
    val snackbarState = remember { SnackbarHostState() }
    LaunchedEffect(weekState.notice) {
        weekState.notice?.let {
            snackbarState.showSnackbar(it, actionLabel = "Dismiss", duration = SnackbarDuration.Long)
            weekViewModel.noticeShown()
        }
    }
    val lifecycleOwner = LocalLifecycleOwner.current
    DisposableEffect(lifecycleOwner, weekViewModel) {
        val observer = LifecycleEventObserver { _, event -> if (event == Lifecycle.Event.ON_RESUME) weekViewModel.refresh() }
        lifecycleOwner.lifecycle.addObserver(observer)
        onDispose { lifecycleOwner.lifecycle.removeObserver(observer) }
    }
    LaunchedEffect(currentDestination?.route) {
        if (ZiaTab.entries.any { it.route == currentDestination?.route }) weekViewModel.refresh()
    }
    fun openTab(tab: ZiaTab) {
        navController.navigate(tab.route) {
            popUpTo(navController.graph.findStartDestination().id) { saveState = true }
            launchSingleTop = true
            restoreState = true
        }
    }

    LaunchedEffect(initialMission, openToday) {
        val target = when (initialMission) {
            "meals" -> Routes.MEAL_PLANNER
            "routines" -> Routes.BEDTIME_ROUTINE
            "chores" -> Routes.CHORES
            else -> null
        }
        if (openToday) {
            // Keep the previous entry (including a draft or uncertain save) available with Back.
            navController.navigate(ZiaTab.Home.route) { launchSingleTop = true }
            onTodayConsumed()
        } else if (target != null) navController.navigate(target) { launchSingleTop = true }
        if (initialMission != null) onInitialMissionConsumed()
    }

    val showBottomBar = ZiaTab.entries.any { tab ->
        currentDestination?.hierarchy?.any { it.route == tab.route } == true
    }

    Scaffold(
        snackbarHost = { SnackbarHost(snackbarState) },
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
                HomeScreen(weekViewModel,
                    onWeek = { weekViewModel.showCurrent(); openTab(ZiaTab.Week) },
                    onShopping = { weekViewModel.showCurrent(); openTab(ZiaTab.Shop) },
                    onCreate = { navController.navigate(Routes.MEAL_PLANNER) })
            }
            composable(ZiaTab.Week.route) {
                MealWeekScreen(weekViewModel, onCreate = { navController.navigate(Routes.MEAL_PLANNER) }, onShop = { openTab(ZiaTab.Shop) })
            }
            composable(ZiaTab.Shop.route) {
                WeekShopScreen(weekViewModel,
                    onStart = { id, usePantry -> navController.navigate("${Routes.GROCERY_CHECKLIST}?artifactId=$id&usePantry=$usePantry") },
                    onResume = { navController.navigate(Routes.GROCERY_CHECKLIST) }, onWeek = { openTab(ZiaTab.Week) })
            }
            composable(Routes.CHAT) { ChatScreen() }
            composable(ZiaTab.Profile.route) {
                ProfileScreen(
                    onHousehold = { navController.navigate(Routes.HOUSEHOLD) },
                    onSavedPlans = { navController.navigate(Routes.SAVED_ARTIFACTS) },
                    onUsage = { navController.navigate(Routes.USAGE) },
                    onRoutines = { navController.navigate(Routes.BEDTIME_ROUTINE) },
                    onChores = { navController.navigate(Routes.CHORES) },
                    onChat = { navController.navigate(Routes.CHAT) },
                    onReview = { navController.navigate(Routes.WEEKLY_REVIEW) }
                )
            }

            // Feature screens
            composable("${Routes.MEAL_PLANNER}?artifactId={artifactId}",
                arguments = listOf(navArgument("artifactId") { type = NavType.IntType; defaultValue = -1 })) {
                HouseholdContextGate(HouseholdContextTask.meals, accountId, onBack = { navController.popBackStack() }) {
                MealPlannerScreen(onBack = { navController.popBackStack() },
                    onUseDates = { id -> weekViewModel.assignSaved(id); openTab(ZiaTab.Week) }, onShopping = { id, usePantry ->
                    navController.navigate("${Routes.GROCERY_CHECKLIST}?artifactId=$id&usePantry=$usePantry") { launchSingleTop = true }
                })
                }
            }
            composable("${Routes.GROCERY_CHECKLIST}?artifactId={artifactId}&usePantry={usePantry}",
                arguments = listOf(navArgument("artifactId") { type = NavType.IntType; defaultValue = -1 },
                    navArgument("usePantry") { type = NavType.BoolType; defaultValue = true })) {
                GroceryChecklistScreen(onBack = { navController.popBackStack() })
            }
            composable(Routes.BEDTIME_ROUTINE) {
                HouseholdContextGate(HouseholdContextTask.routines, accountId, onBack = { navController.popBackStack() }) {
                    BedtimeRoutineScreen(onBack = { navController.popBackStack() })
                }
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
            composable(Routes.HOUSEHOLD) {
                HouseholdContextScreen(HouseholdContextTask.all, accountId,
                    onBack = { navController.popBackStack() }, onSaved = { weekViewModel.refresh(); navController.popBackStack() })
            }
            composable(Routes.USAGE) { entry ->
                val profileEntry = remember(entry) { navController.getBackStackEntry(ZiaTab.Profile.route) }
                val viewModel: ProfileViewModel = hiltViewModel(profileEntry)
                val state by viewModel.uiState.collectAsState()
                UsageScreen(state, onBack = { navController.popBackStack() }, onRetry = viewModel::loadProfile)
            }
        }
    }
    if (weekState.needsFoodReview) androidx.compose.ui.window.Dialog(onDismissRequest = {}, properties = androidx.compose.ui.window.DialogProperties(
        dismissOnBackPress = false, dismissOnClickOutside = false, usePlatformDefaultWidth = false)) {
        Surface(Modifier.fillMaxSize()) {
            HouseholdContextScreen(HouseholdContextTask.meals, accountId, onBack = { weekViewModel.dismissFoodReview() },
                onSaved = { weekViewModel.dismissFoodReview(saved = true) })
        }
    }
    MealWeekDialogs(weekViewModel)
}
