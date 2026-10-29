package com.zia.app.ui.meals

import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.google.gson.JsonObject
import com.zia.app.data.api.SseClient
import com.zia.app.data.api.SseEvent
import com.zia.app.data.api.userMessage
import com.zia.app.data.api.models.*
import com.zia.app.data.repository.ArtifactRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import java.util.UUID
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

data class MealPlannerState(
    val selectedDays: Int = 5,
    val selectedServings: Int = 4,
    val selectedEffort: String = "balanced",
    val selectedCuisine: String = "mixed",
    val isExisting: Boolean = false,
    val isLoading: Boolean = false,
    val isGenerating: Boolean = false,
    val isSaving: Boolean = false,
    val streamingText: String = "",
    val planText: String = "",
    val finalData: JsonObject? = null,
    val mealPlan: StructuredMealPlan? = null,
    val savedArtifactId: Int? = null,
    val artifactTitle: String? = null,
    val artifactType: String = "meal_plan",
    val error: String? = null
)

@HiltViewModel
class MealPlannerViewModel @Inject constructor(
    private val sseClient: SseClient,
    private val artifactRepository: ArtifactRepository,
    private val savedStateHandle: SavedStateHandle
) : ViewModel() {
    private val _state = MutableStateFlow(MealPlannerState())
    val state: StateFlow<MealPlannerState> = _state.asStateFlow()
    private var generationJob: Job? = null
    private var loadJob: Job? = null
    private val artifactId get() = savedStateHandle.get<Int>("artifactId")?.takeIf { it > 0 }

    val daysOptions = listOf(3 to "3 days", 5 to "5 days", 7 to "Full week")
    val effortOptions = listOf("quick" to "Quick & Easy", "balanced" to "Balanced", "weekend" to "Weekend Cooking")
    val cuisineOptions = listOf("mixed" to "Mixed", "italian" to "Italian", "mexican" to "Mexican", "asian" to "Asian", "comfort" to "Comfort Food")

    init {
        if (artifactId != null) {
            _state.value = _state.value.copy(isExisting = true)
            load()
        }
    }

    fun load() {
        val id = artifactId ?: return
        loadJob?.cancel()
        loadJob = viewModelScope.launch {
            _state.value = _state.value.copy(isLoading = true, error = null)
            artifactRepository.getArtifact(id).onSuccess { artifact ->
                val plan = artifact.payload.structuredMealPlan()
                _state.value = _state.value.copy(isLoading = false, savedArtifactId = artifact.id,
                    artifactTitle = artifact.title, artifactType = artifact.artifactType,
                    finalData = artifact.payload, mealPlan = plan,
                    planText = artifact.payload.get("plan_text")?.takeIf { it.isJsonPrimitive }?.asString.orEmpty())
            }.onFailure {
                _state.value = _state.value.copy(isLoading = false, error = "Couldn't load this saved plan. Try again.")
            }
        }
    }

    fun setDays(days: Int) { if (!_state.value.isGenerating) _state.value = _state.value.copy(selectedDays = days) }
    fun setServings(servings: Int) { if (servings in 1..24) _state.value = _state.value.copy(selectedServings = servings) }
    fun setEffort(effort: String) { _state.value = _state.value.copy(selectedEffort = effort) }
    fun setCuisine(cuisine: String) { _state.value = _state.value.copy(selectedCuisine = cuisine) }

    fun newPlan() {
        if (_state.value.isSaving || _state.value.isGenerating || _state.value.isLoading) return
        savedStateHandle["artifactId"] = -1
        savedStateHandle["saveRequestId"] = UUID.randomUUID().toString()
        _state.value = MealPlannerState()
    }

    fun generate() {
        val s = _state.value
        if (s.isGenerating || s.isSaving || artifactId != null || s.finalData != null) return
        val prompt = "Plan ${s.selectedDays} days of ${s.selectedCuisine} dinners, ${s.selectedEffort} effort level"
        savedStateHandle["saveRequestId"] = UUID.randomUUID().toString()
        _state.value = s.copy(isGenerating = true, streamingText = "", planText = "", error = null)
        generationJob = viewModelScope.launch {
            try {
                sseClient.postStream("/v1/assist/stream", AssistRequest(goal = prompt, mode = "meals",
                    planDuration = s.selectedDays, servings = s.selectedServings)).collect { event ->
                    when (event) {
                        is SseEvent.Token -> _state.value = _state.value.copy(streamingText = _state.value.streamingText + event.text)
                        is SseEvent.Final -> {
                            val plan = event.data.structuredMealPlan()
                            if (plan == null) {
                                _state.value = _state.value.copy(isGenerating = false, error = "This response didn't include a complete meal plan. Try again.")
                            } else {
                                _state.value = _state.value.copy(isGenerating = false, mealPlan = plan,
                                    planText = event.data.get("plan_text")?.asString.orEmpty(), finalData = event.data)
                            }
                        }
                        is SseEvent.Error -> _state.value = _state.value.copy(isGenerating = false, error = event.message)
                        is SseEvent.QuotaExceeded -> _state.value = _state.value.copy(isGenerating = false, error = event.message)
                        is SseEvent.Refusal -> _state.value = _state.value.copy(isGenerating = false, error = event.reason)
                        else -> {}
                    }
                }
                if (_state.value.isGenerating) _state.value = _state.value.copy(isGenerating = false,
                    error = "The response ended before a complete plan arrived. Try again.")
            } catch (e: CancellationException) {
                throw e
            } catch (_: Exception) {
                _state.value = _state.value.copy(isGenerating = false, error = "Couldn't generate the plan. Try again.")
            }
        }
    }

    fun cancel() {
        generationJob?.cancel()
        _state.value = _state.value.copy(isGenerating = false, streamingText = "")
    }

    fun save(onSaved: (Int) -> Unit = {}) {
        val s = _state.value
        s.savedArtifactId?.let { onSaved(it); return }
        if (s.isSaving || s.isGenerating || s.mealPlan == null) return
        val requestId = savedStateHandle.get<String>("saveRequestId") ?: UUID.randomUUID().toString().also {
            savedStateHandle["saveRequestId"] = it
        }
        _state.value = s.copy(isSaving = true, error = null)
        viewModelScope.launch {
            try {
                val payload = requireNotNull(s.finalData).savedMealPayload()
                val saved = artifactRepository.createArtifact("meal_plan", "Meal plan — ${s.mealPlan.meals.size} dinners", payload, requestId).getOrThrow()
                check(saved.id > 0)
                savedStateHandle["artifactId"] = saved.id
                _state.value = _state.value.copy(isSaving = false, savedArtifactId = saved.id, artifactTitle = saved.title)
                onSaved(saved.id)
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                _state.value = _state.value.copy(isSaving = false, error = e.userMessage("Couldn't save this plan. Your plan is still here. Try again."))
            }
        }
    }
}
