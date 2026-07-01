package com.zia.app.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.ReadOnlyComposable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight

object DS {

    object Colors {
        // Core backgrounds
        val bgPrimary @Composable @ReadOnlyComposable get() = dynamicColor(light = 0xFFFFFFFF, dark = 0xFF1C1C1E)
        val bgSurface @Composable @ReadOnlyComposable get() = dynamicColor(light = 0xFFF7F7FA, dark = 0xFF2C2C2E)

        // Primary UI color
        val primary @Composable @ReadOnlyComposable get() = dynamicColor(light = 0xFF374151, dark = 0xFFE5E7EB)
        val primarySoft @Composable @ReadOnlyComposable get() = dynamicColor(light = 0xFFF3F4F6, dark = 0xFF4B5563)
        val primaryButton = Color(0xFF374151)

        // Feature-specific colors
        val featureMeals = Color(0xFF10B981)
        val featureRoutines = Color(0xFF8B5CF6)
        val featureChores = Color(0xFF3B82F6)
        val featureActivities = Color(0xFFF59E0B)
        val featureSchool = Color(0xFFEC4899)
        val featureHealth = Color(0xFF14B8A6)
        val featureEvents = Color(0xFFF97316)
        val featureTravel = Color(0xFF6366F1)

        // Feature soft backgrounds
        val featureMealsSoft @Composable @ReadOnlyComposable get() = dynamicColor(light = 0xFFD1FAE5, dark = 0xFF064E3B)
        val featureRoutinesSoft @Composable @ReadOnlyComposable get() = dynamicColor(light = 0xFFEDE9FE, dark = 0xFF4C1D95)
        val featureChoresSoft @Composable @ReadOnlyComposable get() = dynamicColor(light = 0xFFDBEAFE, dark = 0xFF1E3A8A)
        val featureActivitiesSoft @Composable @ReadOnlyComposable get() = dynamicColor(light = 0xFFFEF3C7, dark = 0xFF78350F)
        val featureSchoolSoft @Composable @ReadOnlyComposable get() = dynamicColor(light = 0xFFFCE7F3, dark = 0xFF831843)
        val featureHealthSoft @Composable @ReadOnlyComposable get() = dynamicColor(light = 0xFFCCFBF1, dark = 0xFF134E4A)
        val featureEventsSoft @Composable @ReadOnlyComposable get() = dynamicColor(light = 0xFFFFEDD5, dark = 0xFF7C2D12)
        val featureTravelSoft @Composable @ReadOnlyComposable get() = dynamicColor(light = 0xFFE0E7FF, dark = 0xFF312E81)

        // Status colors
        val danger = Color(0xFFDC2626)
        val success = Color(0xFF22C55E)

        // Text colors
        val textPrimary @Composable @ReadOnlyComposable get() = dynamicColor(light = 0xFF111827, dark = 0xFFF9FAFB)
        val textSecondary @Composable @ReadOnlyComposable get() = dynamicColor(light = 0xFF6B7280, dark = 0xFF9CA3AF)
        val textTertiary @Composable @ReadOnlyComposable get() = dynamicColor(light = 0xFF9CA3AF, dark = 0xFF6B7280)

        // Chat bubbles
        val userBubble @Composable @ReadOnlyComposable get() = dynamicColor(light = 0xFF374151, dark = 0xFF4B5563)
        val assistantBubble @Composable @ReadOnlyComposable get() = dynamicColor(light = 0xFFF3F4F6, dark = 0xFF2C2C2E)

        // Borders and dividers
        val border @Composable @ReadOnlyComposable get() = dynamicColor(light = 0xFFE5E7EB, dark = 0xFF3A3A3C)
        val divider @Composable @ReadOnlyComposable get() = dynamicColor(light = 0xFFF3F4F6, dark = 0xFF3A3A3C)
        val surfaceElevated @Composable @ReadOnlyComposable get() = dynamicColor(light = 0xFFF9FAFB, dark = 0xFF3A3A3C)
        val cardBackground @Composable @ReadOnlyComposable get() = dynamicColor(light = 0xFFFFFFFF, dark = 0xFF2C2C2E)
    }

    object Spacing {
        val xxs: Dp = 2.dp
        val xs: Dp = 4.dp
        val sm: Dp = 8.dp
        val md: Dp = 12.dp
        val lg: Dp = 16.dp
        val xl: Dp = 24.dp
        val xxl: Dp = 32.dp
    }

    object Radius {
        val sm: Dp = 8.dp
        val md: Dp = 12.dp
        val lg: Dp = 16.dp
        val pill: Dp = 999.dp
    }

    object Typography {
        val title = TextStyle(fontSize = 24.sp, fontWeight = FontWeight.Bold, lineHeight = 30.sp)
        val subtitle = TextStyle(fontSize = 18.sp, fontWeight = FontWeight.SemiBold, lineHeight = 24.sp)
        val body = TextStyle(fontSize = 15.sp, fontWeight = FontWeight.Normal, lineHeight = 20.sp)
        val caption = TextStyle(fontSize = 13.sp, fontWeight = FontWeight.Normal, lineHeight = 18.sp)
        val displayLarge = TextStyle(fontSize = 34.sp, fontWeight = FontWeight.Bold)
        val displayMedium = TextStyle(fontSize = 28.sp, fontWeight = FontWeight.Bold)
        val titleLarge = TextStyle(fontSize = 24.sp, fontWeight = FontWeight.SemiBold)
        val titleMedium = TextStyle(fontSize = 20.sp, fontWeight = FontWeight.SemiBold)
        val titleSmall = TextStyle(fontSize = 18.sp, fontWeight = FontWeight.SemiBold)
        val bodyLarge = TextStyle(fontSize = 17.sp, fontWeight = FontWeight.Normal)
        val bodyMedium = TextStyle(fontSize = 15.sp, fontWeight = FontWeight.Normal)
        val bodySmall = TextStyle(fontSize = 13.sp, fontWeight = FontWeight.Normal)
        val labelLarge = TextStyle(fontSize = 15.sp, fontWeight = FontWeight.Medium)
        val labelMedium = TextStyle(fontSize = 13.sp, fontWeight = FontWeight.Medium)
        val labelSmall = TextStyle(fontSize = 11.sp, fontWeight = FontWeight.Medium)
    }
}

@Composable
@ReadOnlyComposable
private fun dynamicColor(light: Long, dark: Long): Color {
    return if (isSystemInDarkTheme()) Color(dark) else Color(light)
}
