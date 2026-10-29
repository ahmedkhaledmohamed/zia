package com.zia.app

import android.app.Notification
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.ContextWrapper
import android.content.Intent
import android.content.SharedPreferences
import android.net.Uri
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.zia.app.service.DinnerReminderReceiver
import com.zia.app.service.DinnerReminderScheduler
import com.zia.app.service.DinnerReminderRestoreReceiver
import com.zia.app.service.NotificationScheduler
import com.zia.widgets.DinnerWidgetStore
import com.zia.widgets.model.DatedDinnerCalendar
import com.zia.widgets.model.DatedDinnerEntry
import java.time.Instant
import java.time.LocalDate
import java.time.ZoneId
import org.junit.After
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class DinnerReminderTest {
    private val target = InstrumentationRegistry.getInstrumentation().targetContext
    private val context = object : ContextWrapper(target) {
        override fun getSharedPreferences(name: String?, mode: Int): SharedPreferences =
            target.getSharedPreferences("dinner_reminder_acceptance_$name", mode)
    }
    private val prefs get() = context.getSharedPreferences("zia_dinner_reminders", 0)
    private val scheduler = DinnerReminderScheduler(context)
    private val today = LocalDate.now(ZoneId.of("America/Toronto"))

    @Before fun prepare() {
        context.getSharedPreferences("zia_widget_data", 0).edit().clear().commit()
        prefs.edit().clear().commit()
        NotificationScheduler(context).createChannels()
        DinnerWidgetStore.bind(context, 1)
    }

    @After fun cleanup() {
        DinnerWidgetStore.bind(context, null)
        scheduler.refresh()
        context.getSharedPreferences("zia_widget_data", 0).edit().clear().commit()
        prefs.edit().clear().commit()
    }

    private fun seed(title: String = "Assigned dinner", id: Int = 24) {
        val calendar = DatedDinnerCalendar(1, "America/Toronto", listOf(
            DatedDinnerEntry(today.plusDays(1).toString(), title, 4, id),
            DatedDinnerEntry(today.plusDays(3).toString(), "Another dinner", 2, id)))
        assertTrue(DinnerWidgetStore.store(context, requireNotNull(DinnerWidgetStore.account(context)), calendar))
    }

    private fun delivery(): Intent {
        val account = requireNotNull(DinnerWidgetStore.account(context))
        val calendar = requireNotNull(DinnerWidgetStore.read(context)).second
        val (entry, fire) = calendar.reminders(16, 30, Instant.now(), 1).first()
        val revision = prefs.getString("revision", null)
        return Intent(context, DinnerReminderReceiver::class.java).apply {
            data = Uri.parse("zia-dinner://alarm/$revision/${entry.date}")
            putExtra("revision", revision); putExtra("account", account.generation)
            putExtra("date", entry.date); putExtra("artifact", entry.artifactId)
            putExtra("fire", fire.toEpochMilli())
        }
    }

    @Test fun optInCreatesOnlyAssignedOneOffRequestsAndDisablingCancelsThem() {
        seed()
        scheduler.refresh()
        assertFalse(scheduler.state.value.enabled)
        assertTrue(prefs.getStringSet("alarms", emptySet()).orEmpty().isEmpty())
        scheduler.configure(true, 16, 30)
        assertEquals(2, scheduler.state.value.count)
        val identities = prefs.getStringSet("alarms", emptySet()).orEmpty().toSet()
        assertEquals(2, identities.size)
        identities.forEach { uri ->
            assertNotNull(PendingIntent.getBroadcast(context, 0,
                Intent(context, DinnerReminderReceiver::class.java).setData(Uri.parse(uri)),
                PendingIntent.FLAG_NO_CREATE or PendingIntent.FLAG_IMMUTABLE))
        }
        val restored = DinnerReminderScheduler(context)
        restored.refresh()
        assertTrue(restored.state.value.enabled)
        assertEquals(2, restored.state.value.count)
        assertEquals("America/Toronto", restored.state.value.timezone)
        assertEquals(2, prefs.getStringSet("alarms", emptySet()).orEmpty().size)
        val restoredIdentities = prefs.getStringSet("alarms", emptySet()).orEmpty().toSet()
        scheduler.configure(false, 16, 30)
        assertEquals(0, scheduler.state.value.count)
        (identities + restoredIdentities).forEach { uri ->
            assertNull(PendingIntent.getBroadcast(context, 0,
                Intent(context, DinnerReminderReceiver::class.java).setData(Uri.parse(uri)),
                PendingIntent.FLAG_NO_CREATE or PendingIntent.FLAG_IMMUTABLE))
        }
    }

    @Test fun revisionAndAccountChangesRejectQueuedOldMealsAndClearOptIn() {
        seed()
        scheduler.configure(true, 16, 30)
        val old = delivery()
        seed("Revised dinner", 25)
        scheduler.refresh()
        val fire = Instant.ofEpochMilli(old.getLongExtra("fire", 0))
        assertFalse(scheduler.deliver(old, fire))
        val revised = delivery()
        val oldAccount = requireNotNull(DinnerWidgetStore.account(context))
        DinnerWidgetStore.bind(context, null)
        scheduler.refresh()
        DinnerWidgetStore.bind(context, 1)
        scheduler.refresh()
        assertFalse(scheduler.state.value.enabled)
        scheduler.configure(true, 16, 30, oldAccount)
        assertFalse(scheduler.state.value.enabled)
        assertFalse(scheduler.deliver(revised, fire))
        assertTrue(prefs.getStringSet("alarms", emptySet()).orEmpty().isEmpty())
    }

    @Test fun deliveryUsesActualDinnerAndSuppressesDuplicateEarlyOrWrongDayAlarms() {
        seed()
        scheduler.configure(true, 16, 30)
        val intent = delivery()
        val fire = Instant.ofEpochMilli(intent.getLongExtra("fire", 0))
        assertFalse(scheduler.deliver(intent, fire.minusSeconds(1)))
        assertFalse(scheduler.deliver(intent, fire.plusSeconds(86400)))
        assertTrue(scheduler.deliver(intent, fire))
        assertFalse(scheduler.deliver(intent, fire))
        val manager = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        val posted = manager.activeNotifications.single { it.id == DinnerReminderScheduler.NOTIFICATION_ID }.notification
        assertEquals("Assigned dinner · 4 servings", posted.extras.getCharSequence(Notification.EXTRA_TEXT).toString())
        assertNotNull(posted.contentIntent)
        scheduler.configure(false, 16, 30)
        // NotificationManager cancellation is dispatched to another process; allow its acknowledgment.
        val deadline = android.os.SystemClock.uptimeMillis() + 3000
        while (manager.activeNotifications.any { it.id == DinnerReminderScheduler.NOTIFICATION_ID } &&
            android.os.SystemClock.uptimeMillis() < deadline) Thread.sleep(25)
        assertTrue(manager.activeNotifications.none { it.id == DinnerReminderScheduler.NOTIFICATION_ID })
    }

    @Test fun restoreReceiverAcceptsOnlyExpectedSystemActions() {
        seed()
        scheduler.configure(true, 16, 30)
        val revision = prefs.getString("revision", null)
        val receiver = DinnerReminderRestoreReceiver()
        receiver.onReceive(context, Intent("synthetic.unrelated.action"))
        assertEquals(revision, prefs.getString("revision", null))
        receiver.onReceive(context, Intent(Intent.ACTION_TIMEZONE_CHANGED))
        assertNotEquals(revision, prefs.getString("revision", null))
        assertEquals(2, prefs.getStringSet("alarms", emptySet()).orEmpty().size)
    }
}
