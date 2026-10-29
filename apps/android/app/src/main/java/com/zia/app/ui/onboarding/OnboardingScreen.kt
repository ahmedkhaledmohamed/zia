package com.zia.app.ui.onboarding

import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Remove
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import com.zia.app.data.api.models.SetupStage
import com.zia.app.ui.components.DSButton
import com.zia.app.ui.components.DSButtonStyle
import com.zia.app.ui.theme.DS

@OptIn(ExperimentalFoundationApi::class, ExperimentalLayoutApi::class)
@Composable
fun OnboardingScreen(
    onComplete: (firstPlanChoice: String?) -> Unit,
    accountId: Int?,
    viewModel: OnboardingViewModel = hiltViewModel(key = "onboarding-$accountId")
) {
    val state by viewModel.state.collectAsState()
    val pagerState = rememberPagerState(pageCount = { state.stages.size })

    LaunchedEffect(state.alreadyCompleted) {
        if (state.alreadyCompleted) onComplete(null)
    }
    LaunchedEffect(state.currentStep) {
        pagerState.animateScrollToPage(state.currentStep)
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(DS.Spacing.xl)
    ) {
        if (state.isLoading) {
            CircularProgressIndicator()
            return@Column
        }
        state.error?.let {
            Text(it, color = DS.Colors.danger)
            if (state.currentStep == 0) TextButton(onClick = viewModel::load) { Text("Retry") }
        }
        // Progress indicator
        LinearProgressIndicator(
            progress = { (state.currentStep + 1).toFloat() / state.stages.size },
            modifier = Modifier.fillMaxWidth().padding(bottom = DS.Spacing.xl),
            trackColor = DS.Colors.primarySoft
        )

        HorizontalPager(
            state = pagerState,
            modifier = Modifier.weight(1f),
            userScrollEnabled = false
        ) { page ->
            when (state.stages[page]) {
                SetupStage.Choice -> FirstPlanStep(state, viewModel)
                SetupStage.Household -> KidsStep(state, viewModel)
                SetupStage.Exclusions -> AllergiesStep(state, viewModel)
                SetupStage.Bedtime -> BedtimeStep(state, viewModel)
            }
        }

        // Navigation buttons
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(DS.Spacing.md)
        ) {
            if (state.currentStep > 0) {
                DSButton(
                    text = "Back",
                    onClick = { viewModel.previousStep() },
                    style = DSButtonStyle.Secondary,
                    modifier = Modifier.weight(1f),
                    enabled = !state.isSaving
                )
            }
            DSButton(
                text = if (state.isLastStep) "Save and continue" else "Next",
                onClick = {
                    if (state.isLastStep) {
                        viewModel.completeOnboarding { onComplete(state.firstPlanChoice) }
                    } else {
                        viewModel.nextStep()
                    }
                },
                isLoading = state.isSaving,
                enabled = !(state.currentStep == 0 && state.error != null) &&
                    state.firstPlanChoice != null &&
                    (state.stage != SetupStage.Exclusions || state.exclusionsConfirmed),
                modifier = Modifier.weight(1f)
            )
        }
    }
}

@Composable
private fun KidsStep(state: OnboardingState, viewModel: OnboardingViewModel) {
    Column(
        modifier = Modifier.fillMaxSize().verticalScroll(rememberScrollState()),
        verticalArrangement = Arrangement.spacedBy(DS.Spacing.lg)
    ) {
        Text("Who is in your household?", style = DS.Typography.title)
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("Adults: ${state.adultCount}", modifier = Modifier.weight(1f))
            IconButton(onClick = { viewModel.setAdultCount(state.adultCount - 1) }, enabled = !state.isSaving && state.adultCount > 0) {
                Icon(Icons.Default.Remove, contentDescription = "Remove adult")
            }
            IconButton(onClick = { viewModel.setAdultCount(state.adultCount + 1) }, enabled = !state.isSaving && state.adultCount < 24) {
                Icon(Icons.Default.Add, contentDescription = "Add adult")
            }
        }
        Text("Children are optional. Names are optional.", style = DS.Typography.caption)
        Text("I'll personalize plans based on their ages.", style = DS.Typography.body, color = DS.Colors.textSecondary)

        state.kids.forEachIndexed { index, kid ->
            Card(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(DS.Radius.md)
            ) {
                Row(
                    modifier = Modifier.padding(DS.Spacing.lg),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(DS.Spacing.md)
                ) {
                    OutlinedTextField(
                        value = kid.name,
                        onValueChange = { viewModel.updateKidName(index, it) },
                        label = { Text("Name") }, enabled = !state.isSaving,
                        modifier = Modifier.weight(1f),
                        singleLine = true
                    )
                    OutlinedTextField(
                        value = kid.age?.toString().orEmpty(),
                        onValueChange = { viewModel.updateKidAge(index, it) },
                        label = { Text("Age") }, enabled = !state.isSaving,
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                        modifier = Modifier.width(72.dp),
                        singleLine = true
                    )
                    if (!state.isSaving) {
                        IconButton(onClick = { viewModel.removeKid(index) }) {
                            Icon(Icons.Default.Close, contentDescription = "Remove", tint = DS.Colors.danger)
                        }
                    }
                }
            }
        }

        TextButton(onClick = { viewModel.addKid() }, enabled = !state.isSaving) {
            Icon(Icons.Default.Add, contentDescription = null)
            Spacer(modifier = Modifier.width(DS.Spacing.xs))
            Text("Add child")
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun AllergiesStep(state: OnboardingState, viewModel: OnboardingViewModel) {
    var otherIngredient by rememberSaveable { mutableStateOf("") }
    val commonAllergies = (listOf("Peanuts", "Tree nuts", "Milk", "Eggs", "Wheat", "Soy", "Fish", "Shellfish", "Sesame", "Gluten") + state.allergies).distinctBy { it.lowercase() }

    Column(
        modifier = Modifier.fillMaxSize().verticalScroll(rememberScrollState()),
        verticalArrangement = Arrangement.spacedBy(DS.Spacing.lg)
    ) {
        Text("Ingredients to avoid", style = DS.Typography.title)
        Text("These exclusions will be used when planning. Check recipe ingredients and product labels.", style = DS.Typography.body, color = DS.Colors.textSecondary)

        FlowRow(
            horizontalArrangement = Arrangement.spacedBy(DS.Spacing.sm),
            verticalArrangement = Arrangement.spacedBy(DS.Spacing.sm)
        ) {
            commonAllergies.forEach { allergy ->
                val selected = state.allergies.any { it.equals(allergy, ignoreCase = true) }
                FilterChip(
                    selected = selected, enabled = !state.isSaving,
                    onClick = { viewModel.toggleAllergy(allergy) },
                    label = { Text(allergy) },
                    shape = RoundedCornerShape(DS.Radius.pill)
                )
            }
        }
        if (state.avoidIngredients.isNotEmpty()) {
            Text("Other excluded ingredients", style = DS.Typography.labelLarge)
            FlowRow(horizontalArrangement = Arrangement.spacedBy(DS.Spacing.sm)) {
                state.avoidIngredients.forEach { ingredient ->
                    FilterChip(selected = true, enabled = !state.isSaving,
                        onClick = { viewModel.removeAvoidIngredient(ingredient) }, label = { Text(ingredient) })
                }
            }
        }
        OutlinedTextField(
            value = otherIngredient,
            onValueChange = { otherIngredient = it; viewModel.confirmExclusions(false) },
            label = { Text("Other ingredient to avoid") }, enabled = !state.isSaving,
            modifier = Modifier.fillMaxWidth(), singleLine = true
        )
        TextButton(onClick = { viewModel.addExclusion(otherIngredient); otherIngredient = "" },
            enabled = !state.isSaving && otherIngredient.isNotBlank()) { Text("Add ingredient") }
        if (otherIngredient.isNotBlank()) Text("Add or clear the ingredient before confirming.", style = DS.Typography.caption)
        Row(modifier = Modifier.fillMaxWidth().toggleable(
            value = state.exclusionsConfirmed, enabled = !state.isSaving && otherIngredient.isBlank(), role = Role.Checkbox,
            onValueChange = viewModel::confirmExclusions), verticalAlignment = Alignment.CenterVertically) {
            Checkbox(checked = state.exclusionsConfirmed, onCheckedChange = null, enabled = !state.isSaving && otherIngredient.isBlank())
            Text("I’ve reviewed ingredients to avoid, including if there are none.", style = DS.Typography.body)
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun BedtimeStep(state: OnboardingState, viewModel: OnboardingViewModel) {
    Column(
        modifier = Modifier.fillMaxSize().verticalScroll(rememberScrollState()),
        verticalArrangement = Arrangement.spacedBy(DS.Spacing.lg)
    ) {
        Text("Bedtime preferences", style = DS.Typography.title)
        Text("I'll schedule routines around these times.", style = DS.Typography.body, color = DS.Colors.textSecondary)

        Card(modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape(DS.Radius.md)) {
            Column(modifier = Modifier.padding(DS.Spacing.lg)) {
                Text("Weekday bedtime", style = DS.Typography.labelLarge)
                Spacer(modifier = Modifier.height(DS.Spacing.sm))
                FlowRow(horizontalArrangement = Arrangement.spacedBy(DS.Spacing.sm)) {
                    listOf("7:00 PM", "7:30 PM", "8:00 PM", "8:30 PM", "9:00 PM").forEach { time ->
                        FilterChip(
                            selected = state.weekdayBedtime == time, enabled = !state.isSaving,
                            onClick = { viewModel.setBedtime(weekday = time) },
                            label = { Text(time, style = DS.Typography.caption) }
                        )
                    }
                }
            }
        }

        Card(modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape(DS.Radius.md)) {
            Column(modifier = Modifier.padding(DS.Spacing.lg)) {
                Text("Weekend bedtime", style = DS.Typography.labelLarge)
                Spacer(modifier = Modifier.height(DS.Spacing.sm))
                FlowRow(horizontalArrangement = Arrangement.spacedBy(DS.Spacing.sm)) {
                    listOf("7:30 PM", "8:00 PM", "8:30 PM", "9:00 PM", "9:30 PM").forEach { time ->
                        FilterChip(
                            selected = state.weekendBedtime == time, enabled = !state.isSaving,
                            onClick = { viewModel.setBedtime(weekend = time) },
                            label = { Text(time, style = DS.Typography.caption) }
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun FirstPlanStep(state: OnboardingState, viewModel: OnboardingViewModel) {
    Column(
        modifier = Modifier.fillMaxSize().verticalScroll(rememberScrollState()),
        verticalArrangement = Arrangement.spacedBy(DS.Spacing.lg)
    ) {
        Text("What would help first?", style = DS.Typography.title)
        Text("We’ll ask for the details this task needs. You can use the other tools later.", style = DS.Typography.body, color = DS.Colors.textSecondary)

        val options = listOf(
            Triple("🍽️", "Meal Plan", "meals"),
            Triple("🌙", "Bedtime Routine", "routines"),
            Triple("📋", "Chore Chart", "chores")
        )

        options.forEach { (icon, label, mode) ->
            Card(
                onClick = { viewModel.selectFirstPlan(mode) },
                enabled = !state.isSaving,
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(DS.Radius.md),
                colors = CardDefaults.cardColors(
                    containerColor = if (state.firstPlanChoice == mode)
                        DS.Colors.primaryButton.copy(alpha = 0.1f)
                    else DS.Colors.cardBackground
                ),
                border = if (state.firstPlanChoice == mode)
                    CardDefaults.outlinedCardBorder()
                else null
            ) {
                Row(
                    modifier = Modifier.padding(DS.Spacing.lg),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(DS.Spacing.md)
                ) {
                    Text(icon, style = DS.Typography.title)
                    Text(label, style = DS.Typography.subtitle)
                }
            }
        }
    }
}
