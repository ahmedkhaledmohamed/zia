package com.zia.app.contracts

import com.google.gson.Gson
import com.zia.app.data.api.models.ProfileResponse
import com.zia.app.data.api.models.SetupChild
import com.zia.app.data.api.models.householdDetails
import com.zia.app.data.api.models.setupPatch
import org.junit.Assert.*
import org.junit.Test

class ProfileSetupTest {
    private val gson = Gson()

    @Test
    fun setupWritesCanonicalContextAndRetainsUnrelatedHouseholdData() {
        val profile = gson.fromJson("""
            {"user_id":1,"household":{"adults":[{"name":"Alex","role":"parent"}],
             "kids":[{"name":"Sam","age":0,"dietary_restrictions":["Soy"]}],"notes":"Keep"},
             "preferences":{"allergies":["Peanuts"],"diet_style":"vegetarian","timezone":"America/Toronto",
             "diet":{"avoid_ingredients":["rice"]}},
             "schedule":{"bedtime":{"wind_down_minutes":20},"school":"08:30"}}
        """.trimIndent(), ProfileResponse::class.java)
        val original = gson.toJson(profile)
        val source = profile.household!!.getAsJsonArray("kids")[0].asJsonObject
        val patch = profile.setupPatch(1, listOf(SetupChild("Sam", 0, source)), listOf("Eggs"), "19:00", "20:00")

        assertEquals("Alex", patch.household!!.getAsJsonArray("adults")[0].asJsonObject.get("name").asString)
        assertEquals("Keep", patch.household!!.get("notes").asString)
        val child = patch.household!!.getAsJsonArray("kids")[0].asJsonObject
        assertEquals(0, child.get("age_years").asInt)
        assertFalse(child.has("age"))
        assertEquals("Soy", child.getAsJsonArray("dietary_restrictions")[0].asString)
        val diet = patch.preferences!!.getAsJsonObject("diet")
        assertEquals("Eggs", diet.getAsJsonArray("allergies")[0].asString)
        assertEquals("rice", diet.getAsJsonArray("avoid_ingredients")[0].asString)
        assertEquals("vegetarian", diet.get("diet_style").asString)
        assertEquals(0, patch.preferences!!.getAsJsonArray("allergies").size())
        assertTrue(patch.preferences!!.get("onboarding_completed").asBoolean)
        assertEquals("America/Toronto", patch.preferences!!.get("timezone").asString)
        assertEquals(20, patch.schedule!!.getAsJsonObject("bedtime").get("wind_down_minutes").asInt)
        assertEquals("19:00", patch.schedule!!.getAsJsonObject("bedtime").get("weekday").asString)
        assertEquals("08:30", patch.schedule!!.get("school").asString)
        assertEquals(original, gson.toJson(profile))
    }

    @Test
    fun profileDisplayCombinesExplicitExclusionsAndReadsCanonicalSchedule() {
        val profile = gson.fromJson("""
            {"user_id":1,"preferences":{"allergies":["Peanuts"],
             "diet":{"allergies":["Milk"],"avoid_ingredients":["rice"],"diet_style":"vegan"}},
             "schedule":{"weekday_bedtime":"20:00","bedtime":{"weekday":"19:00","weekend":"21:00"}}}
        """.trimIndent(), ProfileResponse::class.java)
        val details = profile.householdDetails()
        assertEquals(listOf("Milk", "Peanuts"), details.allergies)
        assertEquals(listOf("rice"), details.avoidIngredients)
        assertEquals("vegan", details.dietStyle)
        assertEquals("19:00", details.weekdayBedtime)
        assertEquals("21:00", details.weekendBedtime)
    }

    @Test
    fun numericAdultsBecomeRecordsWithoutInventingNamesOrChildren() {
        val profile = gson.fromJson("""{"user_id":1,"household":{"adults":2}}""", ProfileResponse::class.java)
        val patch = profile.setupPatch(2, emptyList(), emptyList(), "19:00", "20:00")
        assertEquals(2, patch.household!!.getAsJsonArray("adults").size())
        assertFalse(patch.household!!.getAsJsonArray("adults")[0].asJsonObject.has("name"))
        assertEquals(0, patch.household!!.getAsJsonArray("kids").size())
    }

    @Test(expected = IllegalArgumentException::class)
    fun invalidExistingExclusionsCannotBeOverwrittenAsEmpty() {
        val profile = gson.fromJson("""{"user_id":1,"preferences":{"allergies":["Milk",null]}}""", ProfileResponse::class.java)
        profile.setupPatch(1, emptyList(), emptyList(), "19:00", "20:00")
    }

    @Test(expected = IllegalArgumentException::class)
    fun unknownChildAgeCannotBecomeADefaultAge() {
        val profile = gson.fromJson("""{"user_id":1}""", ProfileResponse::class.java)
        profile.setupPatch(1, listOf(SetupChild()), emptyList(), "19:00", "20:00")
    }
}
