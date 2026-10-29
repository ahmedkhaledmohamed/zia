package com.zia.app.service

import android.Manifest
import android.app.AlarmManager
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import com.zia.app.MainActivity
import com.zia.widgets.DinnerWidgetStore
import dagger.hilt.android.qualifiers.ApplicationContext
import java.time.Instant
import java.util.UUID
import javax.inject.Inject
import javax.inject.Singleton
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow

data class DinnerReminderState(
    val enabled: Boolean = false,
    val hour: Int = 16,
    val minute: Int = 30,
    val count: Int = 0,
    val problem: String? = null,
    val timezone: String? = null
)

@Singleton
class DinnerReminderScheduler @Inject constructor(@ApplicationContext private val context: Context) {
    private val prefs = context.getSharedPreferences("zia_dinner_reminders", Context.MODE_PRIVATE)
    private val alarms = context.getSystemService(Context.ALARM_SERVICE) as AlarmManager
    private val notifications = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
    private val _state = MutableStateFlow(DinnerReminderState())
    val state = _state.asStateFlow()

    fun refresh() = synchronized(lock) { reconcile() }

    fun configure(enabled: Boolean, hour: Int, minute: Int,
        account: DinnerWidgetStore.Account? = DinnerWidgetStore.account(context)) = synchronized(lock) {
        if (account == null || DinnerWidgetStore.account(context) != account) return@synchronized
        require(hour in 0..23 && minute in 0..59)
        reconcileAccount()
        prefs.edit().putBoolean("enabled", enabled).putInt("hour", hour).putInt("minute", minute).apply()
        reconcile()
    }

    private fun reconcileAccount(): DinnerWidgetStore.Account? {
        val account = DinnerWidgetStore.account(context)
        if (account == null || prefs.getString("account", null) != account.generation) {
            cancelPending()
            prefs.edit().clear().putString("account", account?.generation).apply()
        }
        return account
    }

    private fun allowed(): Boolean = NotificationManagerCompat.from(context).areNotificationsEnabled() &&
        notifications.getNotificationChannel(NotificationScheduler.CHANNEL_MEALS)?.importance != NotificationManager.IMPORTANCE_NONE &&
        (Build.VERSION.SDK_INT < 33 || ContextCompat.checkSelfPermission(context,
            Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED)

    private fun reconcile() {
        cancelLegacy()
        val account = reconcileAccount()
        cancelPending()
        val enabled = prefs.getBoolean("enabled", false) && account != null
        val hour = prefs.getInt("hour", 16)
        val minute = prefs.getInt("minute", 30)
        val revision = UUID.randomUUID().toString()
        prefs.edit().putString("revision", revision).apply()
        var count = 0
        var problem: String? = null
        if (enabled && !allowed()) problem = "Allow meal notifications in Android settings to receive reminders."
        if (enabled && problem == null) {
            val calendar = DinnerWidgetStore.read(context)?.second
            val dates = calendar?.reminders(hour, minute, Instant.now(), account.owner).orEmpty()
            val identities = mutableSetOf<String>()
            try {
                dates.forEach { (entry, fire) ->
                    val uri = "zia-dinner://alarm/$revision/${entry.date}"
                    val intent = Intent(context, DinnerReminderReceiver::class.java).apply {
                        data = Uri.parse(uri)
                        putExtra("account", account.generation); putExtra("revision", revision)
                        putExtra("date", entry.date); putExtra("artifact", entry.artifactId)
                        putExtra("fire", fire.toEpochMilli())
                    }
                    // Persist identities first so an interrupted scheduling pass can be cleaned up.
                    identities.add(uri)
                    check(prefs.edit().putStringSet("alarms", identities.toSet()).commit())
                    val pending = PendingIntent.getBroadcast(context, 0, intent, PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
                    // Inexact one-off alarms need no exact-alarm permission and never repeat a meal.
                    alarms.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, fire.toEpochMilli(), pending)
                    count++
                }
            } catch (_: RuntimeException) {
                cancelPending()
                count = 0
                problem = "Couldn't schedule dinner reminders. Try turning them on again."
            }
        }
        _state.value = DinnerReminderState(enabled, hour, minute, count, problem,
            DinnerWidgetStore.read(context)?.second?.timezone)
    }

    private fun cancelPending() {
        prefs.getStringSet("alarms", emptySet()).orEmpty().toList().forEach { uri ->
            val intent = Intent(context, DinnerReminderReceiver::class.java).setData(Uri.parse(uri))
            PendingIntent.getBroadcast(context, 0, intent, PendingIntent.FLAG_NO_CREATE or PendingIntent.FLAG_IMMUTABLE)?.let {
                alarms.cancel(it); it.cancel()
            }
        }
        prefs.edit().remove("alarms").remove("revision").apply()
        notifications.cancel(NOTIFICATION_ID)
    }

    private fun cancelLegacy() {
        PendingIntent.getBroadcast(context, 1002, Intent(context, NotificationReceiver::class.java),
            PendingIntent.FLAG_NO_CREATE or PendingIntent.FLAG_IMMUTABLE)?.let { alarms.cancel(it); it.cancel() }
        notifications.cancel(NotificationScheduler.CHANNEL_MEALS.hashCode())
    }

    // Re-read date/account/revision at delivery; queued alarms cannot resurrect old household meals.
    fun deliver(intent: Intent, now: Instant = Instant.now()): Boolean = synchronized(lock) {
        val account = DinnerWidgetStore.account(context) ?: return false
        val revision = prefs.getString("revision", null) ?: return false
        if (!prefs.getBoolean("enabled", false) || prefs.getString("account", null) != account.generation ||
            intent.getStringExtra("account") != account.generation ||
            revision != intent.getStringExtra("revision") ||
            intent.dataString !in prefs.getStringSet("alarms", emptySet()).orEmpty() || !allowed()) return false
        val calendar = DinnerWidgetStore.read(context)?.second ?: return false
        val entry = calendar.dinner(now, account.owner) ?: return false
        if (entry.date != intent.getStringExtra("date") || entry.artifactId != intent.getIntExtra("artifact", -1) ||
            intent.getLongExtra("fire", Long.MAX_VALUE) > now.toEpochMilli()) return false
        val delivered = "${account.generation}/${entry.date}/${intent.getStringExtra("revision")}"
        if (prefs.getString("delivered", null) == delivered) return false
        val tap = Intent(context, MainActivity::class.java).apply {
            data = Uri.parse("zia://home")
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP
        }
        val pending = PendingIntent.getActivity(context, NOTIFICATION_ID, tap,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        notifications.notify(NOTIFICATION_ID, NotificationCompat.Builder(context, NotificationScheduler.CHANNEL_MEALS)
            .setSmallIcon(android.R.drawable.ic_dialog_info).setContentTitle("Assigned dinner")
            .setContentText("${entry.title} · ${entry.servings} servings").setAutoCancel(true).setContentIntent(pending).build())
        prefs.edit().putString("delivered", delivered).apply()
        true
    }

    companion object {
        private val lock = Any()
        const val NOTIFICATION_ID = 2102
    }
}

class DinnerReminderReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) { DinnerReminderScheduler(context).deliver(intent) }
}

class DinnerReminderRestoreReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action in setOf(Intent.ACTION_BOOT_COMPLETED, Intent.ACTION_TIME_CHANGED, Intent.ACTION_TIMEZONE_CHANGED)) {
            DinnerReminderScheduler(context).refresh()
        }
    }
}
