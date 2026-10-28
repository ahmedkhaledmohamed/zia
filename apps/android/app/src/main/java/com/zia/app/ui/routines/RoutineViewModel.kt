package com.zia.app.ui.routines

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.google.gson.JsonObject
import com.zia.app.data.api.SseClient
import com.zia.app.data.api.SseEvent
import com.zia.app.data.api.models.AssistRequest
import com.zia.app.data.repository.ArtifactRepository
import com.zia.app.data.repository.RoutineRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

data class RoutineStep(
    val order: Int,
    val title: String,
    val description: String,
    val icon: String,
    val durationMinutes: Int
)

data class RoutineState(
    val isGenerating: Boolean = false,
    val streamingText: String = "",
    val planText: String = "",
    val finalData: JsonObject? = null,
    val steps: List<RoutineStep> = emptyList(),
    val isSaved: Boolean = false,
    val error: String? = null
)

data class RoutineRunState(
    val runId: Int? = null,
    val isRunning: Boolean = false,
    val currentStepIndex: Int = 0,
    val completedSteps: Set<Int> = emptySet(),
    val elapsedSeconds: Int = 0,
    val showCompletion: Boolean = false,
    val currentStreak: Int = 0
)

@HiltViewModel
class RoutineViewModel @Inject constructor(
    private val sseClient: SseClient,
    private val artifactRepository: ArtifactRepository,
    private val routineRepository: RoutineRepository
) : ViewModel() {

    private val _state = MutableStateFlow(RoutineState())
    val state: StateFlow<RoutineState> = _state.asStateFlow()

    private val _runState = MutableStateFlow(RoutineRunState())
    val runState: StateFlow<RoutineRunState> = _runState.asStateFlow()

    private var timerJob: Job? = null

    fun generate(routineType: String = "bedtime") {
        val prompt = when (routineType) {
            "bedtime" -> "Create a calming bedtime routine for my kids"
            "morning" -> "Create a morning routine for my kids"
            else -> "Create a $routineType routine for my kids"
        }
        val streaming = StringBuilder()

        _state.value = RoutineState(isGenerating = true)

        viewModelScope.launch {
            sseClient.postStream("/v1/assist/stream", AssistRequest(goal = prompt, mode = "routines")).collect { event ->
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
            val result = artifactRepository.createArtifact("bedtime_routine", "Bedtime Routine", data)
            if (result.isSuccess) _state.value = _state.value.copy(isSaved = true)
        }
    }

    // Run mode
    fun startRun(artifactId: Int, steps: List<RoutineStep>) {
        _state.value = _state.value.copy(steps = steps)
        _runState.value = RoutineRunState(isRunning = true)

        viewModelScope.launch {
            routineRepository.startRun(artifactId, "bedtime").onSuccess { response ->
                _runState.value = _runState.value.copy(runId = response.id)
            }
        }

        startTimer()
    }

    fun completeStep() {
        val rs = _runState.value
        val runId = rs.runId ?: return
        val stepOrder = rs.currentStepIndex

        val completed = rs.completedSteps + stepOrder
        val nextIndex = rs.currentStepIndex + 1

        viewModelScope.launch {
            routineRepository.completeStep(runId, stepOrder, rs.elapsedSeconds)
        }

        if (nextIndex >= _state.value.steps.size) {
            completeRun()
        } else {
            _runState.value = rs.copy(
                currentStepIndex = nextIndex,
                completedSteps = completed,
                elapsedSeconds = 0
            )
        }
    }

    fun skipStep() {
        val rs = _runState.value
        val nextIndex = rs.currentStepIndex + 1
        if (nextIndex >= _state.value.steps.size) {
            completeRun()
        } else {
            _runState.value = rs.copy(currentStepIndex = nextIndex, elapsedSeconds = 0)
        }
    }

    private fun completeRun() {
        val runId = _runState.value.runId
        timerJob?.cancel()

        viewModelScope.launch {
            if (runId != null) routineRepository.completeRun(runId)
            val stats = routineRepository.getStats().getOrNull()
            _runState.value = _runState.value.copy(
                isRunning = false,
                showCompletion = true,
                currentStreak = stats?.currentStreak ?: 0
            )
        }
    }

    fun dismissCompletion() {
        _runState.value = RoutineRunState()
    }

    private fun startTimer() {
        timerJob?.cancel()
        timerJob = viewModelScope.launch {
            while (true) {
                delay(1000)
                _runState.value = _runState.value.copy(elapsedSeconds = _runState.value.elapsedSeconds + 1)
            }
        }
    }
}
