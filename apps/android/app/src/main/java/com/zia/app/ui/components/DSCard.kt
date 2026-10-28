package com.zia.app.ui.components

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import com.zia.app.ui.theme.DS

@Composable
fun DSCard(
    modifier: Modifier = Modifier,
    onClick: (() -> Unit)? = null,
    content: @Composable ColumnScope.() -> Unit
) {
    if (onClick != null) {
        Card(
            onClick = onClick,
            modifier = modifier.fillMaxWidth(),
            shape = RoundedCornerShape(DS.Radius.md),
            colors = CardDefaults.cardColors(containerColor = DS.Colors.cardBackground)
        ) {
            Column(modifier = Modifier.padding(DS.Spacing.lg), content = content)
        }
    } else {
        Card(
            modifier = modifier.fillMaxWidth(),
            shape = RoundedCornerShape(DS.Radius.md),
            colors = CardDefaults.cardColors(containerColor = DS.Colors.cardBackground)
        ) {
            Column(modifier = Modifier.padding(DS.Spacing.lg), content = content)
        }
    }
}

@Composable
fun DSFeatureCard(
    title: String,
    subtitle: String,
    icon: String,
    color: Color,
    softColor: Color,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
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
            Text(title, style = DS.Typography.labelLarge, color = color)
            Text(subtitle, style = DS.Typography.caption, color = DS.Colors.textSecondary)
        }
    }
}

@Composable
fun MissionChip(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    SuggestionChip(
        onClick = onClick,
        label = { Text(text, style = DS.Typography.labelMedium) },
        modifier = modifier,
        shape = RoundedCornerShape(DS.Radius.pill)
    )
}
