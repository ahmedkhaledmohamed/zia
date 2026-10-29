package com.zia.app.ui.profile

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import com.zia.app.data.api.models.householdDetails
import com.zia.app.ui.theme.DS

@Composable
fun HouseholdDetailsScreen(state: ProfileUiState, onBack: () -> Unit, onRetry: () -> Unit) {
    ProfileDetailsPage("Household", state.isLoading, state.profileError, onBack, onRetry) {
        val profile = state.profile
        if (profile == null) {
            Text("No household details yet", style = DS.Typography.subtitle)
        } else {
            val details = profile.householdDetails()
            DetailSection("Adults") {
                if (details.adults.isNotEmpty()) {
                    details.adults.forEachIndexed { index, adult ->
                        DetailValue(adult.name ?: "Adult ${index + 1}", adult.role ?: "Role not set")
                    }
                } else {
                    Text(details.adultCount?.let { "$it ${if (it == 1) "adult" else "adults"}" } ?: "Not set")
                }
            }
            DetailSection("Children") {
                if (details.children.isEmpty()) Text("No children added")
                details.children.forEachIndexed { index, child ->
                    DetailValue(child.name ?: "Child ${index + 1}", child.ageYears?.let { "Age: $it" } ?: "Age not set")
                    child.bedtime?.let { DetailValue("Bedtime", it) }
                }
            }
            DetailSection("Preferences") {
                DetailValue("Allergies", details.allergies.joinToString().ifBlank { "Not set" })
                DetailValue("Diet", details.dietStyle ?: "Not set")
                DetailValue("Ingredients to avoid", details.avoidIngredients.joinToString().ifBlank { "Not set" })
                DetailValue("Preferred cuisines", details.preferredCuisines.joinToString().ifBlank { "Not set" })
            }
            DetailSection("Bedtime") {
                DetailValue("Weekdays", details.weekdayBedtime ?: "Not set")
                DetailValue("Weekends", details.weekendBedtime ?: "Not set")
            }
            details.notes?.let { notes -> DetailSection("Notes") { Text(notes) } }
        }
    }
}

@Composable
fun UsageScreen(state: ProfileUiState, onBack: () -> Unit, onRetry: () -> Unit) {
    ProfileDetailsPage("Usage", state.isLoading, state.usageError, onBack, onRetry) {
        val usage = state.usage
        if (usage == null) {
            Text("Usage unavailable", style = DS.Typography.subtitle)
            Button(onClick = onRetry) { Text("Retry") }
        } else {
            Text("Last 30 days", style = DS.Typography.subtitle)
            DetailSection("Activity") {
                DetailValue("AI requests", usage.totalRequests.toString())
                DetailValue("Tokens used", usage.totalTokens.toString())
            }
            DetailSection("Account") {
                DetailValue("Tier", usage.tier ?: "Not available")
                DetailValue("Requests remaining", usage.remainingRequests?.toString() ?: "Not available")
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun ProfileDetailsPage(
    title: String,
    isLoading: Boolean,
    error: String?,
    onBack: () -> Unit,
    onRetry: () -> Unit,
    content: @Composable ColumnScope.() -> Unit
) {
    Column(modifier = Modifier.fillMaxSize()) {
        TopAppBar(
            title = { Text(title, style = DS.Typography.subtitle) },
            navigationIcon = {
                IconButton(onClick = onBack) {
                    Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back")
                }
            }
        )
        if (isLoading) {
            Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
        } else if (error != null) {
            Column(
                modifier = Modifier.fillMaxSize().padding(DS.Spacing.lg),
                verticalArrangement = Arrangement.Center,
                horizontalAlignment = Alignment.CenterHorizontally
            ) {
                Text(error, color = DS.Colors.danger)
                Spacer(Modifier.height(DS.Spacing.md))
                Button(onClick = onRetry) { Text("Retry") }
            }
        } else {
            Column(
                modifier = Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(DS.Spacing.lg),
                verticalArrangement = Arrangement.spacedBy(DS.Spacing.lg),
                content = content
            )
        }
    }
}

@Composable
private fun DetailSection(title: String, content: @Composable ColumnScope.() -> Unit) {
    Card(modifier = Modifier.fillMaxWidth()) {
        Column(Modifier.padding(DS.Spacing.lg), verticalArrangement = Arrangement.spacedBy(DS.Spacing.md)) {
            Text(title, style = DS.Typography.subtitle)
            content()
        }
    }
}

@Composable
private fun DetailValue(label: String, value: String) {
    Column {
        Text(label, style = DS.Typography.labelLarge)
        Text(value, style = DS.Typography.body, color = DS.Colors.textSecondary)
    }
}
