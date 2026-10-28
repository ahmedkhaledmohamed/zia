package com.zia.widgets

import android.content.Context
import androidx.compose.runtime.Composable
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.glance.*
import androidx.glance.action.actionStartActivity
import androidx.glance.appwidget.GlanceAppWidget
import androidx.glance.appwidget.GlanceAppWidgetReceiver
import androidx.glance.appwidget.provideContent
import androidx.glance.layout.*
import androidx.glance.text.FontWeight
import androidx.glance.text.Text
import androidx.glance.text.TextStyle
import androidx.glance.unit.ColorProvider

class TodaysDinnerWidget : GlanceAppWidget() {

    override suspend fun provideGlance(context: Context, id: GlanceId) {
        val prefs = context.getSharedPreferences("zia_widget_data", Context.MODE_PRIVATE)
        val dinner = prefs.getString("widget_dinner_title", null)
        val description = prefs.getString("widget_dinner_description", null)

        provideContent {
            WidgetContent(dinner, description)
        }
    }

    @Composable
    private fun WidgetContent(dinner: String?, description: String?) {
        Column(
            modifier = GlanceModifier
                .fillMaxSize()
                .padding(16.dp)
                .background(GlanceTheme.colors.surface),
            verticalAlignment = Alignment.Top
        ) {
            Text(
                text = "🍽️ Tonight's Dinner",
                style = TextStyle(fontSize = 14.sp, fontWeight = FontWeight.Bold)
            )
            Spacer(modifier = GlanceModifier.height(8.dp))
            Text(
                text = dinner ?: "No meal planned",
                style = TextStyle(fontSize = 16.sp, fontWeight = FontWeight.Medium)
            )
            if (description != null) {
                Spacer(modifier = GlanceModifier.height(4.dp))
                Text(
                    text = description,
                    style = TextStyle(fontSize = 12.sp),
                    maxLines = 2
                )
            }
        }
    }
}

class TodaysDinnerWidgetReceiver : GlanceAppWidgetReceiver() {
    override val glanceAppWidget = TodaysDinnerWidget()
}
