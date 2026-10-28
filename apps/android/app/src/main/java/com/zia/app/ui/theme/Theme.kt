package com.zia.app.ui.theme

import android.os.Build
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

private val LightColorScheme = lightColorScheme(
    primary = Color(0xFF374151),
    onPrimary = Color.White,
    primaryContainer = Color(0xFFF3F4F6),
    secondary = Color(0xFF3B82F6),
    background = Color(0xFFF7F7FA),
    surface = Color.White,
    onBackground = Color(0xFF111827),
    onSurface = Color(0xFF111827),
    error = Color(0xFFDC2626),
    outline = Color(0xFFE5E7EB),
    surfaceVariant = Color(0xFFF3F4F6),
)

private val DarkColorScheme = darkColorScheme(
    primary = Color(0xFFE5E7EB),
    onPrimary = Color(0xFF1C1C1E),
    primaryContainer = Color(0xFF4B5563),
    secondary = Color(0xFF3B82F6),
    background = Color(0xFF1C1C1E),
    surface = Color(0xFF2C2C2E),
    onBackground = Color(0xFFF9FAFB),
    onSurface = Color(0xFFF9FAFB),
    error = Color(0xFFDC2626),
    outline = Color(0xFF3A3A3C),
    surfaceVariant = Color(0xFF3A3A3C),
)

@Composable
fun ZiaTheme(
    darkTheme: Boolean = isSystemInDarkTheme(),
    content: @Composable () -> Unit
) {
    val colorScheme = if (darkTheme) DarkColorScheme else LightColorScheme

    MaterialTheme(
        colorScheme = colorScheme,
        content = content
    )
}
