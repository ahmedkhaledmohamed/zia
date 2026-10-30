package com.zia.app.ui.meals

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import com.zia.app.data.api.models.StructuredMealPlan
import com.zia.app.data.api.models.quantityLabel
import com.zia.app.ui.components.DSButton
import com.zia.app.ui.components.DSButtonStyle
import com.zia.app.ui.theme.DS

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun MealPlannerScreen(
    onBack: () -> Unit = {},
    onShopping: (Int, Boolean) -> Unit = { _, _ -> },
    onUseDates: (Int) -> Unit = {},
    viewModel: MealPlannerViewModel = hiltViewModel()
) {
    val state by viewModel.state.collectAsState()
    var usePantry by rememberSaveable { mutableStateOf(true) }
    var discardAction by remember { mutableStateOf<String?>(null) }
    val hasDraft = state.finalData != null && state.savedArtifactId == null
    val back = { if (hasDraft) discardAction = "back" else onBack() }
    BackHandler(enabled = hasDraft || state.isSaving) { if (!state.isSaving) back() }

    Column(Modifier.fillMaxSize()) {
        TopAppBar(
            title = { Text(if (state.isExisting && state.artifactType != "meal_plan") "Saved plan" else "Meal planner", style = DS.Typography.subtitle) },
            navigationIcon = { IconButton(onClick = back, enabled = !state.isSaving) { Icon(Icons.AutoMirrored.Filled.ArrowBack, "Back") } }
        )
        state.error?.let {
            Column(Modifier.fillMaxWidth().padding(horizontal = DS.Spacing.lg, vertical = DS.Spacing.sm)) {
                Text(it, color = DS.Colors.danger)
                if (state.isExisting && state.finalData == null) TextButton(onClick = viewModel::load) { Text("Retry") }
            }
        }
        if (state.isLoading) {
            Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
        } else Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(DS.Spacing.lg),
            verticalArrangement = Arrangement.spacedBy(DS.Spacing.lg)) {
            if (state.finalData == null && !state.isExisting && !state.isGenerating) {
                Text("Plan dinners that fit your week", style = DS.Typography.title)
                Text("Your household exclusions will be applied to the recipes.", style = DS.Typography.body, color = DS.Colors.textSecondary)
                Text("How many dinners?", style = DS.Typography.labelLarge)
                Row(horizontalArrangement = Arrangement.spacedBy(DS.Spacing.sm)) {
                    viewModel.daysOptions.forEach { (value, label) ->
                        FilterChip(selected = state.selectedDays == value, onClick = { viewModel.setDays(value) }, label = { Text(label) })
                    }
                }
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    Text("Servings per dinner: ${state.selectedServings}", Modifier.weight(1f), style = DS.Typography.labelLarge)
                    TextButton(onClick = { viewModel.setServings(state.selectedServings - 1) }, enabled = state.selectedServings > 1) { Text("−") }
                    TextButton(onClick = { viewModel.setServings(state.selectedServings + 1) }, enabled = state.selectedServings < 24) { Text("+") }
                }
                Text("Effort", style = DS.Typography.labelLarge)
                Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(DS.Spacing.sm)) {
                    viewModel.effortOptions.forEach { (value, label) ->
                        FilterChip(selected = state.selectedEffort == value, onClick = { viewModel.setEffort(value) }, label = { Text(label) })
                    }
                }
                Text("Cuisine", style = DS.Typography.labelLarge)
                Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(DS.Spacing.sm)) {
                    viewModel.cuisineOptions.forEach { (value, label) ->
                        FilterChip(selected = state.selectedCuisine == value, onClick = { viewModel.setCuisine(value) }, label = { Text(label) })
                    }
                }
                DSButton(text = "Plan dinners", onClick = viewModel::generate)
            }
            if (state.isGenerating) {
                Text("Finding recipes for your plan…", style = DS.Typography.subtitle)
                LinearProgressIndicator(Modifier.fillMaxWidth())
                DSButton(text = "Stop planning", onClick = viewModel::cancel, style = DSButtonStyle.Secondary)
            }
            state.mealPlan?.let { plan ->
                Text(state.artifactTitle ?: "${plan.meals.size} dinners planned", style = DS.Typography.title)
                Text(if (state.savedArtifactId != null) "Saved to your plans" else "Review your dinners, then save your plan.",
                    style = DS.Typography.body, color = DS.Colors.textSecondary)
                MealPlanContent(plan)
                HorizontalDivider()
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text("Use my pantry", style = DS.Typography.labelLarge)
                        Text("Available quantities will be checked when shopping starts.", style = DS.Typography.caption, color = DS.Colors.textSecondary)
                    }
                    Switch(checked = usePantry, onCheckedChange = { usePantry = it }, enabled = !state.isSaving)
                }

            }
            if (state.finalData != null && state.mealPlan == null) {
                Text(state.artifactTitle ?: "Saved plan", style = DS.Typography.title)
                Text(state.planText.ifBlank { "This saved plan doesn't contain readable text." }, style = DS.Typography.body)
                if (state.artifactType == "meal_plan") Text("This older plan doesn't include a usable shopping list. Create a new plan to shop from it.",
                    color = DS.Colors.textSecondary, style = DS.Typography.body)
            }
            if (state.finalData != null && !state.isGenerating) DSButton(text = "Create another meal plan", onClick = {
                if (hasDraft) discardAction = "new" else viewModel.newPlan()
            }, style = DSButtonStyle.Ghost, enabled = !state.isSaving)
        }
        if (state.mealPlan != null && !state.isLoading) Surface(shadowElevation = 4.dp) {
            Column(Modifier.padding(DS.Spacing.lg), verticalArrangement = Arrangement.spacedBy(DS.Spacing.sm)) {
                DSButton(text = if (state.savedArtifactId == null) "Save and choose dates" else "Choose dinner dates",
                    onClick = { viewModel.save { id -> onUseDates(id) } }, isLoading = state.isSaving)
                DSButton(text = if (state.savedArtifactId == null) "Save and shop" else "Start shopping",
                    onClick = { viewModel.save { id -> onShopping(id, usePantry) } }, isLoading = state.isSaving)
                if (state.savedArtifactId == null) DSButton(text = "Save plan", onClick = { viewModel.save() },
                    style = DSButtonStyle.Secondary, enabled = !state.isSaving)
            }
        }
    }
    if (discardAction != null) AlertDialog(onDismissRequest = { discardAction = null },
        title = { Text("Leave this draft?") }, text = { Text("This meal plan hasn't been saved. Leaving will discard the draft.") },
        confirmButton = { TextButton(onClick = {
            val action = discardAction; discardAction = null
            if (action == "new") viewModel.newPlan() else onBack()
        }) { Text("Discard draft") } },
        dismissButton = { TextButton(onClick = { discardAction = null }) { Text("Keep plan") } }
    )
}

@Composable
private fun MealPlanContent(plan: StructuredMealPlan) {
    plan.meals.forEach { meal ->
        var expanded by rememberSaveable(meal.day, meal.recipeId) { mutableStateOf(false) }
        OutlinedCard(Modifier.fillMaxWidth(), shape = RoundedCornerShape(DS.Radius.md)) {
            Column(Modifier.padding(DS.Spacing.lg), verticalArrangement = Arrangement.spacedBy(DS.Spacing.sm)) {
                Text("Day ${meal.day}", style = DS.Typography.caption, color = DS.Colors.textSecondary)
                Text(meal.title, style = DS.Typography.subtitle)
                Text("${meal.servings} servings", style = DS.Typography.body)
                TextButton(onClick = { expanded = !expanded }) { Text(if (expanded) "Hide recipe" else "View recipe") }
                if (expanded) {
                    Text("Ingredients", style = DS.Typography.labelLarge)
                    meal.ingredients.forEach { ingredient ->
                        Text("${ingredient.name} — ${quantityLabel(ingredient.quantity, ingredient.unit)}", style = DS.Typography.body)
                    }
                    HorizontalDivider()
                    Text("Steps", style = DS.Typography.labelLarge)
                    meal.instructions.forEachIndexed { index, step -> Text("${index + 1}. $step", style = DS.Typography.body) }
                }
            }
        }
    }
}
