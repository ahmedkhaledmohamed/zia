package com.zia.widgets

import android.content.Context
import androidx.compose.runtime.Composable
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.glance.*
import androidx.glance.appwidget.GlanceAppWidget
import androidx.glance.appwidget.GlanceAppWidgetReceiver
import androidx.glance.appwidget.provideContent
import androidx.glance.layout.*
import androidx.glance.text.FontWeight
import androidx.glance.text.Text
import androidx.glance.text.TextStyle

class RoutineStreakWidget : GlanceAppWidget() {

    override suspend fun provideGlance(context: Context, id: GlanceId) {
        val prefs = context.getSharedPreferences("zia_widget_data", Context.MODE_PRIVATE)
        val currentStreak = prefs.getInt("widget_streak_current", 0)
        val longestStreak = prefs.getInt("widget_streak_longest", 0)

        provideContent {
            WidgetContent(currentStreak, longestStreak)
        }
    }

    @Composable
    private fun WidgetContent(current: Int, longest: Int) {
        Column(
            modifier = GlanceModifier
                .fillMaxSize()
                .padding(16.dp)
                .background(GlanceTheme.colors.surface),
            verticalAlignment = Alignment.CenterVertically,
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Text(
                text = "🔥",
                style = TextStyle(fontSize = 28.sp)
            )
            Spacer(modifier = GlanceModifier.height(4.dp))
            Text(
                text = "$current",
                style = TextStyle(fontSize = 32.sp, fontWeight = FontWeight.Bold)
            )
            Text(
                text = "day streak",
                style = TextStyle(fontSize = 12.sp)
            )
            Spacer(modifier = GlanceModifier.height(8.dp))
            Text(
                text = "Best: $longest days",
                style = TextStyle(fontSize = 11.sp)
            )
        }
    }
}

class RoutineStreakWidgetReceiver : GlanceAppWidgetReceiver() {
    override val glanceAppWidget = RoutineStreakWidget()
}
