package com.zia.app.data.api.models

import com.google.gson.JsonArray
import com.google.gson.JsonElement
import com.google.gson.JsonNull
import com.google.gson.JsonObject
import java.time.LocalTime
import java.time.format.DateTimeFormatter
import java.time.format.ResolverStyle
import java.util.Locale
import java.util.UUID

enum class HouseholdContextTask(val title: String) {
    meals("Meal planning details"), routines("Bedtime details"), chores("Household members"), all("Household details");
    val needsFood get() = this == meals || this == all
    val needsBedtime get() = this == routines
}

data class ContextChild(val name: String = "", val age: String = "", val original: JsonObject = JsonObject())

/** A snapshot of what the user actually reviewed, rather than a merge with a later GET. */
data class HouseholdContextDraft(
    val task: HouseholdContextTask,
    val original: ProfileResponse,
    val adultCount: Int,
    val children: List<ContextChild>,
    val notes: String,
    val allergies: List<String>,
    val avoidIngredients: List<String>,
    val weekdayBedtime: String,
    val weekendBedtime: String,
    val exclusionsConfirmed: Boolean = false,
    val reviewBedtime: Boolean = false
) {
    val keptAdultNames get() = adultNames().take(adultCount).filter { it.isNotEmpty() }
    val removedAdultNames get() = adultNames().drop(adultCount).filter { it.isNotEmpty() }
    private fun adultNames(): List<String> = original.household?.get("adults")
        ?.takeIf { it.isJsonArray }?.asJsonArray?.map { it.asJsonObject.get("name")?.takeIf { name -> name.isJsonPrimitive && name.asJsonPrimitive.isString }?.asString.orEmpty() } ?: emptyList()

    fun patch(requestId: String, completeOnboarding: Boolean): ProfilePatch {
        UUID.fromString(requestId)
        val revision = requireNotNull(original.contextRevision).also { require(it.isNotBlank()) }
        require(adultCount in 0..24 && adultCount + children.size in 1..24)
        require(!task.needsFood || exclusionsConfirmed)
        val members = original.household?.deepCopy() ?: JsonObject()
        val existingAdults = members.get("adults")?.takeIf { it.isJsonArray }?.asJsonArray
        if (existingAdults == null) members.addProperty("adults", adultCount)
        else members.add("adults", JsonArray().apply {
            repeat(adultCount) { add(existingAdults.getOrNull(it)?.deepCopy() ?: JsonObject()) }
        })
        members.add("kids", JsonArray().apply {
            children.forEach { child ->
                val age = requireNotNull(child.age.trim().replace(',', '.').toDoubleOrNull())
                require(age.isFinite() && age in 0.0..120.0)
                add(child.original.deepCopy().apply {
                    if (child.name.isNotBlank() || has("name")) addProperty("name", child.name.trim())
                    val old = get("age_years") ?: get("age")
                    if (old == null || old.isJsonNull || old.asDouble != age) {
                        addProperty("age_years", age); remove("age")
                    }
                })
            }
        })
        if (members.has("children")) members.add("children", JsonArray())
        if (notes.isNotEmpty() || members.has("notes")) members.add("notes",
            if (notes.isEmpty()) JsonNull.INSTANCE else com.google.gson.JsonPrimitive(notes))
        val prefs = JsonObject()
        val reviews = mutableListOf<String>()
        if (task.needsFood) {
            val diet = contextObject(original.preferences?.get("diet")).deepCopy()
            for (key in listOf("preferred_cuisines", "diet_style")) {
                if (!diet.has(key)) original.preferences?.get(key)?.let { diet.add(key, it.deepCopy()) }
            }
            diet.add("allergies", contextArray(allergies))
            diet.add("avoid_ingredients", contextArray(avoidIngredients))
            prefs.add("diet", diet)
            prefs.add("allergies", JsonArray()); prefs.add("avoid_ingredients", JsonArray())
            reviews += "meals"
        }
        if (completeOnboarding) {
            prefs.addProperty("onboarding_completed", true); prefs.addProperty("onboarding_version", 3)
        }
        val times = if (task.needsBedtime || (task == HouseholdContextTask.all && reviewBedtime)) {
            require(validContextTime(weekdayBedtime) && validContextTime(weekendBedtime))
            val bedtime = contextObject(original.schedule?.get("bedtime")).deepCopy().apply {
                addProperty("weekday", weekdayBedtime.trim()); addProperty("weekend", weekendBedtime.trim())
            }
            reviews += "routines"
            JsonObject().apply {
                add("bedtime", bedtime); addProperty("weekday_bedtime", weekdayBedtime.trim())
                addProperty("weekend_bedtime", weekendBedtime.trim())
            }
        } else null
        return ProfilePatch(household = members, preferences = prefs.takeIf { it.size() > 0 }, schedule = times,
            expectedContextRevision = revision, requestId = requestId, reviewContext = reviews)
    }

    companion object {
        fun from(profile: ProfileResponse, task: HouseholdContextTask): HouseholdContextDraft {
            val source = profile.copy(household = profile.household?.deepCopy(), preferences = profile.preferences?.deepCopy(),
                schedule = profile.schedule?.deepCopy())
            val members = source.household
            val adults = members?.get("adults")
            val count = when {
                adults == null || adults.isJsonNull -> if (members == null) 1 else 0
                adults.isJsonArray -> { require(adults.asJsonArray.all { it.isJsonObject }); adults.asJsonArray.size() }
                else -> {
                    require(adults.isJsonPrimitive && adults.asJsonPrimitive.isNumber)
                    val number = adults.asDouble; require(number.isFinite() && number % 1 == 0.0 && number in 0.0..24.0)
                    number.toInt()
                }
            }
            require(count in 0..24)
            val kids = members?.get("kids") ?: members?.get("children")
            require(kids == null || kids.isJsonNull || (kids.isJsonArray && kids.asJsonArray.all { it.isJsonObject }))
            val children = kids?.takeIf { it.isJsonArray }?.asJsonArray?.map {
                val child = it.asJsonObject; val age = child.get("age_years") ?: child.get("age")
                require(age == null || age.isJsonNull || (age.isJsonPrimitive && age.asJsonPrimitive.isNumber &&
                    age.asDouble.isFinite() && age.asDouble in 0.0..120.0))
                ContextChild(contextText(child.get("name")), age?.takeUnless { it.isJsonNull }?.asString.orEmpty(), child.deepCopy())
            } ?: emptyList()
            val diet = if (task.needsFood) contextObject(source.preferences?.get("diet")) else JsonObject()
            val bedtime = if (task.needsBedtime) contextObject(source.schedule?.get("bedtime"))
                else source.schedule?.get("bedtime")?.takeIf { it.isJsonObject }?.asJsonObject ?: JsonObject()
            return HouseholdContextDraft(task, source, count, children, contextText(members?.get("notes")),
                if (task.needsFood) contextStrings(diet.get("allergies"), source.preferences?.get("allergies")) else emptyList(),
                if (task.needsFood) contextStrings(diet.get("avoid_ingredients"), source.preferences?.get("avoid_ingredients")) else emptyList(),
                contextBedtime(bedtime.get("weekday") ?: source.schedule?.get("weekday_bedtime"), task),
                contextBedtime(bedtime.get("weekend") ?: source.schedule?.get("weekend_bedtime"), task))
        }
    }
}

data class PendingHouseholdContextSave(val task: HouseholdContextTask, val request: ProfilePatch) {
    companion object {
        fun decode(json: String): PendingHouseholdContextSave {
            val gson = apiGson()
            val value = com.google.gson.JsonParser.parseString(json).asJsonObject
            val patch = value.getAsJsonObject("request")
            // Gson's JsonObject field adapter rejects explicit nulls. Omit only absent
            // top-level patch values; keep nested nulls that deliberately clear notes.
            patch.entrySet().filter { it.value.isJsonNull }.map { it.key }.forEach(patch::remove)
            return requireNotNull(gson.fromJson(value, PendingHouseholdContextSave::class.java)).also {
                UUID.fromString(requireNotNull(it.request.requestId))
                require(!it.request.expectedContextRevision.isNullOrBlank())
                requireNotNull(it.task)
            }
        }
    }
}

private fun JsonArray.getOrNull(index: Int): JsonElement? = if (index < size()) get(index) else null
private fun contextObject(value: JsonElement?): JsonObject {
    require(value == null || value.isJsonNull || value.isJsonObject)
    return value?.takeIf { it.isJsonObject }?.asJsonObject ?: JsonObject()
}
private fun contextText(value: JsonElement?): String {
    require(value == null || value.isJsonNull || (value.isJsonPrimitive && value.asJsonPrimitive.isString))
    return value?.takeUnless { it.isJsonNull }?.asString.orEmpty()
}
private fun contextStrings(vararg values: JsonElement?): List<String> = values.flatMap { value ->
    when {
        value == null || value.isJsonNull -> emptyList()
        value.isJsonArray -> value.asJsonArray.map { item ->
            require(item.isJsonPrimitive && item.asJsonPrimitive.isString); item.asString
        }
        else -> { require(value.isJsonPrimitive && value.asJsonPrimitive.isString); listOf(value.asString) }
    }
}.map(String::trim).filter(String::isNotEmpty).distinctBy { it.lowercase(Locale.ROOT) }
private fun contextArray(values: List<String>) = JsonArray().apply { values.forEach { add(it) } }
private fun validContextTime(value: String): Boolean = listOf("HH:mm", "h:mm a").any {
    runCatching { LocalTime.parse(value.trim().uppercase(Locale.US),
        DateTimeFormatter.ofPattern(it, Locale.US).withResolverStyle(ResolverStyle.STRICT)) }.isSuccess
}

private fun contextBedtime(value: JsonElement?, task: HouseholdContextTask): String =
    if (task.needsBedtime) contextText(value) else value?.takeIf { it.isJsonPrimitive && it.asJsonPrimitive.isString }?.asString.orEmpty()
