package com.zia.widgets

import android.content.Context
import android.content.Intent
import android.net.Uri
import java.time.Instant
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.glance.*
import androidx.glance.appwidget.action.actionStartActivity
import androidx.glance.action.clickable
import androidx.glance.appwidget.GlanceAppWidget
import androidx.glance.appwidget.GlanceAppWidgetReceiver
import androidx.glance.appwidget.provideContent
import androidx.glance.layout.*
import androidx.glance.text.FontWeight
import androidx.glance.text.Text
import androidx.glance.text.TextStyle

class TodaysDinnerWidget : GlanceAppWidget() {

    override suspend fun provideGlance(context: Context, id: GlanceId) {
        val openToday = Intent(Intent.ACTION_VIEW, Uri.parse("zia://home")).apply {
            setClassName(context.packageName, "com.zia.app.MainActivity")
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP
        }

        provideContent {
            val cached by remember { DinnerWidgetStore.observe(context) }.collectAsState(initial = DinnerWidgetStore.read(context))
            val dinner = cached?.let { it.second.dinner(Instant.now(), it.first.owner) }
            WidgetContent(dinner?.title, dinner?.let { "${it.servings} servings • ${it.date}" }, openToday)
        }
    }

    @Composable
    private fun WidgetContent(dinner: String?, description: String?, openToday: Intent) {
        Column(
            modifier = GlanceModifier
                .fillMaxSize()
                .padding(16.dp)
                .background(GlanceTheme.colors.surface)
                .clickable(actionStartActivity(openToday)),
            verticalAlignment = Alignment.Top
        ) {
            Text(
                text = "Saved dinner",
                style = TextStyle(fontSize = 14.sp, fontWeight = FontWeight.Bold)
            )
            Spacer(modifier = GlanceModifier.height(8.dp))
            Text(
                text = dinner ?: "No dinner assigned today",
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
