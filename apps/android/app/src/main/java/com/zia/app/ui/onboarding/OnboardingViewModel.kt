package com.zia.app.ui.onboarding

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.google.gson.Gson
import com.google.gson.JsonArray
import com.google.gson.JsonObject
import com.zia.app.data.api.models.ProfilePatch
import com.zia.app.data.repository.ProfileRepository
import com.zia.app.domain.AppSession
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

data class KidEntry(
    val name: String = "",
    val age: Int = 3
)

data class OnboardingState(
    val currentStep: Int = 0,
    val kids: List<KidEntry> = listOf(KidEntry()),
    val allergies: List<String> = emptyList(),
    val weekdayBedtime: String = "8:00 PM",
    val weekendBedtime: String = "8:30 PM",
    val firstPlanChoice: String? = null,
    val isSaving: Boolean = false
)

@HiltViewModel
class OnboardingViewModel @Inject constructor(
    private val profileRepository: ProfileRepository,
    private val appSession: AppSession,
    private val gson: Gson
) : ViewModel() {

    private val _state = MutableStateFlow(OnboardingState())
    val state: StateFlow<OnboardingState> = _state.asStateFlow()

    fun nextStep() {
        val current = _state.value.currentStep
        if (current < 4) {
            _state.value = _state.value.copy(currentStep = current + 1)
            if (current == 1) syncKidsToBackend()
            if (current == 2) syncAllergiesToBackend()
            if (current == 3) syncBedtimeToBackend()
        }
    }

    fun previousStep() {
        val current = _state.value.currentStep
        if (current > 0) {
            _state.value = _state.value.copy(currentStep = current - 1)
        }
    }

    fun addKid() {
        _state.value = _state.value.copy(kids = _state.value.kids + KidEntry())
    }

    fun updateKid(index: Int, name: String? = null, age: Int? = null) {
        val kids = _state.value.kids.toMutableList()
        if (index < kids.size) {
            kids[index] = kids[index].copy(
                name = name ?: kids[index].name,
                age = age ?: kids[index].age
            )
            _state.value = _state.value.copy(kids = kids)
        }
    }

    fun removeKid(index: Int) {
        if (_state.value.kids.size > 1) {
            _state.value = _state.value.copy(kids = _state.value.kids.toMutableList().also { it.removeAt(index) })
        }
    }

    fun toggleAllergy(allergy: String) {
        val current = _state.value.allergies.toMutableList()
        if (current.contains(allergy)) current.remove(allergy) else current.add(allergy)
        _state.value = _state.value.copy(allergies = current)
    }

    fun setBedtime(weekday: String? = null, weekend: String? = null) {
        _state.value = _state.value.copy(
            weekdayBedtime = weekday ?: _state.value.weekdayBedtime,
            weekendBedtime = weekend ?: _state.value.weekendBedtime
        )
    }

    fun selectFirstPlan(choice: String) {
        _state.value = _state.value.copy(firstPlanChoice = choice)
    }

    fun completeOnboarding() {
        viewModelScope.launch {
            _state.value = _state.value.copy(isSaving = true)
            val preferences = JsonObject().apply { addProperty("onboarding_completed", true) }
            profileRepository.updateProfile(ProfilePatch(preferences = preferences))
            appSession.hasCompletedOnboarding = true
            _state.value = _state.value.copy(isSaving = false)
        }
    }

    private fun syncKidsToBackend() {
        viewModelScope.launch {
            val household = JsonObject().apply {
                addProperty("adults", 1)
                val kidsArray = JsonArray()
                _state.value.kids.filter { it.name.isNotBlank() }.forEach { kid ->
                    kidsArray.add(JsonObject().apply {
                        addProperty("name", kid.name)
                        addProperty("age", kid.age)
                    })
                }
                add("kids", kidsArray)
            }
            profileRepository.updateProfile(ProfilePatch(household = household))
        }
    }

    private fun syncAllergiesToBackend() {
        viewModelScope.launch {
            val prefs = JsonObject().apply {
                val allergyArray = JsonArray()
                _state.value.allergies.forEach { allergyArray.add(it) }
                add("allergies", allergyArray)
            }
            profileRepository.updateProfile(ProfilePatch(preferences = prefs))
        }
    }

    private fun syncBedtimeToBackend() {
        viewModelScope.launch {
            val schedule = JsonObject().apply {
                addProperty("weekday_bedtime", _state.value.weekdayBedtime)
                addProperty("weekend_bedtime", _state.value.weekendBedtime)
            }
            profileRepository.updateProfile(ProfilePatch(schedule = schedule))
        }
    }
}
