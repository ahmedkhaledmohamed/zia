package com.zia.app.contracts

import com.google.gson.Gson
import com.zia.app.data.api.models.*
import org.junit.Assert.*
import org.junit.Test

class HouseholdContextTest {
    private val gson = apiGson()
    private val id = "aaaabbbb-1111-2222-3333-444455556666"
    private fun profile(raw: String = "") = gson.fromJson("""{"user_id":1,"context_revision":"reviewed-revision",
        "household":{"adults":[{"name":"Alex","extra":"keep"},{}],"children":[{"age":0.5,"extra":"keep"}],"notes":"Keep","extra":true},
        "preferences":{"allergies":["Peanuts"],"avoid_ingredients":["Garlic"],"timezone":"America/Toronto","diet":{"allergies":["Milk"],"extra":"keep"}},
        "schedule":{"weekday_bedtime":"8:00 PM","weekend_bedtime":"8:30 PM","bedtime":{"wind_down_minutes":20},"school":"08:00"}$raw} """, ProfileResponse::class.java)

    @Test fun mealsRequiresReviewAndPreservesInfantAdultsAndUnrelatedValues() {
        val source = profile(); val original = gson.toJson(source)
        val draft = HouseholdContextDraft.from(source, HouseholdContextTask.meals)
        assertEquals("0.5", draft.children.single().age)
        assertEquals(listOf("Milk", "Peanuts"), draft.allergies)
        assertThrows(IllegalArgumentException::class.java) { draft.patch(id, false) }
        val patch = draft.copy(exclusionsConfirmed = true).patch(id, true)
        assertEquals("reviewed-revision", patch.expectedContextRevision)
        assertEquals(id, patch.requestId)
        assertEquals(listOf("meals"), patch.reviewContext)
        assertNull(patch.schedule)
        assertEquals(0.5, patch.household!!.getAsJsonArray("kids")[0].asJsonObject.get("age").asDouble, 0.0)
        assertEquals("keep", patch.household!!.getAsJsonArray("adults")[0].asJsonObject.get("extra").asString)
        assertEquals(0, patch.household!!.getAsJsonArray("children").size())
        assertEquals("keep", patch.preferences!!.getAsJsonObject("diet").get("extra").asString)
        assertEquals(0, patch.preferences!!.getAsJsonArray("allergies").size())
        assertFalse(patch.preferences!!.has("timezone")) // shallow patch leaves it untouched on the server
        assertEquals(3, patch.preferences!!.get("onboarding_version").asInt)
        assertEquals(original, gson.toJson(source))
    }

    @Test fun routinesAndChoresNeverReviewOrRewriteFood() {
        for (task in listOf(HouseholdContextTask.routines, HouseholdContextTask.chores)) {
            val patch = HouseholdContextDraft.from(profile(), task).patch(id, false)
            assertNull(patch.preferences)
            if (task == HouseholdContextTask.routines) {
                assertEquals(listOf("routines"), patch.reviewContext)
                assertEquals(20, patch.schedule!!.getAsJsonObject("bedtime").get("wind_down_minutes").asInt)
                assertFalse(patch.schedule!!.has("school"))
            } else { assertNull(patch.schedule); assertEquals(emptyList<String>(), patch.reviewContext) }
        }
    }

    @Test fun generalEditDoesNotImplicitlyReviewBedtime() {
        val draft = HouseholdContextDraft.from(profile(), HouseholdContextTask.all).copy(exclusionsConfirmed = true)
        assertFalse(draft.reviewBedtime)
        assertNull(draft.patch(id, false).schedule)
        assertEquals(listOf("meals"), draft.patch(id, false).reviewContext)
        assertEquals(listOf("meals", "routines"), draft.copy(reviewBedtime = true).patch(id, false).reviewContext)
    }

    @Test fun missingAndInvalidValuesCannotTurnIntoAnInventedHousehold() {
        val draft = HouseholdContextDraft.from(profile(), HouseholdContextTask.chores)
        for (age in listOf("", "NaN", "-1", "121", "abc")) {
            assertThrows(IllegalArgumentException::class.java) { draft.copy(children = listOf(ContextChild(age = age))).patch(id, false) }
        }
        val decimal = draft.copy(children = listOf(ContextChild(age = "0,25"))).patch(id, false)
        assertEquals(0.25, decimal.household!!.getAsJsonArray("kids")[0].asJsonObject.get("age_years").asDouble, 0.0)
        val missingRevision = profile().copy(contextRevision = null)
        assertThrows(IllegalArgumentException::class.java) { HouseholdContextDraft.from(missingRevision, HouseholdContextTask.chores).patch(id, false) }
    }

    @Test fun explicitEmptyKidsWinsAndRemovingNamedAdultsIsVisible() {
        val source = profile(); source.household!!.add("kids", com.google.gson.JsonArray())
        val draft = HouseholdContextDraft.from(source, HouseholdContextTask.chores).copy(adultCount = 0)
        assertTrue(draft.children.isEmpty())
        assertEquals(listOf("Alex"), draft.removedAdultNames)
        assertThrows(IllegalArgumentException::class.java) { draft.patch(id, false) }
    }

    @Test fun malformedFoodBlocksOnlyTasksThatReviewIt() {
        val source = profile(); source.preferences!!.add("allergies", gson.toJsonTree(listOf(null)))
        assertThrows(IllegalArgumentException::class.java) { HouseholdContextDraft.from(source, HouseholdContextTask.meals) }
        assertNull(HouseholdContextDraft.from(source, HouseholdContextTask.chores).patch(id, false).preferences)
    }

    @Test fun pendingRequestRoundTripPreservesExactOperationAndExplicitClears() {
        val draft = HouseholdContextDraft.from(profile(), HouseholdContextTask.meals).copy(allergies = emptyList(), exclusionsConfirmed = true)
        val pending = PendingHouseholdContextSave(draft.task, draft.patch(id, false))
        val body = gson.toJsonTree(pending.request)
        val recovered = PendingHouseholdContextSave.decode(gson.toJson(pending))
        assertEquals(HouseholdContextTask.meals, recovered.task)
        assertEquals(body, gson.toJsonTree(recovered.request))
        assertEquals(id, recovered.request.requestId)
        assertEquals(0, recovered.request.preferences!!.getAsJsonObject("diet").getAsJsonArray("allergies").size())
    }
    @Test fun journalRetainsAnExplicitNoteClearAndIgnoresUnreviewedMalformedBedtime() {
        val source = profile()
        source.schedule!!.addProperty("weekday_bedtime", 42)
        val draft = HouseholdContextDraft.from(source, HouseholdContextTask.chores).copy(notes = "")
        val pending = PendingHouseholdContextSave(draft.task, draft.patch(id, false))
        val restored = PendingHouseholdContextSave.decode(gson.toJson(pending))
        assertTrue(restored.request.household!!.get("notes").isJsonNull)
        assertNull(restored.request.schedule)
        assertThrows(IllegalArgumentException::class.java) { HouseholdContextDraft.from(source, HouseholdContextTask.routines) }
    }

    @Test fun numericAdultCountsRemainNumericAndExistingEmptyHouseholdsDoNotInventAnAdult() {
        val source = profile(); source.household!!.addProperty("adults", 2)
        val patch = HouseholdContextDraft.from(source, HouseholdContextTask.chores).patch(id, false)
        assertTrue(patch.household!!.get("adults").asJsonPrimitive.isNumber)
        assertEquals(2, patch.household!!.get("adults").asInt)
        source.household!!.remove("adults")
        assertEquals(0, HouseholdContextDraft.from(source, HouseholdContextTask.chores).adultCount)
        source.household!!.addProperty("adults", true)
        assertThrows(IllegalArgumentException::class.java) { HouseholdContextDraft.from(source, HouseholdContextTask.chores) }
    }

}
