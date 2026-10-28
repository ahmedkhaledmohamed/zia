package com.zia.app.ui.home

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.zia.app.data.api.models.BriefingResponse
import com.zia.app.data.api.models.RoutineStatsResponse
import com.zia.app.data.api.models.SuggestionResponse
import com.zia.app.data.repository.BriefingRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.async
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

data class HomeUiState(
    val isLoading: Boolean = true,
    val briefing: BriefingResponse? = null,
    val routineStats: RoutineStatsResponse? = null,
    val suggestions: List<SuggestionResponse> = emptyList(),
    val greeting: String = "Good morning"
)

@HiltViewModel
class HomeViewModel @Inject constructor(
    private val briefingRepository: BriefingRepository
) : ViewModel() {

    private val _uiState = MutableStateFlow(HomeUiState())
    val uiState: StateFlow<HomeUiState> = _uiState.asStateFlow()

    init {
        loadDashboard()
    }

    fun loadDashboard() {
        viewModelScope.launch {
            _uiState.value = _uiState.value.copy(isLoading = true, greeting = timeBasedGreeting())

            val briefingDeferred = async { briefingRepository.getDailyBriefing() }
            val statsDeferred = async { briefingRepository.getRoutineStats() }
            val suggestionsDeferred = async { briefingRepository.getSuggestions() }

            _uiState.value = _uiState.value.copy(
                isLoading = false,
                briefing = briefingDeferred.await().getOrNull(),
                routineStats = statsDeferred.await().getOrNull(),
                suggestions = suggestionsDeferred.await().getOrDefault(emptyList())
            )
        }
    }

    private fun timeBasedGreeting(): String {
        val hour = java.util.Calendar.getInstance().get(java.util.Calendar.HOUR_OF_DAY)
        return when {
            hour < 12 -> "Good morning"
            hour < 17 -> "Good afternoon"
            else -> "Good evening"
        }
    }
}
