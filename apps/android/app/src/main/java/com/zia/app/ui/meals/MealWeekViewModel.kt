package com.zia.app.ui.meals

import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.google.gson.JsonObject
import com.zia.app.data.api.ApiClient
import com.zia.app.data.api.models.*
import com.zia.app.data.api.userMessage
import dagger.hilt.android.lifecycle.HiltViewModel
import java.time.LocalDate
import java.time.ZoneId
import java.time.temporal.ChronoUnit
import java.util.UUID
import javax.inject.Inject
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import retrofit2.HttpException
import android.content.Context
import dagger.hilt.android.qualifiers.ApplicationContext
import com.zia.widgets.DinnerWidgetStore
import com.zia.app.service.DinnerReminderScheduler

data class MealWeekState(
    val loading: Boolean = true,
    val working: Boolean = false,
    val error: String? = null,
    val notice: String? = null,
    val conflict: Boolean = false,
    val needsFoodReview: Boolean = false,
    val contextReturnPanel: String? = null,
    val today: String = LocalDate.now().toString(),
    val timezone: String = ZoneId.systemDefault().id,
    val current: MealWeekSnapshot? = null,
    val week: MealWeekSnapshot? = null,
    val selectedStart: String? = null,
    val activeTrip: GrocerySessionResponse? = null,
    val profile: ProfileResponse? = null,
    val panel: String? = null,
    val sources: List<ArtifactResponse> = emptyList(),
    val source: ArtifactResponse? = null,
    val assignmentStart: String = LocalDate.now().toString(),
    val assignmentTimezone: String = ZoneId.systemDefault().id,
    val assignments: Map<Int, String> = emptyMap(),
    val editDate: String? = null,
    val editingWeek: MealWeekSnapshot? = null,
    val recipeDetail: PlannedMeal? = null,
    val editServings: Int = 4,
    val recipes: List<WeekRecipeChoice> = emptyList(),
    val recipeQuery: String = "",
    val pending: PendingWeekChange? = null,
    val overlapAcknowledged: Boolean = false
)

@HiltViewModel
class MealWeekViewModel @Inject constructor(
    private val api: ApiClient,
    private val saved: SavedStateHandle,
    @ApplicationContext private val context: Context,
    private val reminderScheduler: DinnerReminderScheduler
) : ViewModel() {
    private val gson = apiGson()
    private val _state = MutableStateFlow(MealWeekState(
        selectedStart = saved["weekStart"],
        pending = runCatching { gson.fromJson(saved.get<String>("pendingWeek"), PendingWeekChange::class.java) }.getOrNull()
    ))
    val state = _state.asStateFlow()
    val dinnerReminders = reminderScheduler.state
    private val reminderAccount = DinnerWidgetStore.account(context)
    fun configureDinnerReminders(enabled: Boolean, hour: Int, minute: Int) =
        reminderScheduler.configure(enabled, hour, minute, reminderAccount)
    private var loadJob: Job? = null

    init { refresh() }

    private fun pending(value: PendingWeekChange?) {
        saved["pendingWeek"] = value?.let(gson::toJson)
        _state.value = _state.value.copy(pending = value, overlapAcknowledged = false)
    }

    fun refresh() {
        if (_state.value.working || loadJob?.isActive == true) return
        loadJob = viewModelScope.launch {
            val widgetAccount = DinnerWidgetStore.account(context)
            reminderScheduler.refresh()
            _state.value = _state.value.copy(loading = true, error = null, conflict = false)
            try {
                val profile = api.getProfile()
                val explicitZone = profile.preferences?.get("timezone")?.takeIf { it.isJsonPrimitive }?.asString
                val zone = explicitZone?.takeIf { it.isNotBlank() } ?: ZoneId.systemDefault().id
                ZoneId.of(zone)
                val current = api.getCurrentMealWeek(zone)
                val selected = _state.value.selectedStart
                val viewed = if (selected == null || selected == current.week?.startsOn) current.week else api.getMealWeekCovering(selected).week
                for (snapshot in listOfNotNull(current.week, viewed)) {
                    val plan = requireNotNull(snapshot.artifact.payload.structuredMealPlan())
                    val start = LocalDate.parse(snapshot.startsOn)
                    require(snapshot.mealDates.size == plan.meals.size && snapshot.mealDates.map { it.date }.distinct().size == plan.meals.size)
                    require(snapshot.mealDates.all { LocalDate.parse(it.date) == start.plusDays((it.day - 1).toLong()) })
                }
                val trip = api.getActiveGrocerySession()
                if (widgetAccount != null) {
                    if (DinnerWidgetStore.store(context, widgetAccount,
                        datedDinnerCalendar(widgetAccount.owner, zone, listOfNotNull(current.week, viewed)))) reminderScheduler.refresh()
                }
                _state.value = _state.value.copy(loading = false, profile = profile, timezone = zone,
                    today = requireNotNull(current.localToday), current = current.week, week = viewed,
                    activeTrip = trip.session?.takeIf { trip.hasActiveSession })
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                _state.value = _state.value.copy(loading = false,
                    error = e.userMessage("Couldn't refresh the saved week and shopping trip. Retry before making changes."))
            }
        }
    }

    fun showCurrent() {
        if (_state.value.loading || _state.value.working || _state.value.pending != null) return
        saved["weekStart"] = null
        _state.value = _state.value.copy(selectedStart = null, week = _state.value.current, notice = null)
        refresh()
    }

    fun showPeriod(start: String) {
        if (_state.value.loading || _state.value.working || _state.value.pending != null) return
        LocalDate.parse(start)
        saved["weekStart"] = start
        _state.value = _state.value.copy(selectedStart = start, notice = null)
        refresh()
    }

    fun noticeShown() { _state.value = _state.value.copy(notice = null) }

    fun resumeAssignment() {
        if (_state.value.source != null && !_state.value.working) _state.value = _state.value.copy(panel = "assign", error = null, conflict = false)
    }

    fun dismissPanel() {
        if (_state.value.working || _state.value.pending?.attempted == true) return
        pending(null)
        _state.value = _state.value.copy(panel = null, source = null, error = null)
    }

    private fun task(fallback: String, work: suspend () -> Unit) {
        if (_state.value.working || _state.value.pending?.attempted == true) return
        _state.value = _state.value.copy(working = true, error = null, notice = null)
        viewModelScope.launch {
            try { work() }
            catch (e: CancellationException) { throw e }
            catch (e: Exception) {
                val conflict = e is HttpException && e.code() == 409
                _state.value = _state.value.copy(error = e.userMessage(fallback), conflict = conflict,
                    panel = if (conflict) null else _state.value.panel)
            }
            finally { _state.value = _state.value.copy(working = false) }
        }
    }

    fun chooseSource() {
        _state.value = _state.value.copy(panel = "sources", sources = emptyList())
        task("Couldn't load recent saved meal plans. Retry.") {
            val sources = api.getArtifacts("meal_plan", 100).filter {
                !it.payload.has("_zia_week") && it.payload.structuredMealPlan() != null
            }
            _state.value = _state.value.copy(sources = sources)
        }
    }

    fun assignSaved(id: Int) = task("Couldn't open this saved plan. Refresh household details and retry.") {
        loadJob?.join()
        check(_state.value.profile != null)
        beginAssignment(api.getArtifact(id), false)
    }

    fun assignSource(source: ArtifactResponse) { beginAssignment(source, false) }

    fun repeatPeriod() {
        _state.value.week?.let { beginAssignment(it.artifact, true) }
    }

    private fun beginAssignment(source: ArtifactResponse, repeat: Boolean) {
        if (_state.value.pending != null) return
        val plan = requireNotNull(source.payload.structuredMealPlan())
        val s = _state.value
        val viewed = s.week
        val today = LocalDate.parse(s.today)
        val anchor = if (repeat && viewed != null) LocalDate.parse(viewed.startsOn).plusDays(7) else today
        val activeStart = s.current?.startsOn?.let(LocalDate::parse)
        val remaining = activeStart?.let { 7 - ChronoUnit.DAYS.between(it, today).toInt() } ?: 7
        val start = when {
            repeat -> anchor
            activeStart != null && plan.meals.size <= remaining -> activeStart
            activeStart != null -> activeStart.plusDays(7)
            else -> today
        }
        val firstDate = if (!repeat && start < today) today else start
        val dates = if (plan.meals.size <= 7) plan.meals.mapIndexed { index, meal ->
            meal.day to start.plusDays(if (repeat) (meal.day - 1).toLong() else ChronoUnit.DAYS.between(start, firstDate) + index).toString()
        }.toMap() else emptyMap()
        _state.value = s.copy(panel = "assign", source = source, assignments = dates,
            assignmentStart = start.toString(), assignmentTimezone = if (repeat) viewed!!.timezone else s.timezone,
            error = null, notice = null)
    }

    fun assignmentStart(value: String) {
        if (_state.value.working) return
        val previous = LocalDate.parse(_state.value.assignmentStart)
        val start = LocalDate.parse(value)
        val shifted = _state.value.assignments.mapValues { (_, date) ->
            start.plusDays(ChronoUnit.DAYS.between(previous, LocalDate.parse(date))).toString()
        }
        _state.value = _state.value.copy(assignmentStart = value, assignments = shifted, error = null)
    }

    fun assignmentTimezone(value: String) { _state.value = _state.value.copy(assignmentTimezone = value) }

    fun assignDate(day: Int, value: String?) {
        if (_state.value.working) return
        val dates = _state.value.assignments.toMutableMap()
        if (value == null) dates.remove(day) else dates[day] = value
        _state.value = _state.value.copy(assignments = dates, error = null)
    }

    fun previewAssignment() = task("Couldn't preview these dates. Check the selected dinners and try again.") {
        if (!foodReviewed()) return@task
        val s = _state.value
        val source = requireNotNull(s.source)
        val existing = api.getMealWeek(s.assignmentStart).week
        val covering = api.getMealWeekCovering(s.assignmentStart).week?.takeIf { it.startsOn != s.assignmentStart }
        val body = WeekAssignmentDraft(source.id, s.assignmentStart, s.assignmentTimezone,
            s.assignments.map { DinnerDateAssignment(it.key, it.value) }, existing?.artifact?.id).requestBody()
        val preview = api.previewMealWeek(body)
        pending(PendingWeekChange("assign", existing?.artifact?.id, body, preview, UUID.randomUUID().toString(),
            previousWeek = existing, overlappingWeek = covering))
        _state.value = _state.value.copy(panel = null)
    }

    fun showRecipe(meal: PlannedMeal) { _state.value = _state.value.copy(panel = "recipe", recipeDetail = meal) }

    fun changeDinner(date: String, useCurrent: Boolean = false) {
        val base = if (useCurrent) _state.value.current else _state.value.week
        val meal = base?.mealOn(date) ?: return
        _state.value = _state.value.copy(panel = "replace", editDate = date, editingWeek = base, editServings = meal.servings,
            recipes = emptyList(), recipeQuery = "")
        searchRecipes()
    }

    fun recipeQuery(value: String) { _state.value = _state.value.copy(recipeQuery = value) }
    fun editServings(value: Int) { if (value in 1..24) _state.value = _state.value.copy(editServings = value, recipes = emptyList()) }

    fun searchRecipes() = task("Couldn't load recipe alternatives. Retry the search.") {
        if (!foodReviewed()) return@task
        val s = _state.value
        val result = api.getWeekRecipes(s.editServings, s.recipeQuery)
        val existing = s.editDate?.let { s.editingWeek?.mealOn(it) }
        val alternatives = result.recipes.filter { it.recipeId != existing?.recipeId || s.editServings != existing?.servings }
        _state.value = _state.value.copy(recipes = alternatives)
    }

    fun replace(recipe: WeekRecipeChoice) = previewEdit(JsonObject().apply {
        addProperty("operation", "replace"); addProperty("date", _state.value.editDate)
        addProperty("recipe_id", recipe.recipeId); addProperty("servings", _state.value.editServings)
    })

    fun moveDinner(date: String) { _state.value = _state.value.copy(panel = "move", editDate = date, editingWeek = _state.value.week) }

    fun moveTo(date: String) = previewEdit(JsonObject().apply {
        addProperty("operation", "move"); addProperty("date", _state.value.editDate); addProperty("target_date", date)
    })

    fun undo() {
        val id = _state.value.week?.previousArtifactId ?: return
        previewEdit(JsonObject().apply { addProperty("operation", "restore"); addProperty("restore_artifact_id", id) }, _state.value.week)
    }

    private fun previewEdit(body: JsonObject, base: MealWeekSnapshot? = _state.value.editingWeek) = task("Couldn't preview this dinner change. Retry.") {
        if (!foodReviewed()) return@task
        val week = requireNotNull(base)
        val preview = api.previewWeekEdit(week.artifact.id, body)
        pending(PendingWeekChange("edit", week.artifact.id, body, preview, UUID.randomUUID().toString(), previousWeek = week))
        _state.value = _state.value.copy(panel = null)
    }

    private suspend fun foodReviewed(): Boolean {
        val profile = api.getProfile()
        if (profile.contextReviews?.get("meals") == true) return true
        val current = _state.value
        val resume = current.panel ?: when {
            current.pending?.kind == "assign" -> "assign"
            current.pending?.request?.get("operation")?.asString == "replace" -> "replace"
            current.pending?.request?.get("operation")?.asString == "move" -> "move"
            else -> null
        }
        if (current.pending?.attempted != true) pending(null)
        _state.value = _state.value.copy(panel = null, needsFoodReview = true, contextReturnPanel = resume,
            recipes = emptyList(), error = null)
        return false
    }

    fun dismissFoodReview(saved: Boolean = false) {
        val resume = _state.value.contextReturnPanel
        _state.value = _state.value.copy(needsFoodReview = false, panel = resume, contextReturnPanel = null,
            notice = if (saved) "Household details saved. Review the dinner dates or change again." else _state.value.notice)
        if (saved) {
            if (resume == "replace") searchRecipes()
            refresh()
        }
    }

    fun acknowledgeOverlap(value: Boolean) { _state.value = _state.value.copy(overlapAcknowledged = value) }

    fun savePreview() {
        val change = _state.value.pending ?: return
        if (_state.value.working || (change.overlappingWeek != null && !_state.value.overlapAcknowledged && !change.attempted)) return
        _state.value = _state.value.copy(working = true, error = null)
        viewModelScope.launch {
            try {
                if (!change.attempted && !foodReviewed()) { _state.value = _state.value.copy(working = false); return@launch }
                pending(change.copy(attempted = true))
                val result = if (change.kind == "assign") api.saveMealWeek(change.commitBody())
                    else api.saveWeekEdit(requireNotNull(change.baseArtifactId), change.commitBody())
                require(result.artifact.id > 0 && result.artifact.payload.structuredMealPlan() != null)
                pending(null)
                saved["weekStart"] = result.startsOn
                _state.value = _state.value.copy(week = result, selectedStart = result.startsOn,
                    working = false, source = null, notice = "Week saved. Existing shopping trips keep their original lists.")
                refresh()
            } catch (e: CancellationException) { throw e }
            catch (e: Exception) {
                val conflict = e is HttpException && e.code() == 409
                if (conflict) pending(null)
                else if (e is HttpException && e.code() in 400..499) pending(change.copy(attempted = false))
                _state.value = _state.value.copy(working = false, conflict = conflict,
                    error = e.userMessage("Save isn't confirmed. Retry this same save to recover its result."))
            }
        }
    }
}
