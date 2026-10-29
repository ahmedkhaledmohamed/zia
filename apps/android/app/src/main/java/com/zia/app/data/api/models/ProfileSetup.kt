package com.zia.app.data.api.models

import com.google.gson.JsonArray
import com.google.gson.JsonObject

data class SetupChild(
    val name: String = "",
    val age: Int? = null,
    val original: JsonObject = JsonObject()
)

fun ProfileResponse.setupPatch(
    adultCount: Int,
    children: List<SetupChild>,
    allergies: List<String>? = null,
    weekdayBedtime: String? = null,
    weekendBedtime: String? = null,
    avoidIngredients: List<String>? = null
): ProfilePatch {
    require(adultCount in 0..24 && adultCount + children.size in 1..24)
    require(children.all { it.age != null && it.age in 0..120 })
    val members = household?.deepCopy() ?: JsonObject()
    val existingAdults = members.get("adults")?.takeIf { it.isJsonArray }?.asJsonArray
    require(existingAdults == null || existingAdults.all { it.isJsonObject })
    val existingKids = members.get("kids")
    require(existingKids == null || existingKids.isJsonNull ||
        (existingKids.isJsonArray && existingKids.asJsonArray.all { it.isJsonObject }))
    members.add("adults", JsonArray().apply {
        repeat(adultCount) { index ->
            add(existingAdults?.takeIf { index < it.size() }?.get(index)?.deepCopy() ?: JsonObject())
        }
    })
    members.add("kids", JsonArray().apply {
        children.forEach { child ->
            add(child.original.deepCopy().apply {
                addProperty("name", child.name.trim())
                addProperty("age_years", child.age)
                remove("age")
            })
        }
    })
    require(avoidIngredients == null || allergies != null)
    val prefs = preferences?.deepCopy() ?: JsonObject()
    if (allergies != null) {
        val originalDiet = prefs.get("diet")
        require(originalDiet == null || originalDiet.isJsonNull || originalDiet.isJsonObject)
        val originalAllergies = listOf(prefs.get("allergies"), originalDiet?.takeIf { it.isJsonObject }?.asJsonObject?.get("allergies"))
        val reviewedValues = originalAllergies + if (avoidIngredients != null) listOf(
            prefs.get("avoid_ingredients"), originalDiet?.takeIf { it.isJsonObject }?.asJsonObject?.get("avoid_ingredients")
        ) else emptyList()
        require(reviewedValues.all { value ->
            value == null || value.isJsonNull ||
                (value.isJsonPrimitive && value.asJsonPrimitive.isString) ||
                (value.isJsonArray && value.asJsonArray.all { it.isJsonPrimitive && it.asJsonPrimitive.isString })
        })
        val diet = prefs.get("diet")?.takeIf { it.isJsonObject }?.asJsonObject?.deepCopy() ?: JsonObject()
        for (key in listOf("avoid_ingredients", "preferred_cuisines", "diet_style")) {
            if (!diet.has(key) && prefs.has(key)) diet.add(key, prefs.get(key).deepCopy())
        }
        if (avoidIngredients != null) {
            diet.add("avoid_ingredients", JsonArray().apply { avoidIngredients.forEach { add(it) } })
            prefs.add("avoid_ingredients", JsonArray())
        }
        diet.add("allergies", JsonArray().apply { allergies.forEach { add(it) } })
        prefs.add("diet", diet)
        // The backend merges preferences shallowly; clear the superseded alias explicitly.
        prefs.add("allergies", JsonArray())
    }
    prefs.addProperty("onboarding_completed", true)
    prefs.addProperty("onboarding_version", 2)
    require((weekdayBedtime == null) == (weekendBedtime == null))
    val times = if (weekdayBedtime != null && weekendBedtime != null) {
        val times = schedule?.deepCopy() ?: JsonObject()
        val bedtime = times.get("bedtime")?.takeIf { it.isJsonObject }?.asJsonObject?.deepCopy() ?: JsonObject()
        bedtime.addProperty("weekday", weekdayBedtime)
        bedtime.addProperty("weekend", weekendBedtime)
        times.add("bedtime", bedtime)
        // Keep already-distributed Android readers consistent during the transition.
        times.addProperty("weekday_bedtime", weekdayBedtime)
        times.addProperty("weekend_bedtime", weekendBedtime)
        times
    } else null

    return ProfilePatch(household = members, preferences = prefs, schedule = times)
}


enum class SetupStage { Choice, Household, Exclusions, Bedtime }

fun setupStages(choice: String?): List<SetupStage> = when (choice) {
    "routines" -> listOf(SetupStage.Choice, SetupStage.Household, SetupStage.Bedtime)
    "chores" -> listOf(SetupStage.Choice, SetupStage.Household)
    else -> listOf(SetupStage.Choice, SetupStage.Household, SetupStage.Exclusions)
}
