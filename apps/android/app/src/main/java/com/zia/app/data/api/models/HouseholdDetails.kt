package com.zia.app.data.api.models

import com.google.gson.JsonElement
import com.google.gson.JsonObject

data class HouseholdAdult(val name: String?, val role: String?)

data class HouseholdChild(val name: String?, val ageYears: Int?, val bedtime: String?)

data class HouseholdDetails(
    val adultCount: Int?,
    val adults: List<HouseholdAdult>,
    val children: List<HouseholdChild>,
    val notes: String?,
    val allergies: List<String>,
    val dietStyle: String?,
    val avoidIngredients: List<String>,
    val preferredCuisines: List<String>,
    val weekdayBedtime: String?,
    val weekendBedtime: String?
)

fun ProfileResponse.householdDetails(): HouseholdDetails {
    val adultValue = household?.get("adults")
    val diet = preferences?.get("diet")?.takeIf { it.isJsonObject }?.asJsonObject
    val bedtime = schedule?.get("bedtime")?.takeIf { it.isJsonObject }?.asJsonObject
    val adults = adultValue.objects().map { HouseholdAdult(it.text("name"), it.text("role")) }
    return HouseholdDetails(
        adultCount = if (adultValue?.isJsonArray == true) adults.size else adultValue.integer(),
        adults = adults,
        children = household?.get("kids").objects().map {
            HouseholdChild(it.text("name"), it.get("age_years").integer() ?: it.get("age").integer(), it.text("bedtime"))
        },
        notes = household.text("notes"),
        allergies = (diet?.get("allergies").strings() + preferences?.get("allergies").strings()).distinctBy { it.lowercase() },
        dietStyle = diet.text("diet_style") ?: preferences.text("diet_style"),
        avoidIngredients = (diet?.get("avoid_ingredients").strings() + preferences?.get("avoid_ingredients").strings()).distinctBy { it.lowercase() },
        preferredCuisines = (diet?.get("preferred_cuisines") ?: preferences?.get("preferred_cuisines")).strings(),
        weekdayBedtime = bedtime.text("weekday") ?: schedule.text("weekday_bedtime"),
        weekendBedtime = bedtime.text("weekend") ?: schedule.text("weekend_bedtime")
    )
}

private fun JsonObject?.text(key: String): String? = this?.get(key)
    ?.takeIf { it.isJsonPrimitive && it.asJsonPrimitive.isString }
    ?.asString?.takeIf { it.isNotBlank() }

private fun JsonElement?.integer(): Int? = this?.takeIf { it.isJsonPrimitive }
    ?.asString?.toIntOrNull()?.takeIf { it >= 0 }

private fun JsonElement?.objects(): List<JsonObject> =
    if (this?.isJsonArray == true) asJsonArray.filter { it.isJsonObject }.map { it.asJsonObject } else emptyList()

private fun JsonElement?.strings(): List<String> = when {
    this?.isJsonArray == true -> asJsonArray
        .filter { it.isJsonPrimitive && it.asJsonPrimitive.isString }
        .map { it.asString }.filter { it.isNotBlank() }
    this?.isJsonPrimitive == true && asJsonPrimitive.isString -> listOf(asString).filter { it.isNotBlank() }
    else -> emptyList()
}
