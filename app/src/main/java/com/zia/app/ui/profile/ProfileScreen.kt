package com.zia.app.ui.profile

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Logout
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.hilt.navigation.compose.hiltViewModel
import com.zia.app.domain.AppSession
import com.zia.app.ui.theme.DS

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ProfileScreen() {
    Column(modifier = Modifier.fillMaxSize()) {
        TopAppBar(
            title = { Text("Profile", style = DS.Typography.title) }
        )

        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(DS.Spacing.lg),
            verticalArrangement = Arrangement.spacedBy(DS.Spacing.md)
        ) {
            item {
                Card(modifier = Modifier.fillMaxWidth()) {
                    Column(modifier = Modifier.padding(DS.Spacing.lg)) {
                        Text("Household", style = DS.Typography.subtitle)
                        Spacer(modifier = Modifier.height(DS.Spacing.sm))
                        Text(
                            "Set up your family profile to get personalized plans.",
                            style = DS.Typography.body,
                            color = DS.Colors.textSecondary
                        )
                    }
                }
            }

            item {
                Card(modifier = Modifier.fillMaxWidth()) {
                    Column(modifier = Modifier.padding(DS.Spacing.lg)) {
                        Text("Saved Plans", style = DS.Typography.subtitle)
                        Spacer(modifier = Modifier.height(DS.Spacing.sm))
                        Text(
                            "Your saved meal plans, routines, and chore schedules.",
                            style = DS.Typography.body,
                            color = DS.Colors.textSecondary
                        )
                    }
                }
            }

            item {
                Card(modifier = Modifier.fillMaxWidth()) {
                    Column(modifier = Modifier.padding(DS.Spacing.lg)) {
                        Text("Settings", style = DS.Typography.subtitle)
                        Spacer(modifier = Modifier.height(DS.Spacing.sm))
                        Text(
                            "Notifications, usage, and account settings.",
                            style = DS.Typography.body,
                            color = DS.Colors.textSecondary
                        )
                    }
                }
            }
        }
    }
}
