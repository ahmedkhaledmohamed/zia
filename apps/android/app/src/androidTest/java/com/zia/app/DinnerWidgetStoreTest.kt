package com.zia.app

import android.content.Context
import android.content.ContextWrapper
import android.content.SharedPreferences
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.zia.widgets.DinnerWidgetStore
import com.zia.widgets.model.DatedDinnerCalendar
import com.zia.widgets.model.DatedDinnerEntry
import org.junit.After
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import java.time.Instant
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.launch
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.cancelAndJoin
import kotlinx.coroutines.withTimeout
import kotlinx.coroutines.flow.collect

@RunWith(AndroidJUnit4::class)
class DinnerWidgetStoreTest {
    private val target = InstrumentationRegistry.getInstrumentation().targetContext
    // Exercise actual Android preferences without changing a signed-in app's dinner data.
    private val context = object : ContextWrapper(target) {
        override fun getSharedPreferences(name: String?, mode: Int): SharedPreferences =
            target.getSharedPreferences("dated_dinner_acceptance_only", mode)
    }

    @Before fun prepare() { context.getSharedPreferences("", 0).edit().clear().commit() }
    @After fun cleanup() { context.getSharedPreferences("", 0).edit().clear().commit() }

    private fun calendar(owner: Int, title: String = "Assigned dinner") = DatedDinnerCalendar(owner,
        "America/Toronto", listOf(DatedDinnerEntry("2026-10-29", title, 4, 24)))

    @Test fun accountChangeClearsDinnerAndRejectsLateOldRefresh() {
        DinnerWidgetStore.bind(context, 1)
        val first = requireNotNull(DinnerWidgetStore.account(context))
        assertTrue(DinnerWidgetStore.store(context, first, calendar(1)))
        assertEquals("Assigned dinner", DinnerWidgetStore.read(context)?.second
            ?.dinner(Instant.parse("2026-10-29T20:00:00Z"), 1)?.title)
        DinnerWidgetStore.bind(context, 2)
        assertNull(DinnerWidgetStore.read(context))
        assertFalse(DinnerWidgetStore.store(context, first, calendar(1, "Late old dinner")))
        val second = requireNotNull(DinnerWidgetStore.account(context))
        assertFalse(DinnerWidgetStore.store(context, second, calendar(1)))
        assertTrue(DinnerWidgetStore.store(context, second, calendar(2, "New household")))
        assertEquals("New household", DinnerWidgetStore.read(context)?.second?.entries?.single()?.title)
    }

    @Test fun logoutAndReauthenticationOfSameOwnerInvalidatesOldGeneration() {
        DinnerWidgetStore.bind(context, 1)
        val first = requireNotNull(DinnerWidgetStore.account(context))
        assertTrue(DinnerWidgetStore.store(context, first, calendar(1)))
        DinnerWidgetStore.bind(context, null)
        assertNull(DinnerWidgetStore.account(context))
        assertNull(DinnerWidgetStore.read(context))
        DinnerWidgetStore.bind(context, 1)
        assertFalse(DinnerWidgetStore.store(context, first, calendar(1)))
        val fresh = requireNotNull(DinnerWidgetStore.account(context))
        assertNotEquals(first.generation, fresh.generation)
        assertTrue(DinnerWidgetStore.store(context, fresh, calendar(1)))
        DinnerWidgetStore.bind(context, 1)
        assertEquals(fresh, DinnerWidgetStore.account(context))
    }

    @Test fun legacyWholePlanAndCorruptOrOtherOwnerCachesAreNeverShown() {
        val prefs = context.getSharedPreferences("", 0)
        prefs.edit().putString("widget_dinner_title", "Whole next week").commit()
        DinnerWidgetStore.bind(context, 1)
        assertFalse(prefs.contains("widget_dinner_title"))
        assertNull(DinnerWidgetStore.read(context))
        prefs.edit().putString("dated_dinner_calendar_v1", "{invalid").commit()
        assertNull(DinnerWidgetStore.read(context))
        prefs.edit().putString("dated_dinner_calendar_v1",
            """{"ownerId":2,"timezone":"America/Toronto","entries":[]}""").commit()
        assertNull(DinnerWidgetStore.read(context))
    }

    @Test fun activeObserverReceivesRevisionsAndAccountClearWithoutRestart() = runBlocking {
        val events = Channel<Pair<DinnerWidgetStore.Account, DatedDinnerCalendar>?>(Channel.UNLIMITED)
        val observer = launch(Dispatchers.Unconfined) { DinnerWidgetStore.observe(context).collect { events.send(it) } }
        try {
            assertNull(withTimeout(3000) { events.receive() })
            DinnerWidgetStore.bind(context, 1)
            val account = requireNotNull(DinnerWidgetStore.account(context))
            assertTrue(DinnerWidgetStore.store(context, account, calendar(1)))
            assertEquals("Assigned dinner", withTimeout(3000) { events.receive() }?.second?.entries?.single()?.title)
            assertTrue(DinnerWidgetStore.store(context, account, calendar(1, "Revised dinner")))
            assertEquals("Revised dinner", withTimeout(3000) { events.receive() }?.second?.entries?.single()?.title)
            DinnerWidgetStore.bind(context, null)
            assertNull(withTimeout(3000) { events.receive() })
        } finally { observer.cancelAndJoin(); events.close() }
    }
}
