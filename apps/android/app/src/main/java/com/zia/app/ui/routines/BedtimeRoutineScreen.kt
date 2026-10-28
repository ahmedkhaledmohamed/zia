package com.zia.app.ui.routines

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Bookmark
import androidx.compose.material.icons.filled.BookmarkBorder
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Stop
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import com.zia.app.ui.components.DSButton
import com.zia.app.ui.components.DSButtonStyle
import com.zia.app.ui.theme.DS

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun BedtimeRoutineScreen(
    onBack: () -> Unit = {},
    viewModel: RoutineViewModel = hiltViewModel()
) {
    val state by viewModel.state.collectAsState()
    val runState by viewModel.runState.collectAsState()

    if (runState.isRunning) {
        RoutineRunScreen(
            steps = state.steps,
            runState = runState,
            onCompleteStep = { viewModel.completeStep() },
            onSkipStep = { viewModel.skipStep() },
            onBack = { viewModel.dismissCompletion() }
        )
        return
    }

    if (runState.showCompletion) {
        RoutineCompletionScreen(
            streak = runState.currentStreak,
            onDismiss = { viewModel.dismissCompletion() }
        )
        return
    }

    Column(modifier = Modifier.fillMaxSize()) {
        TopAppBar(
            title = { Text("Bedtime Routine", style = DS.Typography.subtitle) },
            navigationIcon = {
                IconButton(onClick = onBack) {
                    Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back")
                }
            },
            actions = {
                if (state.finalData != null) {
                    IconButton(onClick = { viewModel.save() }) {
                        Icon(
                            if (state.isSaved) Icons.Default.Bookmark else Icons.Default.BookmarkBorder,
                            contentDescription = "Save",
                            tint = DS.Colors.featureRoutines
                        )
                    }
                }
            }
        )

        Column(
            modifier = Modifier
                .weight(1f)
                .verticalScroll(rememberScrollState())
                .padding(DS.Spacing.lg),
            verticalArrangement = Arrangement.spacedBy(DS.Spacing.lg)
        ) {
            if (state.planText.isEmpty() && !state.isGenerating) {
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(DS.Radius.md),
                    colors = CardDefaults.cardColors(containerColor = DS.Colors.featureRoutinesSoft)
                ) {
                    Column(
                        modifier = Modifier.padding(DS.Spacing.xl),
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(DS.Spacing.md)
                    ) {
                        Text("🌙", style = DS.Typography.displayLarge)
                        Text("Create a calming bedtime routine", style = DS.Typography.subtitle, color = DS.Colors.featureRoutines)
                        Text(
                            "Personalized based on your kids' ages and bedtime preferences.",
                            style = DS.Typography.body,
                            color = DS.Colors.textSecondary
                        )
                    }
                }
                DSButton(text = "Generate Routine", onClick = { viewModel.generate() })
            }

            if (state.isGenerating || state.streamingText.isNotEmpty()) {
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(DS.Radius.md),
                    colors = CardDefaults.cardColors(containerColor = DS.Colors.featureRoutinesSoft)
                ) {
                    Column(modifier = Modifier.padding(DS.Spacing.lg)) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Text("🌙 Routine", style = DS.Typography.subtitle, color = DS.Colors.featureRoutines)
                            if (state.isGenerating) {
                                IconButton(onClick = { viewModel.cancel() }) {
                                    Icon(Icons.Default.Stop, contentDescription = "Stop", tint = DS.Colors.danger)
                                }
                            }
                        }
                        Spacer(modifier = Modifier.height(DS.Spacing.sm))
                        Text(state.streamingText, style = DS.Typography.body)
                        if (state.isGenerating) {
                            Spacer(modifier = Modifier.height(DS.Spacing.sm))
                            LinearProgressIndicator(modifier = Modifier.fillMaxWidth())
                        }
                    }
                }
            }

            if (state.planText.isNotEmpty() && !state.isGenerating) {
                Row(horizontalArrangement = Arrangement.spacedBy(DS.Spacing.md)) {
                    DSButton(
                        text = "Start Routine",
                        onClick = { /* TODO: parse steps and start run */ },
                        modifier = Modifier.weight(1f)
                    )
                    DSButton(
                        text = "Regenerate",
                        onClick = { viewModel.generate() },
                        style = DSButtonStyle.Secondary,
                        modifier = Modifier.weight(1f)
                    )
                }
            }

            state.error?.let { error ->
                Card(colors = CardDefaults.cardColors(containerColor = DS.Colors.danger.copy(alpha = 0.1f))) {
                    Text(error, modifier = Modifier.padding(DS.Spacing.lg), color = DS.Colors.danger)
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun RoutineRunScreen(
    steps: List<RoutineStep>,
    runState: RoutineRunState,
    onCompleteStep: () -> Unit,
    onSkipStep: () -> Unit,
    onBack: () -> Unit
) {
    val currentStep = steps.getOrNull(runState.currentStepIndex)
    val minutes = runState.elapsedSeconds / 60
    val seconds = runState.elapsedSeconds % 60

    Column(modifier = Modifier.fillMaxSize()) {
        TopAppBar(
            title = { Text("Step ${runState.currentStepIndex + 1} of ${steps.size}") },
            navigationIcon = {
                IconButton(onClick = onBack) {
                    Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back")
                }
            }
        )

        // Progress
        LinearProgressIndicator(
            progress = { (runState.completedSteps.size.toFloat()) / steps.size },
            modifier = Modifier.fillMaxWidth().padding(horizontal = DS.Spacing.lg),
            color = DS.Colors.featureRoutines
        )

        Column(
            modifier = Modifier
                .weight(1f)
                .padding(DS.Spacing.xl),
            verticalArrangement = Arrangement.Center,
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            if (currentStep != null) {
                Text(currentStep.icon, style = DS.Typography.displayLarge)
                Spacer(modifier = Modifier.height(DS.Spacing.xl))
                Text(currentStep.title, style = DS.Typography.title)
                Spacer(modifier = Modifier.height(DS.Spacing.sm))
                Text(currentStep.description, style = DS.Typography.body, color = DS.Colors.textSecondary)
                Spacer(modifier = Modifier.height(DS.Spacing.xl))

                // Timer
                Text(
                    text = "%02d:%02d".format(minutes, seconds),
                    style = DS.Typography.displayMedium,
                    color = DS.Colors.featureRoutines
                )
                if (currentStep.durationMinutes > 0) {
                    Text(
                        "~${currentStep.durationMinutes} min suggested",
                        style = DS.Typography.caption,
                        color = DS.Colors.textTertiary
                    )
                }
            }
        }

        // Actions
        Row(
            modifier = Modifier.padding(DS.Spacing.xl),
            horizontalArrangement = Arrangement.spacedBy(DS.Spacing.md)
        ) {
            DSButton(
                text = "Skip",
                onClick = onSkipStep,
                style = DSButtonStyle.Ghost,
                modifier = Modifier.weight(1f)
            )
            DSButton(
                text = if (runState.currentStepIndex == steps.lastIndex) "Finish" else "Done",
                onClick = onCompleteStep,
                modifier = Modifier.weight(2f)
            )
        }
    }
}

@Composable
fun RoutineCompletionScreen(streak: Int, onDismiss: () -> Unit) {
    Box(
        modifier = Modifier.fillMaxSize(),
        contentAlignment = Alignment.Center
    ) {
        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(DS.Spacing.lg)
        ) {
            Text("🎉", style = DS.Typography.displayLarge)
            Text("Routine Complete!", style = DS.Typography.title)
            if (streak > 0) {
                Text("🔥 $streak day streak", style = DS.Typography.subtitle, color = DS.Colors.featureRoutines)
            }
            Spacer(modifier = Modifier.height(DS.Spacing.xl))
            DSButton(text = "Done", onClick = onDismiss, modifier = Modifier.width(200.dp))
        }
    }
}
