package com.zia.app.ui.components

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Bookmark
import androidx.compose.material.icons.filled.BookmarkBorder
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import com.zia.app.ui.theme.DS

@Composable
fun ArtifactSummaryCard(
    title: String,
    artifactType: String,
    preview: String,
    isSaved: Boolean,
    onSave: () -> Unit,
    onView: () -> Unit,
    modifier: Modifier = Modifier
) {
    val (color, icon) = when (artifactType) {
        "meal_plan" -> DS.Colors.featureMeals to "🍽️"
        "bedtime_routine" -> DS.Colors.featureRoutines to "🌙"
        "chore_schedule" -> DS.Colors.featureChores to "📋"
        else -> DS.Colors.featureActivities to "✨"
    }

    Card(
        modifier = modifier.fillMaxWidth(),
        shape = RoundedCornerShape(DS.Radius.md),
        colors = CardDefaults.cardColors(
            containerColor = color.copy(alpha = 0.08f)
        )
    ) {
        Column(modifier = Modifier.padding(DS.Spacing.lg)) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(
                    horizontalArrangement = Arrangement.spacedBy(DS.Spacing.sm),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(icon, style = DS.Typography.subtitle)
                    Text(title, style = DS.Typography.labelLarge, color = color)
                }
                IconButton(onClick = onSave) {
                    Icon(
                        imageVector = if (isSaved) Icons.Default.Bookmark else Icons.Default.BookmarkBorder,
                        contentDescription = if (isSaved) "Saved" else "Save",
                        tint = color
                    )
                }
            }

            Spacer(modifier = Modifier.height(DS.Spacing.sm))

            Text(
                text = preview.take(120) + if (preview.length > 120) "..." else "",
                style = DS.Typography.body,
                color = DS.Colors.textSecondary
            )

            Spacer(modifier = Modifier.height(DS.Spacing.md))

            TextButton(onClick = onView) {
                Text("View full plan", color = color, style = DS.Typography.labelMedium)
            }
        }
    }
}
