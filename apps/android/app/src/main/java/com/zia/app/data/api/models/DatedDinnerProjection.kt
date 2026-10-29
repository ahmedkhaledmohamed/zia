package com.zia.app.data.api.models

import com.zia.widgets.model.DatedDinnerCalendar
import com.zia.widgets.model.DatedDinnerEntry
import java.time.LocalDate
import java.time.ZoneId

fun datedDinnerCalendar(owner: Int, timezone: String, snapshots: List<MealWeekSnapshot>): DatedDinnerCalendar {
    // Inputs come from the authenticated household-scoped API. Artifact creators can be other members;
    // owner binds the local cache to the viewer, and the store's generation guards account changes.
    ZoneId.of(timezone)
    val valid = snapshots.filter { snapshot -> runCatching {
        require(owner > 0 && snapshot.artifact.id > 0 && snapshot.revision > 0)
        val start = LocalDate.parse(snapshot.startsOn)
        ZoneId.of(snapshot.timezone)
        val plan = requireNotNull(snapshot.artifact.payload.structuredMealPlan())
        require(snapshot.mealDates.size == plan.meals.size && snapshot.mealDates.size in 1..7)
        require(snapshot.mealDates.map { it.day }.toSet() == plan.meals.map { it.day }.toSet())
        require(snapshot.mealDates.map { it.day }.distinct().size == snapshot.mealDates.size)
        require(snapshot.mealDates.all { it.day in 1..7 && LocalDate.parse(it.date) == start.plusDays((it.day - 1).toLong()) })
    }.isSuccess }
    val dates = valid.flatMap { snapshot -> (0L..6L).map { LocalDate.parse(snapshot.startsOn).plusDays(it) } }.distinct().sorted()
    val order = compareBy<MealWeekSnapshot> { it.startsOn }.thenBy { it.revision }.thenBy { it.artifact.id }
    val entries = dates.mapNotNull { date ->
        val latest = valid.filter { date >= LocalDate.parse(it.startsOn) && date <= LocalDate.parse(it.startsOn).plusDays(6) }
            .maxWithOrNull(order) ?: return@mapNotNull null
        // A blank in an overlapping period takes precedence over an older assigned dinner.
        latest.mealOn(date.toString())?.let { DatedDinnerEntry(date.toString(), it.title, it.servings, latest.artifact.id) }
    }
    return DatedDinnerCalendar(owner, timezone, entries)
}
