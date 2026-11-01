package com.zia.app.contracts

import com.google.gson.JsonObject
import com.zia.app.data.api.models.*
import org.junit.Assert.*
import org.junit.Test

class MealWorkflowContractTest {
    private val gson = apiGson()
    private fun fixture(name: String) = requireNotNull(javaClass.getResource("/$name")).readText()
    private fun meal() = gson.fromJson(fixture("meal_plan_contract.json"), JsonObject::class.java)

    @Test
    fun generatedPlanSavesInTheCanonicalShapeAndReopensWithoutLosingAmounts() {
        val generated = meal()
        val before = generated.toString()
        val payload = generated.savedMealPayload()
        assertTrue(payload.has("meal_plan"))
        assertFalse(payload.has("meta"))
        val restored = requireNotNull(payload.structuredMealPlan())
        assertEquals("rice-beans", restored.meals.single().recipeId)
        assertEquals(6, restored.meals.single().servings)
        assertEquals(0.75, restored.meals.single().ingredients[0].quantity!!, 0.000001)
        assertEquals("cup", restored.meals.single().ingredients[0].unit)
        assertNull(restored.groceries.last().quantity)
        assertEquals(before, generated.toString())
        val wire = gson.toJsonTree(ArtifactCreateRequest("meal_plan", "Dinner", payload)).asJsonObject
        assertTrue(wire.getAsJsonObject("payload").getAsJsonObject("meal_plan")
            .getAsJsonArray("groceries").last().asJsonObject.get("quantity").isJsonNull)
    }

    @Test
    fun unknownRequestAmountsAreExplicitNullSoTheServerCannotDefaultThemToOne() {
        val wire = gson.toJsonTree(GroceryItemRequest("salt", quantity = null, unit = "")).asJsonObject
        assertTrue(wire.has("quantity"))
        assertTrue(wire.get("quantity").isJsonNull)
        assertEquals("Check quantity", quantityLabel(null, ""))
        assertEquals("0.75 cup", quantityLabel(0.75, "cup"))
        assertEquals("2", quantityLabel(2.0, ""))
    }

    @Test
    fun invalidOrLegacyPlansCannotBecomeActionableShoppingPlans() {
        assertNull(gson.fromJson("""{"plan_text":"Dinner"}""", JsonObject::class.java).structuredMealPlan())
        val invalid = meal()
        invalid.getAsJsonObject("meta").getAsJsonObject("meal_plan").getAsJsonArray("meals")[0]
            .asJsonObject.addProperty("servings", 2.5)
        assertNull(invalid.structuredMealPlan())
        val inventedAmount = meal()
        inventedAmount.getAsJsonObject("meta").getAsJsonObject("meal_plan").getAsJsonArray("groceries")[0]
            .asJsonObject.addProperty("quantity", "three")
        assertNull(inventedAmount.structuredMealPlan())
    }

    @Test
    fun saveOperationIdentityIsExplicitOnTheWire() {
        val id = "ccf8e781-a940-4552-80a0-a347d2508e07"
        val request = ArtifactCreateRequest("meal_plan", "Dinner", meal().savedMealPayload(), id)
        assertEquals(id, gson.toJsonTree(request).asJsonObject.get("request_id").asString)
    }

    @Test
    fun checkAndCompleteDecodeActualProgressResponsesRatherThanFullSessions() {
        val progress = gson.fromJson(fixture("grocery_progress_contract.json"), GroceryProgressResponse::class.java)
        assertEquals(20, progress.sessionId)
        assertEquals(1, progress.itemsChecked)
        assertEquals(3, progress.itemsTotal)
        val completed = gson.fromJson(fixture("grocery_completion_contract.json"), GroceryProgressResponse::class.java)
        assertEquals(20, completed.sessionId)
        assertEquals("completed", completed.status)
        assertEquals(listOf("rice", "beans"), completed.itemsAddedToPantry)
    }

    @Test
    fun shoppingRequestsUseSavedPlanIdentityAndUnitSpecificChecks() {
        val request = gson.toJsonTree(GrocerySessionCreateRequest(emptyList(), 12, usePantry = true)).asJsonObject
        assertEquals(12, request.get("artifact_id").asInt)
        assertTrue(request.get("use_pantry").asBoolean)
        assertEquals(0, request.getAsJsonArray("items").size())
        val check = gson.toJsonTree(CheckItemRequest("rice", true, "cup")).asJsonObject
        assertEquals("cup", check.get("unit").asString)
    }

    @Test
    fun concatenatedStreamFramesPreserveBracesEscapesAndChunkBoundaries() {
        val first = """{"event":"token","data":"Mix {beans} and say \"done\"."}"""
        val second = """{"event":"final","data":{"plan_text":"Ready"}}"""
        val decoder = JsonEventDecoder()
        val events = (first + second).chunked(7).flatMap { decoder.append(it) }
        decoder.finish()
        assertEquals(2, events.size)
        assertEquals("Mix {beans} and say \"done\".", events[0].get("data").asString)
        assertEquals("Ready", events[1].getAsJsonObject("data").get("plan_text").asString)
    }

    @Test
    fun unrecognizedFrameDoesNotPreventLaterFramesFromBeingRead() {
        val decoder = JsonEventDecoder()
        assertEquals(2, decoder.append("""{"data":"no event"}{"event":"done"}""").size)
        decoder.finish()
    }

    @Test(expected = IllegalArgumentException::class)
    fun truncatedStreamIsReportedInsteadOfHanging() {
        val decoder = JsonEventDecoder()
        decoder.append("""{"event":"final","data":{"plan_text":"unfinished"""")
        decoder.finish()
    }
    @Test
    fun datedWeekKeepsCalendarGapsSavedIdentityAndUnknownShoppingAmounts() {
        val root = gson.fromJson(fixture("meal_week_contract.json"), JsonObject::class.java)
        val week = gson.fromJson(root.get("saved_week"), MealWeekSnapshot::class.java)
        assertEquals(24, week.artifact.id)
        assertEquals(12, week.sourceArtifactId)
        assertNull(week.previousArtifactId)
        assertEquals(listOf(1, 3), week.mealDates.map { it.day })
        assertEquals(listOf("2026-10-26", "2026-10-28"), week.mealDates.map { it.date })
        val plan = requireNotNull(week.artifact.payload.structuredMealPlan())
        assertEquals(0.75, plan.groceries[0].quantity!!, 0.000001)
        assertNull(plan.groceries[1].quantity)
        assertFalse(week.artifact.payload.has("_zia_week"))
    }

    @Test
    fun weekPreviewDistinguishesUnknownAmountFromAbsentIngredient() {
        val root = gson.fromJson(fixture("meal_week_contract.json"), JsonObject::class.java)
        val preview = gson.fromJson(root.get("preview"), MealWeekPreview::class.java)
        assertEquals(64, preview.previewHash.length)
        assertNull(preview.expectedArtifactId)
        val salt = preview.shoppingChanges.single { it.name == "salt" }
        assertFalse(salt.wasPresent)
        assertTrue(salt.isPresent)
        assertNull(salt.after)
        assertEquals("preserve_existing_trips", preview.shoppingPolicy)
    }

    @Test
    fun dateAssignmentPreservesAnExplicitRollingPeriodAndDoesNotSendCommitFieldsToPreview() {
        val draft = WeekAssignmentDraft(12, "2026-10-29", "America/Toronto", listOf(
            DinnerDateAssignment(1, "2026-10-31"), DinnerDateAssignment(3, "2026-11-04")))
        val body = draft.requestBody()
        assertEquals("2026-10-29", body.get("starts_on").asString)
        assertEquals("2026-11-04", body.getAsJsonArray("meals")[1].asJsonObject.get("date").asString)
        assertFalse(body.has("request_id"))
        assertFalse(body.has("preview_hash"))
        assertFalse(body.has("expected_artifact_id"))
    }

    @Test(expected = IllegalArgumentException::class)
    fun assigningTwoDinnersToOneDateCannotReachTheApi() {
        WeekAssignmentDraft(12, "2026-10-29", "UTC", listOf(
            DinnerDateAssignment(1, "2026-10-30"), DinnerDateAssignment(2, "2026-10-30"))).requestBody()
    }

    @Test
    fun pendingWeekSaveKeepsTheSameOperationAndPreviewAcrossSavedStateRoundTrip() {
        val root = gson.fromJson(fixture("meal_week_contract.json"), JsonObject::class.java)
        val preview = gson.fromJson(root.get("preview"), MealWeekPreview::class.java)
        val request = WeekAssignmentDraft(12, "2026-10-26", "America/Toronto", listOf(DinnerDateAssignment(1, "2026-10-26"))).requestBody()
        val pending = PendingWeekChange("assign", null, request, preview, "d66fd4c0-06d2-4d2b-9604-964a6213ee87", attempted = true)
        val restored = gson.fromJson(gson.toJson(pending), PendingWeekChange::class.java)
        assertEquals(pending.commitBody(), restored.commitBody())
        assertTrue(restored.attempted)
        val body = restored.commitBody()
        body.addProperty("source_artifact_id", 999)
        assertEquals(12, restored.request.get("source_artifact_id").asInt)
        assertFalse(restored.commitBody().has("attempted"))
        assertFalse(restored.commitBody().has("previousWeek"))
    }

    @Test
    fun anUnplannedDateDoesNotBorrowAnotherDinnerFromThePeriod() {
        val root = gson.fromJson(fixture("meal_week_contract.json"), JsonObject::class.java)
        val week = gson.fromJson(root.get("saved_week"), MealWeekSnapshot::class.java)
        assertNull(week.mealOn("2026-10-27"))
        assertEquals("rice", week.mealOn("2026-10-26")?.recipeId)
    }

    @Test
    fun artifactTimestampContractPreservesFractionalSecondsAndTimezone() {
        val packet = gson.fromJson(fixture("api_timestamp_contract.json"), JsonObject::class.java)
        val artifact = gson.fromJson(packet.get("artifact"), ArtifactResponse::class.java)
        assertEquals(12, artifact.id)
        assertEquals("2026-11-01T12:30:45.123456+02:00", artifact.createdAt)
    }

}
