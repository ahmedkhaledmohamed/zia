package com.zia.app.ui.home

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import com.zia.app.ui.theme.DS

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun HomeScreen(
    onMeals: () -> Unit,
    onRoutines: () -> Unit,
    onChores: () -> Unit,
    onChat: () -> Unit,
    onSavedPlans: () -> Unit,
    onShopping: () -> Unit,
    viewModel: HomeViewModel = hiltViewModel()
) {
    val uiState by viewModel.uiState.collectAsState()

    Column(modifier = Modifier.fillMaxSize()) {
        TopAppBar(
            title = {
                Column {
                    Text(uiState.greeting, style = DS.Typography.caption, color = DS.Colors.textSecondary)
                    Text("Zia", style = DS.Typography.title)
                }
            },
            actions = {
                IconButton(onClick = { viewModel.loadDashboard() }) {
                    Icon(Icons.Default.Refresh, contentDescription = "Refresh")
                }
            }
        )

        if (uiState.isLoading) {
            Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                CircularProgressIndicator()
            }
        } else {
            LazyColumn(
                modifier = Modifier.fillMaxSize(),
                contentPadding = PaddingValues(DS.Spacing.lg),
                verticalArrangement = Arrangement.spacedBy(DS.Spacing.lg)
            ) {
                item {
                    Row(horizontalArrangement = Arrangement.spacedBy(DS.Spacing.md)) {
                        OutlinedButton(onClick = onSavedPlans, modifier = Modifier.weight(1f)) { Text("Saved plans") }
                        OutlinedButton(onClick = onShopping, modifier = Modifier.weight(1f)) { Text("Shopping list") }
                    }
                }
                // Daily briefing
                item {
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(DS.Radius.md)
                    ) {
                        Column(modifier = Modifier.padding(DS.Spacing.lg)) {
                            Text("Daily Briefing", style = DS.Typography.subtitle)
                            Spacer(modifier = Modifier.height(DS.Spacing.sm))
                            Text(
                                text = uiState.briefing?.text ?: "Tap refresh to load your daily briefing.",
                                style = DS.Typography.body,
                                color = DS.Colors.textSecondary
                            )
                        }
                    }
                }

                // Streak card
                uiState.routineStats?.let { stats ->
                    if (stats.currentStreak > 0) {
                        item {
                            Card(
                                modifier = Modifier.fillMaxWidth(),
                                shape = RoundedCornerShape(DS.Radius.md),
                                colors = CardDefaults.cardColors(containerColor = DS.Colors.featureRoutinesSoft)
                            ) {
                                Row(
                                    modifier = Modifier.padding(DS.Spacing.lg),
                                    horizontalArrangement = Arrangement.spacedBy(DS.Spacing.md),
                                    verticalAlignment = Alignment.CenterVertically
                                ) {
                                    Text("🔥", style = DS.Typography.title)
                                    Column {
                                        Text(
                                            "${stats.currentStreak} day streak",
                                            style = DS.Typography.labelLarge,
                                            color = DS.Colors.featureRoutines
                                        )
                                        Text(
                                            "Best: ${stats.longestStreak} days",
                                            style = DS.Typography.caption,
                                            color = DS.Colors.textSecondary
                                        )
                                    }
                                }
                            }
                        }
                    }
                }

                // Agent grid
                item {
                    Text("What can I help with?", style = DS.Typography.subtitle)
                }

                item {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(DS.Spacing.md)
                    ) {
                        AgentCard("🍽️", "Meals", "Plan dinners", DS.Colors.featureMeals, DS.Colors.featureMealsSoft, Modifier.weight(1f), onClick = onMeals)
                        AgentCard("🌙", "Routines", "Bedtime help", DS.Colors.featureRoutines, DS.Colors.featureRoutinesSoft, Modifier.weight(1f), onClick = onRoutines)
                    }
                }

                item {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(DS.Spacing.md)
                    ) {
                        AgentCard("📋", "Chores", "Weekly chart", DS.Colors.featureChores, DS.Colors.featureChoresSoft, Modifier.weight(1f), onClick = onChores)
                        AgentCard("✨", "More", "Ask anything", DS.Colors.featureActivities, DS.Colors.featureActivitiesSoft, Modifier.weight(1f), onClick = onChat)
                    }
                }

                // Suggestions
                if (uiState.suggestions.isNotEmpty()) {
                    item {
                        Text("Suggestions", style = DS.Typography.subtitle)
                    }
                    uiState.suggestions.take(3).forEach { suggestion ->
                        item {
                            Card(
                                modifier = Modifier.fillMaxWidth(),
                                shape = RoundedCornerShape(DS.Radius.md)
                            ) {
                                Row(
                                    modifier = Modifier.padding(DS.Spacing.lg),
                                    horizontalArrangement = Arrangement.spacedBy(DS.Spacing.md)
                                ) {
                                    Text(suggestion.icon ?: "💡", style = DS.Typography.subtitle)
                                    Text(suggestion.text, style = DS.Typography.body, modifier = Modifier.weight(1f))
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun AgentCard(
    icon: String,
    title: String,
    subtitle: String,
    color: Color,
    softColor: Color,
    modifier: Modifier = Modifier,
    onClick: () -> Unit
) {
    Card(
        onClick = onClick,
        modifier = modifier,
        shape = RoundedCornerShape(DS.Radius.md),
        colors = CardDefaults.cardColors(containerColor = softColor)
    ) {
        Column(
            modifier = Modifier.padding(DS.Spacing.lg),
            verticalArrangement = Arrangement.spacedBy(DS.Spacing.xs)
        ) {
            Text(icon, style = DS.Typography.title)
            Text(title, style = DS.Typography.labelLarge, color = DS.Colors.textPrimary)
            Text(subtitle, style = DS.Typography.caption, color = DS.Colors.textSecondary)
        }
    }
}
