package com.zia.app.ui.meals

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.MoreVert
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowLeft
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import com.zia.app.data.api.models.*
import com.zia.app.ui.theme.DS
import java.time.Instant
import java.time.LocalDate
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter

fun dinnerDateLabel(value: String): String = LocalDate.parse(value).format(DateTimeFormatter.ofPattern("EEE d MMM"))
fun periodLabel(value: String): String = "${dinnerDateLabel(value)} – ${dinnerDateLabel(LocalDate.parse(value).plusDays(6).toString())}"

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun MealWeekScreen(viewModel: MealWeekViewModel, onCreate: () -> Unit, onShop: () -> Unit) {
    val state by viewModel.state.collectAsState()
    var pickDate by remember { mutableStateOf(false) }
    Column(Modifier.fillMaxSize()) {
        TopAppBar(windowInsets = WindowInsets(0, 0, 0, 0), title = { Text("Week", style = DS.Typography.title) }, actions = {
            IconButton(onClick = viewModel::refresh, enabled = !state.loading && !state.working) { Icon(Icons.Default.Refresh, "Refresh week") }
        })
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(DS.Spacing.lg),
            verticalArrangement = Arrangement.spacedBy(DS.Spacing.md)) {
            WeekMessages(state, viewModel::refresh)
            if (state.conflict && state.source != null) TextButton(onClick = viewModel::resumeAssignment) { Text("Review selected dates again") }
            if (state.loading) LinearProgressIndicator(Modifier.fillMaxWidth())
            val start = state.week?.startsOn ?: state.selectedStart ?: state.today
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                IconButton(onClick = { viewModel.showPeriod(LocalDate.parse(start).minusDays(7).toString()) }, enabled = !state.loading && !state.working) { Icon(Icons.AutoMirrored.Filled.KeyboardArrowLeft, "Previous period") }
                TextButton(onClick = { pickDate = true }, modifier = Modifier.weight(1f), enabled = !state.loading && !state.working) { Text(periodLabel(start)) }
                IconButton(onClick = { viewModel.showPeriod(LocalDate.parse(start).plusDays(7).toString()) }, enabled = !state.loading && !state.working) { Icon(Icons.AutoMirrored.Filled.KeyboardArrowRight, "Next period") }
            }
            Text("Dates use ${state.week?.timezone ?: state.timezone}", style = DS.Typography.caption, color = DS.Colors.textSecondary)
            if (state.week?.startsOn != state.current?.startsOn || (state.week == null && state.selectedStart != null)) {
                TextButton(onClick = viewModel::showCurrent, enabled = !state.loading && !state.working) { Text("Show current period") }
            }
            val week = state.week
            if (!state.loading && state.error == null && week == null) {
                Text("No saved dinners for this period", style = DS.Typography.subtitle)
                Text("Choose dates for an existing plan or create a meal plan first.", style = DS.Typography.body)
            }
            if (week != null) {
                week.mealDates.forEach { date ->
                    week.mealOn(date.date)?.let { meal ->
                        var actions by remember(week.artifact.id, date.date) { mutableStateOf(false) }
                        OutlinedCard(onClick = { viewModel.showRecipe(meal) }, modifier = Modifier.fillMaxWidth()) {
                            Row(Modifier.padding(DS.Spacing.md), verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(DS.Spacing.md)) {
                                Column(Modifier.width(56.dp).clearAndSetSemantics { contentDescription = dinnerDateLabel(date.date) }, horizontalAlignment = Alignment.CenterHorizontally) {
                                    val parsed = LocalDate.parse(date.date)
                                    Text(parsed.format(DateTimeFormatter.ofPattern("EEE")), style = DS.Typography.caption)
                                    Text(parsed.dayOfMonth.toString(), style = DS.Typography.subtitle)
                                }
                                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(DS.Spacing.xs)) {
                                    Text(meal.title, style = DS.Typography.labelLarge)
                                    Text("${meal.servings} servings", style = DS.Typography.caption, color = DS.Colors.textSecondary)
                                }
                                Box {
                                    IconButton(onClick = { actions = true }, enabled = !state.loading && !state.working) { Icon(Icons.Default.MoreVert, "Dinner actions for ${dinnerDateLabel(date.date)}") }
                                    DropdownMenu(expanded = actions, onDismissRequest = { actions = false }) {
                                        DropdownMenuItem(text = { Text("View recipe") }, onClick = { actions = false; viewModel.showRecipe(meal) })
                                        DropdownMenuItem(text = { Text("Change dinner") }, onClick = { actions = false; viewModel.changeDinner(date.date) })
                                        DropdownMenuItem(text = { Text("Move dinner") }, onClick = { actions = false; viewModel.moveDinner(date.date) })
                                    }
                                }
                            }
                        }
                    }
                }
                Button(onClick = onShop, modifier = Modifier.fillMaxWidth()) { Text("Review shopping") }
                OutlinedButton(onClick = viewModel::repeatPeriod, modifier = Modifier.fillMaxWidth(), enabled = !state.loading && !state.working) { Text("Repeat for the next seven days") }
                if (week.previousArtifactId != null) TextButton(onClick = viewModel::undo, enabled = !state.loading && !state.working) { Text("Review undo of last change") }
            }
            OutlinedButton(onClick = viewModel::chooseSource, modifier = Modifier.fillMaxWidth(), enabled = !state.loading && !state.working) { Text("Use a saved meal plan") }
            TextButton(onClick = onCreate, modifier = Modifier.fillMaxWidth(), enabled = !state.loading && !state.working) { Text("Create a new meal plan") }
            DinnerReminderSettings(viewModel, state.timezone)
        }
    }
    if (pickDate) DateChoice(start = state.week?.startsOn ?: state.today, onDismiss = { pickDate = false }) {
        pickDate = false; viewModel.showPeriod(it)
    }
}

@Composable
fun WeekMessages(state: MealWeekState, onRetry: () -> Unit) {
    state.error?.let {
        Text(it, color = DS.Colors.danger, style = DS.Typography.body)
        if (state.pending == null && state.panel == null) TextButton(onClick = onRetry, enabled = !state.working) {
            Text(if (state.conflict) "Reload saved week" else "Retry refresh")
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun WeekShopScreen(viewModel: MealWeekViewModel, onStart: (Int, Boolean) -> Unit, onResume: () -> Unit, onWeek: () -> Unit) {
    val state by viewModel.state.collectAsState()
    var usePantry by rememberSaveable { mutableStateOf(false) }
    Column(Modifier.fillMaxSize()) {
        TopAppBar(windowInsets = WindowInsets(0, 0, 0, 0), title = { Text("Shop", style = DS.Typography.title) }, actions = {
            IconButton(onClick = viewModel::refresh, enabled = !state.loading) { Icon(Icons.Default.Refresh, "Refresh shopping") }
        })
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(DS.Spacing.lg), verticalArrangement = Arrangement.spacedBy(DS.Spacing.md)) {
            WeekMessages(state, viewModel::refresh)
            if (state.loading) LinearProgressIndicator(Modifier.fillMaxWidth())
            state.activeTrip?.let { trip ->
                OutlinedCard(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(DS.Spacing.lg), verticalArrangement = Arrangement.spacedBy(DS.Spacing.sm)) {
                        Text("Your shopping trip is open", style = DS.Typography.subtitle)
                        Text("${trip.items?.count { it.checked } ?: 0} items checked")
                        if (trip.artifactId != state.week?.artifact?.id) Text("This trip keeps its original list. Finish or end it before starting this week's updated list.")
                        Button(onClick = onResume, modifier = Modifier.fillMaxWidth(), enabled = !state.loading) { Text("Resume shopping") }
                    }
                }
            }
            val week = state.week
            val plan = week?.artifact?.payload?.structuredMealPlan()
            if (week != null && plan != null) {
                Text("For ${periodLabel(week.startsOn)}", style = DS.Typography.subtitle)
                Text("Recipe amounts", style = DS.Typography.labelLarge)
                plan.groceries.forEach { item ->
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(DS.Spacing.md)) {
                        Text(item.name, Modifier.weight(1f), style = DS.Typography.body)
                        Text(quantityLabel(item.quantity, item.unit), style = DS.Typography.body)
                    }
                }
                HorizontalDivider()
                Row(Modifier.fillMaxWidth().toggleable(value = usePantry, role = Role.Switch,
                    enabled = state.activeTrip == null, onValueChange = { usePantry = it }), verticalAlignment = Alignment.CenterVertically) {
                    Switch(checked = usePantry, onCheckedChange = null, enabled = state.activeTrip == null)
                    Text("Use pantry amounts when starting", Modifier.padding(start = DS.Spacing.sm))
                }
                Text("Check your kitchen first. Pantry amounts are checked when the trip starts; unknown amounts stay unknown.", style = DS.Typography.caption)
                if (state.activeTrip == null) Button(onClick = { onStart(week.artifact.id, usePantry) }, modifier = Modifier.fillMaxWidth(), enabled = !state.loading && state.error == null) { Text("Start shopping") }
            } else if (!state.loading && state.error == null) {
                Text("Choose a dated plan for your shopping", style = DS.Typography.subtitle)
                Text("Your shopping list will use the same recipes and amounts as that saved version.")
            }
            TextButton(onClick = onWeek, modifier = Modifier.fillMaxWidth()) { Text("Open week") }
        }
    }
}

@Composable
private fun WeekPanel(title: String, busy: Boolean, onDismiss: () -> Unit, blockDismiss: Boolean = false, content: @Composable ColumnScope.() -> Unit) {
    Dialog(onDismissRequest = { if (!busy && !blockDismiss) onDismiss() }, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        Surface(Modifier.fillMaxWidth().fillMaxHeight(.9f).padding(DS.Spacing.lg), shape = MaterialTheme.shapes.large) {
            Column(Modifier.padding(DS.Spacing.lg), verticalArrangement = Arrangement.spacedBy(DS.Spacing.md)) {
                Text(title, style = DS.Typography.subtitle)
                if (busy) LinearProgressIndicator(Modifier.fillMaxWidth())
                content()
            }
        }
    }
}

@Composable
fun MealWeekDialogs(viewModel: MealWeekViewModel) {
    val state by viewModel.state.collectAsState()
    val pending = state.pending
    if (pending != null) {
        WeekPanel("Review saved-week change", state.working, viewModel::dismissPanel, blockDismiss = pending.attempted) {
            Column(Modifier.weight(1f).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(DS.Spacing.md)) {
                Text(periodLabel(pending.preview.startsOn))
                Text("Dates use ${pending.preview.timezone}", style = DS.Typography.caption)
                state.error?.let { Text(it, color = DS.Colors.danger) }
                pending.overlappingWeek?.let {
                    Text("A different saved period covers this start date: ${periodLabel(it.startsOn)}. Starting this period will make it the current plan from ${dinnerDateLabel(pending.preview.startsOn)}. Dinners from the older period will not be carried over.")
                    Row(Modifier.fillMaxWidth().toggleable(value = state.overlapAcknowledged || pending.attempted,
                        enabled = !state.working && !pending.attempted, role = Role.Checkbox,
                        onValueChange = viewModel::acknowledgeOverlap), verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(state.overlapAcknowledged || pending.attempted, null, enabled = !state.working && !pending.attempted)
                        Text("Start the new period and keep the earlier plan in saved plans.")
                    }
                }
                val next = pending.preview.payload.structuredMealPlan()
                Text("Dinners after saving", style = DS.Typography.labelLarge)
                next?.meals?.forEach { meal ->
                    val date = LocalDate.parse(pending.preview.startsOn).plusDays((meal.day - 1).toLong()).toString()
                    Text("${dinnerDateLabel(date)}: ${meal.title} (${meal.servings} servings)")
                }
                val nextDates = next?.meals?.map { it.day }?.toSet().orEmpty()
                pending.previousWeek?.let { previous ->
                    previous.mealDates.filter { it.day !in nextDates }.forEach { date ->
                        Text("Removed from ${dinnerDateLabel(date.date)}: ${previous.mealOn(date.date)?.title.orEmpty()}")
                    }
                }
                Text("Shopping changes", style = DS.Typography.labelLarge)
                if (pending.preview.shoppingChanges.isEmpty()) Text("Recipe amounts are unchanged.")
                pending.preview.shoppingChanges.forEach { change ->
                    val before = if (change.wasPresent) quantityLabel(change.before, change.unit) else "Not on list"
                    val after = if (change.isPresent) quantityLabel(change.after, change.unit) else "Not on list"
                    Text("${change.name}: $before → $after")
                }
                Text("Existing shopping trips keep their original items and checks. These amounts apply when starting a new trip.")
                if (pending.request.get("operation")?.asString == "replace") {
                    Text("Replacement recipe", style = DS.Typography.labelLarge)
                    val day = java.time.temporal.ChronoUnit.DAYS.between(LocalDate.parse(pending.preview.startsOn), LocalDate.parse(pending.request.get("date").asString)).toInt() + 1
                    next?.meals?.firstOrNull { it.day == day }?.let { RecipeBody(it) }
                }
            }
            Button(onClick = viewModel::savePreview, modifier = Modifier.fillMaxWidth(), enabled = !state.working && (pending.overlappingWeek == null || state.overlapAcknowledged || pending.attempted)) { Text(if (pending.attempted) "Retry same save" else "Save week change") }
            if (!pending.attempted) TextButton(onClick = viewModel::dismissPanel, enabled = !state.working, modifier = Modifier.fillMaxWidth()) { Text("Cancel") }
        }
        return
    }
    when (state.panel) {
        "recipe" -> WeekPanel("Recipe", false, viewModel::dismissPanel) {
            Column(Modifier.weight(1f).verticalScroll(rememberScrollState())) { state.recipeDetail?.let { RecipeBody(it) } }
            TextButton(onClick = viewModel::dismissPanel, modifier = Modifier.fillMaxWidth()) { Text("Close recipe") }
        }
        "sources" -> WeekPanel("Recent saved meal plans", state.working, viewModel::dismissPanel) {
            Column(Modifier.weight(1f).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(DS.Spacing.sm)) {
                state.error?.let { Text(it, color = DS.Colors.danger); TextButton(onClick = viewModel::chooseSource) { Text("Retry saved plans") } }
                if (!state.working && state.sources.isEmpty() && state.error == null) Text("No complete saved meal plans yet. Create and save a meal plan first.")
                state.sources.forEach { source -> OutlinedButton(onClick = { viewModel.assignSource(source) }, modifier = Modifier.fillMaxWidth(), enabled = !state.working) { Text(source.title) } }
            }
            TextButton(onClick = viewModel::dismissPanel, enabled = !state.working, modifier = Modifier.fillMaxWidth()) { Text("Cancel") }
        }
        "assign" -> AssignmentPanel(state, viewModel)
        "replace" -> WeekPanel("Change ${state.editDate?.let(::dinnerDateLabel)} dinner", state.working, viewModel::dismissPanel) {
            Column(Modifier.weight(1f).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(DS.Spacing.sm)) {
                state.error?.let { Text(it, color = DS.Colors.danger) }
                Text("Other dinners stay in place. Review ingredients and shopping changes before saving.")
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("${state.editServings} servings", Modifier.weight(1f))
                    TextButton(onClick = { viewModel.editServings(state.editServings - 1) }, enabled = !state.working && state.editServings > 1) { Text("−") }
                    TextButton(onClick = { viewModel.editServings(state.editServings + 1) }, enabled = !state.working && state.editServings < 24) { Text("+") }
                }
                OutlinedTextField(state.recipeQuery, viewModel::recipeQuery, label = { Text("Search recipe titles") }, enabled = !state.working, modifier = Modifier.fillMaxWidth())
                TextButton(onClick = viewModel::searchRecipes, enabled = !state.working) { Text("Search recipes") }
                Text("Source and kitchen review status are unavailable. Check ingredients and product labels.", style = DS.Typography.caption)
                if (!state.working && state.recipes.isEmpty()) Text("No alternatives loaded. Search again or try another title.")
                state.recipes.forEach { recipe -> OutlinedButton(onClick = { viewModel.replace(recipe) }, enabled = !state.working, modifier = Modifier.fillMaxWidth()) { Text(recipe.title) } }
            }
            TextButton(onClick = viewModel::dismissPanel, enabled = !state.working, modifier = Modifier.fillMaxWidth()) { Text("Cancel") }
        }
        "move" -> WeekPanel("Move dinner", state.working, viewModel::dismissPanel) {
            Column(Modifier.weight(1f).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(DS.Spacing.sm)) {
                state.error?.let { Text(it, color = DS.Colors.danger) }
                Text("Choose a date. An existing dinner on that date will swap places.")
                val week = state.editingWeek
                if (week != null) repeat(7) { index ->
                    val date = LocalDate.parse(week.startsOn).plusDays(index.toLong()).toString()
                    val meal = week.mealOn(date)
                    if (date != state.editDate) OutlinedButton(onClick = { viewModel.moveTo(date) }, enabled = !state.working, modifier = Modifier.fillMaxWidth()) {
                        Text("${dinnerDateLabel(date)}: ${meal?.title ?: "No dinner"}")
                    }
                }
            }
            TextButton(onClick = viewModel::dismissPanel, enabled = !state.working, modifier = Modifier.fillMaxWidth()) { Text("Cancel") }
        }
    }
}

@Composable
private fun AssignmentPanel(state: MealWeekState, viewModel: MealWeekViewModel) {
    var pickDate by remember { mutableStateOf(false) }
    WeekPanel("Choose dinner dates", state.working, viewModel::dismissPanel) {
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(DS.Spacing.md)) {
            state.error?.let { Text(it, color = DS.Colors.danger) }
            Text("Select up to seven dinners and their dates. Only selected dinners will be in this saved period.")
            OutlinedButton(onClick = { pickDate = true }, enabled = !state.working, modifier = Modifier.fillMaxWidth()) { Text("Period starts ${dinnerDateLabel(state.assignmentStart)}") }
            OutlinedTextField(state.assignmentTimezone, viewModel::assignmentTimezone, label = { Text("Time zone") }, modifier = Modifier.fillMaxWidth(), enabled = !state.working, singleLine = true)
            Text(periodLabel(state.assignmentStart), style = DS.Typography.labelLarge)
            state.source?.payload?.structuredMealPlan()?.meals?.forEach { meal ->
                var open by remember(meal.day) { mutableStateOf(false) }
                Column {
                    Text(meal.title, style = DS.Typography.labelLarge)
                    Box {
                        TextButton(onClick = { open = true }, enabled = !state.working) { Text(state.assignments[meal.day]?.let(::dinnerDateLabel) ?: "Not selected") }
                        DropdownMenu(expanded = open, onDismissRequest = { open = false }) {
                            DropdownMenuItem(text = { Text("Not selected") }, onClick = { viewModel.assignDate(meal.day, null); open = false })
                            repeat(7) { index ->
                                val date = LocalDate.parse(state.assignmentStart).plusDays(index.toLong()).toString()
                                DropdownMenuItem(text = { Text(dinnerDateLabel(date)) }, enabled = state.assignments.none { it.key != meal.day && it.value == date }, onClick = { viewModel.assignDate(meal.day, date); open = false })
                            }
                        }
                    }
                }
            }
            Text("${state.assignments.size} dinners selected")
        }
        Button(onClick = viewModel::previewAssignment, modifier = Modifier.fillMaxWidth(), enabled = !state.working && state.assignments.size in 1..7) { Text("Review dates and shopping") }
        TextButton(onClick = viewModel::dismissPanel, enabled = !state.working, modifier = Modifier.fillMaxWidth()) { Text("Cancel") }
    }
    if (pickDate) DateChoice(state.assignmentStart, { pickDate = false }) { pickDate = false; viewModel.assignmentStart(it) }
}

@Composable
fun RecipeBody(meal: PlannedMeal) {
    Column(verticalArrangement = Arrangement.spacedBy(DS.Spacing.sm)) {
        Text(meal.title, style = DS.Typography.subtitle)
        Text("${meal.servings} servings")
        Text("Ingredients", style = DS.Typography.labelLarge)
        meal.ingredients.forEach { Text("${it.name}: ${quantityLabel(it.quantity, it.unit)}") }
        Text("Method", style = DS.Typography.labelLarge)
        meal.instructions.forEachIndexed { index, step -> Text("${index + 1}. $step") }
        Text("Recipe reference: ${meal.recipeId}. Source and kitchen review status are unavailable. Check household ingredients and product labels.", style = DS.Typography.caption)
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun DateChoice(start: String, onDismiss: () -> Unit, onSelected: (String) -> Unit) {
    val date = rememberDatePickerState(initialSelectedDateMillis = LocalDate.parse(start).atStartOfDay(ZoneOffset.UTC).toInstant().toEpochMilli())
    DatePickerDialog(onDismissRequest = onDismiss, confirmButton = {
        TextButton(onClick = { date.selectedDateMillis?.let { onSelected(Instant.ofEpochMilli(it).atZone(ZoneOffset.UTC).toLocalDate().toString()) } }, enabled = date.selectedDateMillis != null) { Text("Choose date") }
    }, dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } }) { DatePicker(state = date) }
}
