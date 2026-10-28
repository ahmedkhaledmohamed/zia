package com.zia.app.service

import android.Manifest
import android.app.AlarmManager
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import com.zia.app.MainActivity
import com.zia.app.R
import dagger.hilt.android.qualifiers.ApplicationContext
import java.util.Calendar
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class NotificationScheduler @Inject constructor(
    @ApplicationContext private val context: Context
) {
    private val alarmManager = context.getSystemService(Context.ALARM_SERVICE) as AlarmManager

    fun createChannels() {
        val channels = listOf(
            Triple(CHANNEL_BRIEFING, "Daily Briefing", "Morning and evening briefings"),
            Triple(CHANNEL_MEALS, "Meal Reminders", "Dinner prep and meal plan reminders"),
            Triple(CHANNEL_ROUTINES, "Routine Reminders", "Bedtime and morning routine reminders"),
            Triple(CHANNEL_CHORES, "Chore Reminders", "Weekly chore chart reminders"),
            Triple(CHANNEL_GENERAL, "General", "Weekly reviews and streak reminders")
        )

        val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        channels.forEach { (id, name, desc) ->
            val channel = NotificationChannel(id, name, NotificationManager.IMPORTANCE_DEFAULT).apply {
                description = desc
            }
            nm.createNotificationChannel(channel)
        }
    }

    fun scheduleMorningBriefing(hour: Int = 7, minute: Int = 0) {
        scheduleDaily(REQUEST_MORNING_BRIEFING, hour, minute, CHANNEL_BRIEFING, "Good morning!", "Tap to see your daily briefing", "zia://home")
    }

    fun scheduleDinnerReminder(hour: Int = 16, minute: Int = 30) {
        scheduleDaily(REQUEST_DINNER_REMINDER, hour, minute, CHANNEL_MEALS, "Time to prep dinner!", "Check today's meal plan", "zia://meals")
    }

    fun scheduleBedtimeReminder(hour: Int = 19, minute: Int = 30) {
        scheduleDaily(REQUEST_BEDTIME_REMINDER, hour, minute, CHANNEL_ROUTINES, "Bedtime soon", "Start your bedtime routine", "zia://routines")
    }

    fun scheduleChoreReminder(dayOfWeek: Int = Calendar.SATURDAY, hour: Int = 9) {
        scheduleWeekly(REQUEST_CHORE_REMINDER, dayOfWeek, hour, 0, CHANNEL_CHORES, "Chore day!", "Time to check this week's chore chart", "zia://chores")
    }

    fun scheduleWeeklyReview(dayOfWeek: Int = Calendar.SUNDAY, hour: Int = 10) {
        scheduleWeekly(REQUEST_WEEKLY_REVIEW, dayOfWeek, hour, 0, CHANNEL_GENERAL, "Weekly review ready", "See how your family did this week", "zia://review")
    }

    fun cancelAll() {
        listOf(REQUEST_MORNING_BRIEFING, REQUEST_DINNER_REMINDER, REQUEST_BEDTIME_REMINDER, REQUEST_CHORE_REMINDER, REQUEST_WEEKLY_REVIEW).forEach { requestCode ->
            val intent = Intent(context, NotificationReceiver::class.java)
            val pending = PendingIntent.getBroadcast(context, requestCode, intent, PendingIntent.FLAG_NO_CREATE or PendingIntent.FLAG_IMMUTABLE)
            pending?.let { alarmManager.cancel(it) }
        }
    }

    private fun scheduleDaily(requestCode: Int, hour: Int, minute: Int, channel: String, title: String, body: String, deepLink: String) {
        val calendar = Calendar.getInstance().apply {
            set(Calendar.HOUR_OF_DAY, hour)
            set(Calendar.MINUTE, minute)
            set(Calendar.SECOND, 0)
            if (before(Calendar.getInstance())) add(Calendar.DAY_OF_YEAR, 1)
        }

        val intent = Intent(context, NotificationReceiver::class.java).apply {
            putExtra(EXTRA_CHANNEL, channel)
            putExtra(EXTRA_TITLE, title)
            putExtra(EXTRA_BODY, body)
            putExtra(EXTRA_DEEP_LINK, deepLink)
        }
        val pending = PendingIntent.getBroadcast(context, requestCode, intent, PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)

        alarmManager.setRepeating(AlarmManager.RTC_WAKEUP, calendar.timeInMillis, AlarmManager.INTERVAL_DAY, pending)
    }

    private fun scheduleWeekly(requestCode: Int, dayOfWeek: Int, hour: Int, minute: Int, channel: String, title: String, body: String, deepLink: String) {
        val calendar = Calendar.getInstance().apply {
            set(Calendar.DAY_OF_WEEK, dayOfWeek)
            set(Calendar.HOUR_OF_DAY, hour)
            set(Calendar.MINUTE, minute)
            set(Calendar.SECOND, 0)
            if (before(Calendar.getInstance())) add(Calendar.WEEK_OF_YEAR, 1)
        }

        val intent = Intent(context, NotificationReceiver::class.java).apply {
            putExtra(EXTRA_CHANNEL, channel)
            putExtra(EXTRA_TITLE, title)
            putExtra(EXTRA_BODY, body)
            putExtra(EXTRA_DEEP_LINK, deepLink)
        }
        val pending = PendingIntent.getBroadcast(context, requestCode, intent, PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)

        alarmManager.setRepeating(AlarmManager.RTC_WAKEUP, calendar.timeInMillis, 7 * AlarmManager.INTERVAL_DAY, pending)
    }

    companion object {
        const val CHANNEL_BRIEFING = "zia_briefing"
        const val CHANNEL_MEALS = "zia_meals"
        const val CHANNEL_ROUTINES = "zia_routines"
        const val CHANNEL_CHORES = "zia_chores"
        const val CHANNEL_GENERAL = "zia_general"

        const val EXTRA_CHANNEL = "channel"
        const val EXTRA_TITLE = "title"
        const val EXTRA_BODY = "body"
        const val EXTRA_DEEP_LINK = "deep_link"

        private const val REQUEST_MORNING_BRIEFING = 1001
        private const val REQUEST_DINNER_REMINDER = 1002
        private const val REQUEST_BEDTIME_REMINDER = 1003
        private const val REQUEST_CHORE_REMINDER = 1004
        private const val REQUEST_WEEKLY_REVIEW = 1005
    }
}

class NotificationReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val channel = intent.getStringExtra(NotificationScheduler.EXTRA_CHANNEL) ?: return
        val title = intent.getStringExtra(NotificationScheduler.EXTRA_TITLE) ?: return
        val body = intent.getStringExtra(NotificationScheduler.EXTRA_BODY) ?: ""
        val deepLink = intent.getStringExtra(NotificationScheduler.EXTRA_DEEP_LINK)

        val tapIntent = Intent(context, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP
            deepLink?.let { data = android.net.Uri.parse(it) }
        }
        val pending = PendingIntent.getActivity(context, 0, tapIntent, PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
            ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) return

        val notification = NotificationCompat.Builder(context, channel)
            .setSmallIcon(android.R.drawable.ic_dialog_info)
            .setContentTitle(title)
            .setContentText(body)
            .setAutoCancel(true)
            .setContentIntent(pending)
            .build()

        NotificationManagerCompat.from(context).notify(channel.hashCode(), notification)
    }
}
