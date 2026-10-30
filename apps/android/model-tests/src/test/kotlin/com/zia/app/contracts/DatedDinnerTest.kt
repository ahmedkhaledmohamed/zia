package com.zia.app.contracts

import com.google.gson.JsonObject
import com.zia.app.data.api.models.*
import com.zia.widgets.model.DatedDinnerCalendar
import org.junit.Assert.*
import org.junit.Test
import java.time.Instant
import java.time.LocalDate

class DatedDinnerTest {
    private fun week(): MealWeekSnapshot {
        val fixture = requireNotNull(javaClass.getResource("/meal_week_contract.json")).readText()
        val json = apiGson().fromJson(fixture, JsonObject::class.java)
        return apiGson().fromJson(json.get("saved_week"), MealWeekSnapshot::class.java)
    }

    private fun shifted(value: MealWeekSnapshot, start: String) = value.copy(startsOn = start,
        mealDates = value.mealDates.map { it.copy(date = LocalDate.parse(start).plusDays((it.day - 1).toLong()).toString()) })

    @Test fun householdMidnightAndBlankDaysNeverReuseAnOldDinner() {
        val calendar = datedDinnerCalendar(1, "America/Toronto", listOf(week()))
        assertEquals("Rice dinner", calendar.dinner(Instant.parse("2026-10-27T03:59:59Z"), 1)?.title)
        assertNull(calendar.dinner(Instant.parse("2026-10-27T04:00:00Z"), 1))
        assertEquals("Salt example", calendar.dinner(Instant.parse("2026-10-28T20:00:00Z"), 1)?.title)
        assertNull(calendar.dinner(Instant.parse("2026-11-28T20:00:00Z"), 1))
    }

    @Test fun viewingFutureWeekDoesNotTurnItsFirstDinnerIntoTonight() {
        val future = shifted(week(), "2026-11-02")
        val calendar = datedDinnerCalendar(1, "America/Toronto", listOf(future))
        assertNull(calendar.dinner(Instant.parse("2026-10-29T20:00:00Z"), 1))
        assertEquals("Rice dinner", calendar.dinner(Instant.parse("2026-11-02T20:00:00Z"), 1)?.title)
    }

    @Test fun latestCoveringPeriodWinsIncludingItsUnassignedDates() {
        val current = week()
        val overlap = shifted(current, "2026-10-27").copy(artifact = current.artifact.copy(id = 25))
        val calendar = datedDinnerCalendar(1, "America/Toronto", listOf(current, overlap))
        assertNull(calendar.dinner(Instant.parse("2026-10-28T20:00:00Z"), 1))
        assertEquals(25, calendar.dinner(Instant.parse("2026-10-27T20:00:00Z"), 1)?.artifactId)
    }

    @Test fun newerRevisionWinsIndependentOfResponseOrder() {
        val old = week()
        val newer = old.copy(revision = 2, artifact = old.artifact.copy(id = 26))
        for (snapshots in listOf(listOf(old, newer), listOf(newer, old))) {
            assertEquals(26, datedDinnerCalendar(1, "America/Toronto", snapshots)
                .dinner(Instant.parse("2026-10-26T20:00:00Z"), 1)?.artifactId)
        }
    }

    @Test fun malformedMappingsCannotPopulateWidgetAndCacheCannotCrossAccounts() {
        val value = week()
        val malformed = value.copy(mealDates = value.mealDates.map { it.copy(date = "2026-10-26") })
        assertTrue(datedDinnerCalendar(1, "America/Toronto", listOf(malformed)).entries.isEmpty())
        assertNull(datedDinnerCalendar(1, "America/Toronto", listOf(value))
            .dinner(Instant.parse("2026-10-26T20:00:00Z"), 2))
    }

    @Test fun authorizedSharedWeekCreatedByAnotherMemberBelongsToViewerCache() {
        val shared = week().copy(artifact = week().artifact.copy(userId = 37))
        val calendar = datedDinnerCalendar(1, "America/Toronto", listOf(shared))
        assertEquals(1, calendar.ownerId)
        assertEquals("Rice dinner", calendar.dinner(Instant.parse("2026-10-26T20:00:00Z"), 1)?.title)
        assertNull(calendar.dinner(Instant.parse("2026-10-26T20:00:00Z"), 37))
    }

    @Test fun invalidTimezoneOrCacheDateFailsClosedAndDstUsesHouseholdDate() {
        val base = datedDinnerCalendar(1, "America/Toronto", listOf(shifted(week(), "2026-11-01")))
        assertEquals("Rice dinner", base.dinner(Instant.parse("2026-11-01T05:30:00Z"), 1)?.title)
        assertEquals("Rice dinner", base.dinner(Instant.parse("2026-11-01T06:30:00Z"), 1)?.title)
        assertNull(base.copy(timezone = "invalid/zone").dinner(Instant.now(), 1))
        assertNull(DatedDinnerCalendar(1, "America/Toronto", listOf(base.entries.first().copy(date = "2026-02-30")))
            .dinner(Instant.now(), 1))
    }

    @Test fun remindersUseOnlyFutureAssignedDatesAndIncludeWeekendDinners() {
        val calendar = datedDinnerCalendar(1, "America/Toronto", listOf(shifted(week(), "2026-10-31")))
        val result = calendar.reminders(16, 30, Instant.parse("2026-10-31T19:00:00Z"), 1)
        assertEquals(listOf("2026-10-31", "2026-11-02"), result.map { it.first.date })
        assertEquals(Instant.parse("2026-10-31T20:30:00Z"), result.first().second)
        assertEquals(Instant.parse("2026-11-02T21:30:00Z"), result.last().second)
        assertEquals(1, calendar.reminders(16, 30, result.first().second, 1).size)
    }

    @Test fun reminderGapUsesFirstValidMinuteAndRepeatedHourUsesFirstOccurrence() {
        val spring = datedDinnerCalendar(1, "America/Toronto", listOf(shifted(week(), "2026-03-08")))
        assertEquals(Instant.parse("2026-03-08T07:00:00Z"),
            spring.reminders(2, 30, Instant.parse("2026-03-08T00:00:00Z"), 1).first().second)
        val fall = datedDinnerCalendar(1, "America/Toronto", listOf(shifted(week(), "2026-11-01")))
        assertEquals(Instant.parse("2026-11-01T05:30:00Z"),
            fall.reminders(1, 30, Instant.parse("2026-11-01T00:00:00Z"), 1).first().second)
    }

    @Test fun invalidReminderTimeTimezoneAndOwnerCannotSchedule() {
        val calendar = datedDinnerCalendar(1, "America/Toronto", listOf(week()))
        for ((hour, minute) in listOf(-1 to 30, 24 to 0, 16 to 60)) {
            assertTrue(calendar.reminders(hour, minute, Instant.EPOCH, 1).isEmpty())
        }
        assertTrue(calendar.reminders(16, 30, Instant.EPOCH, 2).isEmpty())
        assertTrue(calendar.copy(timezone = "invalid").reminders(16, 30, Instant.EPOCH, 1).isEmpty())
    }
}
