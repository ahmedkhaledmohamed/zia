package com.zia.app.ui.profile

import android.content.ActivityNotFoundException
import android.content.Intent
import android.net.Uri
import android.provider.Settings
import android.widget.Toast
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Logout
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.hilt.navigation.compose.hiltViewModel
import com.zia.app.ui.theme.DS

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ProfileScreen(
    onHousehold: () -> Unit,
    onSavedPlans: () -> Unit,
    onUsage: () -> Unit,
    onRoutines: () -> Unit,
    onChores: () -> Unit,
    onChat: () -> Unit,
    onReview: () -> Unit,
    viewModel: ProfileViewModel = hiltViewModel()
) {
    val uiState by viewModel.uiState.collectAsState()
    val context = LocalContext.current

    if (uiState.showDeleteConfirm) {
        AlertDialog(
            onDismissRequest = { viewModel.dismissDeleteConfirm() },
            title = { Text("Delete Account") },
            text = { Text("This will permanently delete all your data. This action cannot be undone.") },
            confirmButton = {
                TextButton(onClick = { viewModel.deleteAccount() }) {
                    Text("Delete", color = DS.Colors.danger)
                }
            },
            dismissButton = {
                TextButton(onClick = { viewModel.dismissDeleteConfirm() }) {
                    Text("Cancel")
                }
            }
        )
    }

    Column(modifier = Modifier.fillMaxSize()) {
        TopAppBar(
            windowInsets = WindowInsets(0, 0, 0, 0),
            title = { Text("Household", style = DS.Typography.title) },
            actions = {
                IconButton(onClick = { viewModel.signOut() }) {
                    Icon(Icons.AutoMirrored.Filled.Logout, contentDescription = "Sign out")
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
                verticalArrangement = Arrangement.spacedBy(DS.Spacing.md)
            ) {
                // Stats row
                item {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(DS.Spacing.md)
                    ) {
                        StatCard(
                            label = "Saved Plans",
                            value = uiState.savedCount?.toString() ?: "—",
                            icon = Icons.Default.Bookmark,
                            modifier = Modifier.weight(1f)
                        )
                        StatCard(
                            label = "AI Requests",
                            value = uiState.usage?.totalRequests?.toString() ?: "—",
                            icon = Icons.Default.AutoAwesome,
                            modifier = Modifier.weight(1f)
                        )
                    }
                }

                // Household
                item {
                    SettingsSection(
                        icon = Icons.Default.FamilyRestroom,
                        title = "Household",
                        subtitle = "Family members, ages, and preferences",
                        onClick = onHousehold
                    )
                }

                item { SettingsSection(icon = Icons.Default.Bedtime, title = "Bedtime routines", subtitle = "Create a routine", onClick = onRoutines) }
                item { SettingsSection(icon = Icons.Default.Checklist, title = "Chores", subtitle = "Plan household tasks", onClick = onChores) }
                item { SettingsSection(icon = Icons.Default.ChatBubble, title = "Ask Zia", subtitle = "Other family questions", onClick = onChat) }
                item { SettingsSection(icon = Icons.Default.DateRange, title = "Weekly review", subtitle = "Review your family’s week", onClick = onReview) }

                // Saved artifacts
                item {
                    SettingsSection(
                        icon = Icons.Default.Bookmark,
                        title = "Saved Plans",
                        subtitle = "Meal plans, routines, and chore schedules",
                        onClick = onSavedPlans
                    )
                }

                // Notifications
                item {
                    SettingsSection(
                        icon = Icons.Default.Notifications,
                        title = "Notifications",
                        subtitle = "Notification permission and categories",
                        onClick = {
                            try {
                                context.startActivity(
                                    Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS)
                                        .putExtra(Settings.EXTRA_APP_PACKAGE, context.packageName)
                                )
                            } catch (_: ActivityNotFoundException) {
                                try {
                                    context.startActivity(
                                        Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                                            Uri.parse("package:${context.packageName}"))
                                    )
                                } catch (_: ActivityNotFoundException) {
                                    Toast.makeText(context, "Notification settings are unavailable on this device.", Toast.LENGTH_LONG).show()
                                }
                            }
                        }
                    )
                }

                // Usage
                item {
                    SettingsSection(
                        icon = Icons.Default.BarChart,
                        title = "Usage",
                        subtitle = uiState.usage?.let {
                            "Tier: ${it.tier ?: "—"} · ${it.remainingRequests ?: "—"} requests remaining"
                        } ?: "Usage unavailable",
                        onClick = onUsage
                    )
                }

                // Danger zone
                item { Spacer(modifier = Modifier.height(DS.Spacing.xl)) }
                item {
                    TextButton(
                        onClick = { viewModel.showDeleteConfirm() },
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Text("Delete Account", color = DS.Colors.danger, style = DS.Typography.labelLarge)
                    }
                }
            }
        }
    }
}

@Composable
private fun StatCard(
    label: String,
    value: String,
    icon: ImageVector,
    modifier: Modifier = Modifier
) {
    Card(
        modifier = modifier,
        shape = RoundedCornerShape(DS.Radius.md)
    ) {
        Column(
            modifier = Modifier.padding(DS.Spacing.lg),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Icon(icon, contentDescription = null, tint = DS.Colors.textSecondary)
            Spacer(modifier = Modifier.height(DS.Spacing.sm))
            Text(value, style = DS.Typography.title)
            Text(label, style = DS.Typography.caption, color = DS.Colors.textSecondary)
        }
    }
}

@Composable
private fun SettingsSection(
    icon: ImageVector,
    title: String,
    subtitle: String,
    onClick: () -> Unit
) {
    Card(
        onClick = onClick,
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(DS.Radius.md)
    ) {
        Row(
            modifier = Modifier.padding(DS.Spacing.lg),
            horizontalArrangement = Arrangement.spacedBy(DS.Spacing.lg),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Icon(icon, contentDescription = null, tint = DS.Colors.textSecondary)
            Column(modifier = Modifier.weight(1f)) {
                Text(title, style = DS.Typography.labelLarge)
                Text(subtitle, style = DS.Typography.caption, color = DS.Colors.textSecondary)
            }
            Icon(Icons.Default.ChevronRight, contentDescription = null, tint = DS.Colors.textTertiary)
        }
    }
}
