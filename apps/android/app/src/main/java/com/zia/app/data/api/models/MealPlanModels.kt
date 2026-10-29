package com.zia.app.data.api.models

import com.google.gson.Gson
import com.google.gson.JsonObject
import com.google.gson.annotations.SerializedName
import java.math.BigDecimal

// Decode the structured contract, not ingredient quantities inferred from plan prose.
data class PlannedIngredient(
    val name: String,
    val quantity: Double?,
    val unit: String,
    @SerializedName("source_text") val sourceText: String
)

data class PlannedMeal(
    val day: Int,
    @SerializedName("recipe_id") val recipeId: String,
    val title: String,
    val servings: Int,
    val ingredients: List<PlannedIngredient>,
    val instructions: List<String>
)

data class PlanShoppingItem(
    val name: String,
    val quantity: Double?,
    val unit: String,
    val aisle: String,
    @SerializedName("recipe_ids") val recipeIds: List<String>
)

data class StructuredMealPlan(
    @SerializedName("schema_version") val schemaVersion: Int,
    val meals: List<PlannedMeal>,
    val groceries: List<PlanShoppingItem>,
    @SerializedName("missing_groceries") val missingGroceries: List<PlanShoppingItem>
)

fun quantityLabel(quantity: Double?, unit: String?): String = if (quantity == null) {
    "Check quantity"
} else {
    listOf(BigDecimal.valueOf(quantity).stripTrailingZeros().toPlainString(), unit.orEmpty())
        .filter { it.isNotBlank() }.joinToString(" ")
}

fun JsonObject.structuredMealPlan(): StructuredMealPlan? = runCatching {
    val plan = get("meal_plan")?.takeIf { it.isJsonObject }?.asJsonObject
        ?: get("meta")?.takeIf { it.isJsonObject }?.asJsonObject
            ?.get("meal_plan")?.takeIf { it.isJsonObject }?.asJsonObject
        ?: return null
    fun JsonObject.integer(key: String, range: IntRange) {
        require(get(key).isJsonPrimitive && get(key).asJsonPrimitive.isNumber)
        val value = get(key).asDouble
        require(value.isFinite() && value == value.toInt().toDouble() && value.toInt() in range)
    }
    fun JsonObject.text(key: String, allowEmpty: Boolean = false) {
        val value = get(key)
        require(value.isJsonPrimitive && value.asJsonPrimitive.isString && (allowEmpty || value.asString.isNotBlank()))
    }
    fun JsonObject.amount() {
        val value = get("quantity")
        require(value == null || value.isJsonNull ||
            (value.isJsonPrimitive && value.asJsonPrimitive.isNumber && value.asDouble.isFinite() && value.asDouble > 0))
    }
    plan.integer("schema_version", 1..1)
    val meals = plan.getAsJsonArray("meals")
    require(meals.size() in 1..14)
    meals.forEach { entry ->
        val meal = entry.asJsonObject
        meal.integer("day", 1..14)
        meal.integer("servings", 1..24)
        meal.text("recipe_id"); meal.text("title")
        val ingredients = meal.getAsJsonArray("ingredients")
        require(ingredients.size() > 0)
        ingredients.forEach {
            it.asJsonObject.apply { text("name"); text("unit", true); text("source_text"); amount() }
        }
        val steps = meal.getAsJsonArray("instructions")
        require(steps.size() > 0 && steps.all { it.isJsonPrimitive && it.asJsonPrimitive.isString && it.asString.isNotBlank() })
    }
    for (key in listOf("groceries", "missing_groceries")) {
        plan.getAsJsonArray(key).forEach {
            it.asJsonObject.apply {
                text("name"); text("unit", true); text("aisle"); amount()
                require(getAsJsonArray("recipe_ids").all { id -> id.isJsonPrimitive && id.asJsonPrimitive.isString })
            }
        }
    }
    Gson().fromJson(plan, StructuredMealPlan::class.java)
}.getOrNull()

fun JsonObject.savedMealPayload(): JsonObject {
    val plan = requireNotNull(structuredMealPlan()) { "This plan needs review before it can be saved for shopping." }
    return JsonObject().apply {
        addProperty("plan_text", get("plan_text")?.takeIf { it.isJsonPrimitive }?.asString.orEmpty())
        add("meal_plan", apiGson().toJsonTree(plan))
    }
}

// Dated week responses reference an immutable saved artifact, also used by shopping.
data class MealDateMapping(val day: Int, val date: String)

data class ShoppingQuantityChange(
    val name: String,
    val unit: String,
    val before: Double?,
    val after: Double?,
    @SerializedName("was_present") val wasPresent: Boolean,
    @SerializedName("is_present") val isPresent: Boolean
)

data class MealWeekSnapshot(
    val artifact: ArtifactResponse,
    @SerializedName("week_id") val weekId: String,
    val revision: Int,
    @SerializedName("starts_on") val startsOn: String,
    val timezone: String,
    @SerializedName("previous_artifact_id") val previousArtifactId: Int?,
    @SerializedName("source_artifact_id") val sourceArtifactId: Int?,
    @SerializedName("meal_dates") val mealDates: List<MealDateMapping>,
    @SerializedName("shopping_changes") val shoppingChanges: List<ShoppingQuantityChange>,
    @SerializedName("shopping_policy") val shoppingPolicy: String
)

data class MealWeekPreview(
    @SerializedName("starts_on") val startsOn: String,
    val timezone: String,
    @SerializedName("expected_artifact_id") val expectedArtifactId: Int?,
    val payload: JsonObject,
    @SerializedName("shopping_changes") val shoppingChanges: List<ShoppingQuantityChange>,
    @SerializedName("shopping_policy") val shoppingPolicy: String,
    @SerializedName("preview_hash") val previewHash: String
)

data class MealWeekLookup(
    @SerializedName("starts_on") val startsOn: String,
    val week: MealWeekSnapshot?,
    @SerializedName("local_today") val localToday: String? = null,
    val timezone: String? = null
)

data class WeekRecipeChoice(
    @SerializedName("recipe_id") val recipeId: String,
    val title: String,
    val servings: Int,
    val ingredients: List<PlannedIngredient>,
    val instructions: List<String>
)

data class WeekRecipeChoices(val recipes: List<WeekRecipeChoice>, @SerializedName("review_status") val reviewStatus: String)

data class DinnerDateAssignment(val sourceDay: Int, val date: String)

data class WeekAssignmentDraft(
    val sourceArtifactId: Int,
    val startsOn: String,
    val timezone: String,
    val meals: List<DinnerDateAssignment>,
    val expectedArtifactId: Int? = null
) {
    fun requestBody(): JsonObject {
        require(sourceArtifactId > 0)
        val start = java.time.LocalDate.parse(startsOn)
        java.time.ZoneId.of(timezone)
        require(meals.size in 1..7 && meals.map { it.sourceDay }.distinct().size == meals.size &&
            meals.map { it.date }.distinct().size == meals.size)
        require(meals.all { it.sourceDay in 1..14 &&
            java.time.temporal.ChronoUnit.DAYS.between(start, java.time.LocalDate.parse(it.date)) in 0L..6L })
        return JsonObject().apply {
            addProperty("source_artifact_id", sourceArtifactId)
            addProperty("starts_on", startsOn)
            addProperty("timezone", timezone)
            if (expectedArtifactId != null) addProperty("expected_artifact_id", expectedArtifactId)
            add("meals", com.google.gson.JsonArray().apply {
                meals.forEach { meal -> add(JsonObject().apply {
                    addProperty("source_day", meal.sourceDay); addProperty("date", meal.date)
                }) }
            })
        }
    }
}

// A frozen preview and operation ID survive save retries and process recreation.
data class PendingWeekChange(
    val kind: String,
    val baseArtifactId: Int?,
    val request: JsonObject,
    val preview: MealWeekPreview,
    val requestId: String,
    val attempted: Boolean = false,
    val previousWeek: MealWeekSnapshot? = null,
    val overlappingWeek: MealWeekSnapshot? = null
) {
    fun commitBody(): JsonObject = request.deepCopy().apply {
        addProperty("request_id", requestId)
        addProperty("preview_hash", preview.previewHash)
    }
}

fun MealWeekSnapshot.mealOn(date: String): PlannedMeal? {
    val day = mealDates.singleOrNull { it.date == date }?.day ?: return null
    return artifact.payload.structuredMealPlan()?.meals?.singleOrNull { it.day == day }
}
