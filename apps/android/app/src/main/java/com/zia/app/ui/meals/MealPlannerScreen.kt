package com.zia.app.ui.meals

import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Bookmark
import androidx.compose.material.icons.filled.BookmarkBorder
import androidx.compose.material.icons.filled.Stop
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.hilt.navigation.compose.hiltViewModel
import com.zia.app.ui.components.DSButton
import com.zia.app.ui.components.DSButtonStyle
import com.zia.app.ui.theme.DS

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun MealPlannerScreen(
    onBack: () -> Unit = {},
    viewModel: MealPlannerViewModel = hiltViewModel()
) {
    val state by viewModel.state.collectAsState()

    Column(modifier = Modifier.fillMaxSize()) {
        TopAppBar(
            title = { Text("Meal Planner", style = DS.Typography.subtitle) },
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
                            tint = DS.Colors.featureMeals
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
            // Presets (only show before generation)
            if (state.planText.isEmpty() && !state.isGenerating) {
                // Days
                Text("How many days?", style = DS.Typography.labelLarge)
                Row(horizontalArrangement = Arrangement.spacedBy(DS.Spacing.sm)) {
                    viewModel.daysOptions.forEach { (value, label) ->
                        FilterChip(
                            selected = state.selectedDays == value,
                            onClick = { viewModel.setDays(value) },
                            label = { Text(label) },
                            shape = RoundedCornerShape(DS.Radius.pill)
                        )
                    }
                }

                // Effort
                Text("Effort level", style = DS.Typography.labelLarge)
                Row(
                    modifier = Modifier.horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(DS.Spacing.sm)
                ) {
                    viewModel.effortOptions.forEach { (value, label) ->
                        FilterChip(
                            selected = state.selectedEffort == value,
                            onClick = { viewModel.setEffort(value) },
                            label = { Text(label) },
                            shape = RoundedCornerShape(DS.Radius.pill)
                        )
                    }
                }

                // Cuisine
                Text("Cuisine", style = DS.Typography.labelLarge)
                Row(
                    modifier = Modifier.horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(DS.Spacing.sm)
                ) {
                    viewModel.cuisineOptions.forEach { (value, label) ->
                        FilterChip(
                            selected = state.selectedCuisine == value,
                            onClick = { viewModel.setCuisine(value) },
                            label = { Text(label) },
                            shape = RoundedCornerShape(DS.Radius.pill)
                        )
                    }
                }

                Spacer(modifier = Modifier.height(DS.Spacing.md))
                DSButton(text = "Generate Meal Plan", onClick = { viewModel.generate() })
            }

            // Streaming / result
            if (state.isGenerating || state.streamingText.isNotEmpty()) {
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(DS.Radius.md),
                    colors = CardDefaults.cardColors(containerColor = DS.Colors.featureMealsSoft)
                ) {
                    Column(modifier = Modifier.padding(DS.Spacing.lg)) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Text("🍽️ Meal Plan", style = DS.Typography.subtitle, color = DS.Colors.featureMeals)
                            if (state.isGenerating) {
                                IconButton(onClick = { viewModel.cancel() }) {
                                    Icon(Icons.Default.Stop, contentDescription = "Stop", tint = DS.Colors.danger)
                                }
                            }
                        }
                        Spacer(modifier = Modifier.height(DS.Spacing.sm))
                        Text(
                            text = state.streamingText,
                            style = DS.Typography.body,
                            color = DS.Colors.textPrimary
                        )
                        if (state.isGenerating) {
                            Spacer(modifier = Modifier.height(DS.Spacing.sm))
                            LinearProgressIndicator(modifier = Modifier.fillMaxWidth())
                        }
                    }
                }
            }

            // Regenerate button
            if (state.planText.isNotEmpty() && !state.isGenerating) {
                DSButton(
                    text = "Regenerate",
                    onClick = { viewModel.generate() },
                    style = DSButtonStyle.Secondary
                )
            }

            // Error
            state.error?.let { error ->
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    colors = CardDefaults.cardColors(containerColor = DS.Colors.danger.copy(alpha = 0.1f))
                ) {
                    Text(
                        text = error,
                        modifier = Modifier.padding(DS.Spacing.lg),
                        color = DS.Colors.danger,
                        style = DS.Typography.body
                    )
                }
            }
        }
    }
}
