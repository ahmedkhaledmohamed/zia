package com.zia.app.ui.home

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.zia.app.ui.theme.DS

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun HomeScreen() {
    Column(modifier = Modifier.fillMaxSize()) {
        TopAppBar(
            title = {
                Column {
                    Text("Good morning", style = DS.Typography.caption, color = DS.Colors.textSecondary)
                    Text("Zia", style = DS.Typography.title)
                }
            }
        )

        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(DS.Spacing.lg),
            verticalArrangement = Arrangement.spacedBy(DS.Spacing.lg)
        ) {
            // Briefing card placeholder
            item {
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    shape = MaterialTheme.shapes.medium
                ) {
                    Column(modifier = Modifier.padding(DS.Spacing.lg)) {
                        Text("Daily Briefing", style = DS.Typography.subtitle)
                        Spacer(modifier = Modifier.height(DS.Spacing.sm))
                        Text(
                            "Your family's daily summary will appear here.",
                            style = DS.Typography.body,
                            color = DS.Colors.textSecondary
                        )
                    }
                }
            }

            // Agent grid placeholder
            item {
                Text("What can I help with?", style = DS.Typography.subtitle)
            }

            item {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(DS.Spacing.md)
                ) {
                    AgentCard(
                        title = "Meals",
                        subtitle = "Plan dinners",
                        color = DS.Colors.featureMeals,
                        modifier = Modifier.weight(1f)
                    )
                    AgentCard(
                        title = "Routines",
                        subtitle = "Bedtime help",
                        color = DS.Colors.featureRoutines,
                        modifier = Modifier.weight(1f)
                    )
                }
            }

            item {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(DS.Spacing.md)
                ) {
                    AgentCard(
                        title = "Chores",
                        subtitle = "Weekly chart",
                        color = DS.Colors.featureChores,
                        modifier = Modifier.weight(1f)
                    )
                    AgentCard(
                        title = "More",
                        subtitle = "Ask anything",
                        color = DS.Colors.featureActivities,
                        modifier = Modifier.weight(1f)
                    )
                }
            }
        }
    }
}

@Composable
private fun AgentCard(
    title: String,
    subtitle: String,
    color: androidx.compose.ui.graphics.Color,
    modifier: Modifier = Modifier
) {
    Card(
        modifier = modifier,
        shape = MaterialTheme.shapes.medium,
        colors = CardDefaults.cardColors(containerColor = color.copy(alpha = 0.1f))
    ) {
        Column(modifier = Modifier.padding(DS.Spacing.lg)) {
            Text(title, style = DS.Typography.labelLarge, color = color)
            Text(subtitle, style = DS.Typography.caption, color = DS.Colors.textSecondary)
        }
    }
}
