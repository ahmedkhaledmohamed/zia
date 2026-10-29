package com.zia.app.ui.home

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import com.zia.app.data.api.models.mealOn
import com.zia.app.ui.meals.*
import com.zia.app.ui.theme.DS

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun HomeScreen(viewModel: MealWeekViewModel, onWeek: () -> Unit, onShopping: () -> Unit, onCreate: () -> Unit) {
    val state by viewModel.state.collectAsState()
    Column(Modifier.fillMaxSize()) {
        TopAppBar(windowInsets = WindowInsets(0, 0, 0, 0), title = { Text("Today", style = DS.Typography.title) }, actions = {
            IconButton(onClick = viewModel::refresh, enabled = !state.loading && !state.working) { Icon(Icons.Default.Refresh, "Refresh today") }
        })
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(DS.Spacing.lg), verticalArrangement = Arrangement.spacedBy(DS.Spacing.lg)) {
            WeekMessages(state, viewModel::refresh)
            if (state.loading) LinearProgressIndicator(Modifier.fillMaxWidth())
            Text(dinnerDateLabel(state.today), style = DS.Typography.labelLarge)
            val meal = state.current?.mealOn(state.today)
            if (meal != null) {
                Text(if (state.error == null) "Tonight’s dinner" else "Last loaded dinner", style = DS.Typography.body, color = DS.Colors.textSecondary)
                Text(meal.title, style = DS.Typography.title)
                Text("${meal.servings} servings", style = DS.Typography.body)
                Button(onClick = { viewModel.showRecipe(meal) }, modifier = Modifier.fillMaxWidth()) { Text("View recipe") }
                OutlinedButton(onClick = { viewModel.changeDinner(state.today, useCurrent = true) }, enabled = !state.loading && !state.working, modifier = Modifier.fillMaxWidth()) { Text("Change dinner") }
            } else if (!state.loading && state.error == null) {
                Text("No dinner planned for today", style = DS.Typography.title)
                Text("Open your saved week or choose dates for a saved meal plan.", style = DS.Typography.body)
            }
            Button(onClick = onWeek, modifier = Modifier.fillMaxWidth(), enabled = !state.loading && !state.working) { Text("Open week") }
            state.activeTrip?.let { trip ->
                OutlinedCard(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(DS.Spacing.lg), verticalArrangement = Arrangement.spacedBy(DS.Spacing.sm)) {
                        Text("Your shopping trip is open", style = DS.Typography.subtitle)
                        Text("${trip.items?.count { it.checked } ?: 0} items checked")
                        OutlinedButton(onClick = onShopping, modifier = Modifier.fillMaxWidth()) { Text("Open shopping") }
                    }
                }
            } ?: OutlinedButton(onClick = onShopping, modifier = Modifier.fillMaxWidth()) { Text("Review shopping") }
            TextButton(onClick = onCreate, modifier = Modifier.fillMaxWidth(), enabled = !state.loading && !state.working) { Text("Create a meal plan") }
            Text("Dates use ${state.timezone}", style = DS.Typography.caption, color = DS.Colors.textSecondary)
        }
    }
}
