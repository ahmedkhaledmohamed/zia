package com.zia.widgets.model

import java.time.Instant
import java.time.LocalDate
import java.time.ZoneId

data class DatedDinnerEntry(val date: String, val title: String, val servings: Int, val artifactId: Int)

// No authentication material belongs in this projection.
data class DatedDinnerCalendar(val ownerId: Int, val timezone: String, val entries: List<DatedDinnerEntry>) {
    fun dinner(at: Instant, owner: Int): DatedDinnerEntry? = runCatching {
        if (owner != ownerId) return null
        val today = at.atZone(ZoneId.of(timezone)).toLocalDate()
        entries.singleOrNull { LocalDate.parse(it.date) == today }
    }.getOrNull()
}
