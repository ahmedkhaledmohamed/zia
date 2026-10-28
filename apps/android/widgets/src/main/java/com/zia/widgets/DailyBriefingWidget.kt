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

class DailyBriefingWidget : GlanceAppWidget() {

    override suspend fun provideGlance(context: Context, id: GlanceId) {
        val prefs = context.getSharedPreferences("zia_widget_data", Context.MODE_PRIVATE)
        val briefingText = prefs.getString("widget_briefing_text", null)

        provideContent {
            WidgetContent(briefingText)
        }
    }

    @Composable
    private fun WidgetContent(text: String?) {
        Column(
            modifier = GlanceModifier
                .fillMaxSize()
                .padding(16.dp)
                .background(GlanceTheme.colors.surface),
            verticalAlignment = Alignment.Top
        ) {
            Text(
                text = "📋 Daily Briefing",
                style = TextStyle(fontSize = 14.sp, fontWeight = FontWeight.Bold)
            )
            Spacer(modifier = GlanceModifier.height(8.dp))
            Text(
                text = text ?: "Open Zia to generate your daily briefing.",
                style = TextStyle(fontSize = 13.sp),
                maxLines = 6
            )
        }
    }
}

class DailyBriefingWidgetReceiver : GlanceAppWidgetReceiver() {
    override val glanceAppWidget = DailyBriefingWidget()
}
