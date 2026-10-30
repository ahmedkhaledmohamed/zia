package com.zia.app.ui.onboarding

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import com.zia.app.data.api.models.*

@Composable
fun OnboardingScreen(onComplete: (String?) -> Unit, accountId: Int?,
    viewModel: OnboardingViewModel = hiltViewModel(key = "onboarding-$accountId")) {
    HouseholdContextContent(null, true, viewModel, onSaved = onComplete)
}

@Composable
fun HouseholdContextScreen(task: HouseholdContextTask, accountId: Int?, onBack: () -> Unit, onSaved: () -> Unit,
    viewModel: OnboardingViewModel = hiltViewModel(key = "household-context-$accountId-${task.name}")) {
    HouseholdContextContent(task, false, viewModel, onBack, onSaved = { onSaved() })
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun HouseholdContextContent(task: HouseholdContextTask?, onboarding: Boolean, viewModel: OnboardingViewModel,
    onBack: (() -> Unit)? = null, onSaved: (String?) -> Unit) {
    val state by viewModel.state.collectAsState()
    val focus = LocalFocusManager.current
    var showPrevious by rememberSaveable { mutableStateOf(false) }
    LaunchedEffect(Unit) { viewModel.configure(task, onboarding) }
    LaunchedEffect(state.saved, state.alreadyCompleted) {
        if (state.saved || state.alreadyCompleted) {
            val choice = if (state.alreadyCompleted) null else state.task?.name
            viewModel.consumeSaved(); onSaved(choice)
        }
    }
    BackHandler(enabled = state.isSaving || state.pending != null) { }
    Scaffold(
        topBar = { TopAppBar(title = { Text(state.task?.title ?: "Set up your household") },
            navigationIcon = { if (onBack != null) TextButton(onClick = onBack,
                enabled = !state.isSaving && state.pending == null) { Text("Back") } },
            actions = { TextButton(onClick = { focus.clearFocus() }) { Text("Done") } }) },
        bottomBar = {
            if (state.task != null) Column(Modifier.fillMaxWidth().imePadding().padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                state.error?.let { Text(it, color = MaterialTheme.colorScheme.error) }
                when {
                    state.conflict -> Button(onClick = { focus.clearFocus(); viewModel.load(preserveDraft = true) },
                        enabled = !state.isLoading && !state.isSaving) { Text("Reload latest details") }
                    state.draft == null || state.recoveryFailed || state.loadFailed -> Button(
                        onClick = { viewModel.load(discardRecovery = state.recoveryFailed) }, enabled = !state.isLoading && !state.isSaving) {
                        Text(if (state.recoveryFailed) "Reload saved details and discard local retry" else "Retry loading details")
                    }
                    else -> Button(onClick = { focus.clearFocus(); viewModel.save() },
                        enabled = !state.isLoading && !state.isSaving && (state.pending != null ||
                            state.task?.needsFood != true || state.draft?.exclusionsConfirmed == true)) {
                        Text(if (state.isSaving) "Saving…" else if (state.pending != null) "Retry same save" else "Save and continue")
                    }
                }
            }
        }
    ) { padding ->
        Column(Modifier.fillMaxSize().padding(padding).padding(horizontal = 16.dp)
            .verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            if (state.isLoading) CircularProgressIndicator()
            state.notice?.let { Text(it) }
            if (state.pending != null) Text("These are the details in your pending save. Recover its result before editing.")
            state.retainedDraft?.let { previous ->
                TextButton(onClick = { showPrevious = !showPrevious }) { Text("Your previous unsaved entries") }
                if (showPrevious) {
                    Text("Adults: ${previous.adultCount}")
                    previous.children.forEach { Text("${it.name.ifBlank { "Child" }}: ${it.age} years") }
                    if (previous.task.needsFood) {
                        Text("Allergies: ${previous.allergies.joinToString().ifBlank { "None listed" }}")
                        Text("Other exclusions: ${previous.avoidIngredients.joinToString().ifBlank { "None listed" }}")
                    }
                    if (previous.task.needsBedtime || previous.reviewBedtime) Text("Weekday: ${previous.weekdayBedtime}; weekend: ${previous.weekendBedtime}")
                    if (previous.notes.isNotEmpty()) Text(previous.notes)
                }
            }
            val draft = state.draft
            if (state.task == null && !state.isLoading) {
                Text("Start with one task", style = MaterialTheme.typography.headlineSmall)
                Text("Add the details this task needs. You can use the other tools later.")
                state.error?.let { Text(it, color = MaterialTheme.colorScheme.error) }
                if (state.loadFailed) Button(onClick = { viewModel.load() }) { Text("Retry loading details") }
                for ((choice, label) in listOf(HouseholdContextTask.meals to "Plan dinners", HouseholdContextTask.routines to "Create a bedtime routine",
                    HouseholdContextTask.chores to "Plan chores")) {
                    Button(onClick = { viewModel.selectTask(choice) }, enabled = state.canEdit) { Text(label) }
                }
            } else if (draft != null) ContextFields(draft, state.canEdit, viewModel::edit)
            Spacer(Modifier.height(16.dp))
        }
    }
}

@Composable
private fun ContextFields(draft: HouseholdContextDraft, enabled: Boolean,
    edit: ((HouseholdContextDraft) -> HouseholdContextDraft) -> Unit) {
    var allergy by rememberSaveable { mutableStateOf("") }
    var ingredient by rememberSaveable { mutableStateOf("") }
    val focus = LocalFocusManager.current
    Text("Household members", style = MaterialTheme.typography.titleLarge)
    Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("Adults: ${draft.adultCount}")
        TextButton(onClick = { edit { it.copy(adultCount = it.adultCount - 1) } }, enabled = enabled && draft.adultCount > 0) { Text("Remove adult") }
        TextButton(onClick = { edit { it.copy(adultCount = it.adultCount + 1) } }, enabled = enabled && draft.adultCount < 24) { Text("Add adult") }
    }
    if (draft.keptAdultNames.isNotEmpty()) Text("Adults kept: ${draft.keptAdultNames.joinToString()}")
    if (draft.removedAdultNames.isNotEmpty()) Text("Adults removed on save: ${draft.removedAdultNames.joinToString()}")
    Text("Children and names are optional. Ages are in years; use a decimal for an infant.")
    draft.children.forEachIndexed { index, child ->
        OutlinedTextField(child.name, { value -> edit { it.copy(children = it.children.mapIndexed { i, c -> if (i == index) c.copy(name = value) else c }) } },
            label = { Text("Child name (optional)") }, enabled = enabled, modifier = Modifier.fillMaxWidth())
        OutlinedTextField(child.age, { value -> edit { it.copy(children = it.children.mapIndexed { i, c -> if (i == index) c.copy(age = value) else c }) } },
            label = { Text("Age in years") }, enabled = enabled, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal), modifier = Modifier.fillMaxWidth())
        TextButton(onClick = { edit { it.copy(children = it.children.filterIndexed { i, _ -> i != index }) } }, enabled = enabled) { Text("Remove child") }
    }
    TextButton(onClick = { edit { it.copy(children = it.children + ContextChild()) } }, enabled = enabled) { Text("Add child") }
    OutlinedTextField(draft.notes, { value -> edit { it.copy(notes = value) } }, label = { Text("Household notes") }, enabled = enabled, modifier = Modifier.fillMaxWidth())
    if (draft.task.needsFood) {
        Text("Food allergies", style = MaterialTheme.typography.titleLarge)
        Text("Review all saved allergies, including any added on another device.")
        draft.allergies.forEach { name ->
            Row { Text(name, Modifier.weight(1f)); TextButton(onClick = { edit { it.copy(allergies = it.allergies - name, exclusionsConfirmed = false) } }, enabled = enabled) { Text("Remove allergy") } }
        }
        OutlinedTextField(allergy, { allergy = it; edit { d -> d.copy(exclusionsConfirmed = false) } }, label = { Text("Add a food allergy") }, enabled = enabled, modifier = Modifier.fillMaxWidth())
        TextButton(onClick = { val value = allergy.trim(); edit { it.copy(allergies = (it.allergies + value).distinctBy(String::lowercase), exclusionsConfirmed = false) }; allergy = ""; focus.clearFocus() },
            enabled = enabled && allergy.isNotBlank()) { Text("Add allergy") }
        Text("Other ingredients to avoid", style = MaterialTheme.typography.titleLarge)
        draft.avoidIngredients.forEach { name ->
            Row { Text(name, Modifier.weight(1f)); TextButton(onClick = { edit { it.copy(avoidIngredients = it.avoidIngredients - name, exclusionsConfirmed = false) } }, enabled = enabled) { Text("Remove ingredient") } }
        }
        OutlinedTextField(ingredient, { ingredient = it; edit { d -> d.copy(exclusionsConfirmed = false) } }, label = { Text("Add an ingredient to avoid") }, enabled = enabled, modifier = Modifier.fillMaxWidth())
        TextButton(onClick = { val value = ingredient.trim(); edit { it.copy(avoidIngredients = (it.avoidIngredients + value).distinctBy(String::lowercase), exclusionsConfirmed = false) }; ingredient = ""; focus.clearFocus() },
            enabled = enabled && ingredient.isNotBlank()) { Text("Add ingredient") }
        if (allergy.isNotEmpty() || ingredient.isNotEmpty()) Text("Add or clear the new entries before confirming.")
        Row {
            Checkbox(draft.exclusionsConfirmed, { value -> edit { it.copy(exclusionsConfirmed = value) } }, enabled = enabled && allergy.isEmpty() && ingredient.isEmpty())
            Text("I reviewed all allergies and ingredients to avoid, including if there are none")
        }
        Text("Check recipe ingredients and product labels before preparing food.")
    }
    if (draft.task == HouseholdContextTask.all) Row {
        Switch(draft.reviewBedtime, { value -> edit { it.copy(reviewBedtime = value) } }, enabled = enabled)
        Text("Review bedtime preferences. Leave off to keep bedtime details unchanged.")
    }
    if (draft.task.needsBedtime || (draft.task == HouseholdContextTask.all && draft.reviewBedtime)) {
        Text("Bedtime", style = MaterialTheme.typography.titleLarge)
        OutlinedTextField(draft.weekdayBedtime, { value -> edit { it.copy(weekdayBedtime = value) } }, label = { Text("Weekday bedtime (20:00)") }, enabled = enabled, modifier = Modifier.fillMaxWidth())
        OutlinedTextField(draft.weekendBedtime, { value -> edit { it.copy(weekendBedtime = value) } }, label = { Text("Weekend bedtime (20:30)") }, enabled = enabled, modifier = Modifier.fillMaxWidth())
        Text("Use 24-hour times, such as 20:00. Other schedule details are kept.")
    }
}
