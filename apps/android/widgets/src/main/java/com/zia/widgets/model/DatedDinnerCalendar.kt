package com.zia.widgets.model

import java.time.Instant
import java.time.LocalDate
import java.time.ZoneId
import java.time.LocalTime
import java.time.ZonedDateTime

data class DatedDinnerEntry(val date: String, val title: String, val servings: Int, val artifactId: Int)

// No authentication material belongs in this projection.
data class DatedDinnerCalendar(val ownerId: Int, val timezone: String, val entries: List<DatedDinnerEntry>) {
    fun dinner(at: Instant, owner: Int): DatedDinnerEntry? = runCatching {
        if (owner != ownerId) return null
        val today = at.atZone(ZoneId.of(timezone)).toLocalDate()
        entries.singleOrNull { LocalDate.parse(it.date) == today }
    }.getOrNull()

    fun reminders(hour: Int, minute: Int, after: Instant, owner: Int): List<Pair<DatedDinnerEntry, Instant>> = runCatching {
        if (owner != ownerId) return emptyList()
        val zone = ZoneId.of(timezone)
        val time = LocalTime.of(hour, minute)
        entries.mapNotNull { entry ->
            val local = LocalDate.parse(entry.date).atTime(time)
            val offsets = zone.rules.getValidOffsets(local)
            // Match iOS: first valid time after a spring gap; first occurrence in a repeated hour.
            val fire = if (offsets.isEmpty()) zone.rules.getTransition(local).dateTimeAfter.atZone(zone)
                else ZonedDateTime.ofLocal(local, zone, offsets.first())
            if (fire.toLocalDate().toString() != entry.date || fire.toInstant() <= after) null
            else entry to fire.toInstant()
        }.sortedBy { it.second }
    }.getOrDefault(emptyList())
}
