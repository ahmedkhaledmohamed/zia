package com.zia.app.ui.meals

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.google.gson.JsonObject
import com.zia.app.data.api.SseClient
import com.zia.app.data.api.SseEvent
import com.zia.app.data.api.models.AssistRequest
import com.zia.app.data.repository.ArtifactRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

data class MealPlannerState(
    val selectedDays: Int = 5,
    val selectedEffort: String = "balanced",
    val selectedCuisine: String = "mixed",
    val isGenerating: Boolean = false,
    val streamingText: String = "",
    val planText: String = "",
    val finalData: JsonObject? = null,
    val isSaved: Boolean = false,
    val error: String? = null
)

@HiltViewModel
class MealPlannerViewModel @Inject constructor(
    private val sseClient: SseClient,
    private val artifactRepository: ArtifactRepository
) : ViewModel() {

    private val _state = MutableStateFlow(MealPlannerState())
    val state: StateFlow<MealPlannerState> = _state.asStateFlow()

    val daysOptions = listOf(3 to "3 days", 5 to "5 days", 7 to "Full week")
    val effortOptions = listOf("quick" to "Quick & Easy", "balanced" to "Balanced", "weekend" to "Weekend Cooking")
    val cuisineOptions = listOf("mixed" to "Mixed", "italian" to "Italian", "mexican" to "Mexican", "asian" to "Asian", "comfort" to "Comfort Food")

    fun setDays(days: Int) { _state.value = _state.value.copy(selectedDays = days) }
    fun setEffort(effort: String) { _state.value = _state.value.copy(selectedEffort = effort) }
    fun setCuisine(cuisine: String) { _state.value = _state.value.copy(selectedCuisine = cuisine) }

    fun generate() {
        val s = _state.value
        val prompt = "Plan ${s.selectedDays} days of ${s.selectedCuisine} dinners, ${s.selectedEffort} effort level"
        val streaming = StringBuilder()

        _state.value = s.copy(isGenerating = true, streamingText = "", planText = "", finalData = null, isSaved = false, error = null)

        viewModelScope.launch {
            sseClient.postStream("/v1/assist/stream", AssistRequest(goal = prompt, mode = "meals")).collect { event ->
                when (event) {
                    is SseEvent.Token -> {
                        streaming.append(event.text)
                        _state.value = _state.value.copy(streamingText = streaming.toString())
                    }
                    is SseEvent.Final -> {
                        val planText = event.data.get("plan_text")?.asString ?: streaming.toString()
                        _state.value = _state.value.copy(
                            planText = planText,
                            streamingText = planText,
                            finalData = event.data,
                            isGenerating = false
                        )
                    }
                    is SseEvent.Done -> _state.value = _state.value.copy(isGenerating = false)
                    is SseEvent.Error -> _state.value = _state.value.copy(isGenerating = false, error = event.message)
                    is SseEvent.QuotaExceeded -> _state.value = _state.value.copy(isGenerating = false, error = event.message)
                    else -> {}
                }
            }
        }
    }

    fun cancel() {
        sseClient.cancel()
        _state.value = _state.value.copy(isGenerating = false)
    }

    fun save() {
        val data = _state.value.finalData ?: return
        viewModelScope.launch {
            val result = artifactRepository.createArtifact(
                artifactType = "meal_plan",
                title = "Meal Plan — ${_state.value.selectedDays} days",
                payload = data
            )
            if (result.isSuccess) {
                _state.value = _state.value.copy(isSaved = true)
            }
        }
    }
}
