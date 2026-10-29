package com.zia.app.contracts

import com.google.gson.Gson
import com.zia.app.data.api.models.ProfileResponse
import com.zia.app.data.api.models.householdDetails
import org.junit.Assert.*
import org.junit.Test

class HouseholdDetailsTest {
    private val gson = Gson()

    @Test
    fun androidHouseholdPreservesInfantAgeAndPreferences() {
        val profile = gson.fromJson("""
            {"user_id": 1, "household": {"adults": 1, "kids": [{"name": "Sam", "age": 0}]},
             "preferences": {"allergies": ["Eggs"], "diet_style": "vegetarian"},
             "schedule": {"weekday_bedtime": "19:00"}}
        """.trimIndent(), ProfileResponse::class.java)

        val details = profile.householdDetails()
        assertEquals(1, details.adultCount)
        assertEquals(0, details.children.single().ageYears)
        assertEquals(listOf("Eggs"), details.allergies)
        assertEquals("vegetarian", details.dietStyle)
        assertEquals("19:00", details.weekdayBedtime)
    }

    @Test
    fun iosHouseholdUsesAdultRecordsAndCanonicalAgeWithoutRewritingProfile() {
        val profile = gson.fromJson("""
            {"user_id": 1, "household": {
                "adults": [{"name": "Alex", "role": "caregiver"}],
                "kids": [{"name": "Sam", "age_years": 7, "age": 1, "bedtime": "20:00"}],
                "notes": "School nights"
            }}
        """.trimIndent(), ProfileResponse::class.java)
        val original = gson.toJson(profile)

        val details = profile.householdDetails()
        assertEquals(1, details.adultCount)
        assertEquals("Alex", details.adults.single().name)
        assertEquals("caregiver", details.adults.single().role)
        assertEquals(7, details.children.single().ageYears)
        assertEquals("20:00", details.children.single().bedtime)
        assertEquals(original, gson.toJson(profile))
    }

    @Test
    fun absentHouseholdDoesNotInventAdultsOrAges() {
        val details = gson.fromJson("""{"user_id": 1}""", ProfileResponse::class.java).householdDetails()
        assertNull(details.adultCount)
        assertTrue(details.adults.isEmpty())
        assertTrue(details.children.isEmpty())
        assertTrue(details.allergies.isEmpty())
    }

    @Test
    fun malformedOptionalFieldsStayUnknownInsteadOfCrashing() {
        val details = gson.fromJson("""
            {"user_id": 1, "household": {"adults": {}, "kids": [null, "unknown", {"age_years": -1, "age": "unknown"}]},
             "preferences": {"allergies": [null, {}, "Milk"], "diet_style": {}}}
        """.trimIndent(), ProfileResponse::class.java).householdDetails()

        assertNull(details.adultCount)
        assertNull(details.children.single().name)
        assertNull(details.children.single().ageYears)
        assertEquals(listOf("Milk"), details.allergies)
        assertNull(details.dietStyle)
    }
}
