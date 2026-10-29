package com.zia.app.ui.onboarding

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.zia.app.data.api.models.ProfileResponse
import com.zia.app.data.api.models.SetupStage
import com.zia.app.data.api.models.setupStages
import com.zia.app.data.api.models.SetupChild
import com.zia.app.data.api.models.householdDetails
import com.zia.app.data.api.models.setupPatch
import com.zia.app.data.repository.ProfileRepository
import com.zia.app.domain.AppSession
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

data class OnboardingState(
    val currentStep: Int = 0,
    val adultCount: Int = 1,
    val kids: List<SetupChild> = emptyList(),
    val allergies: List<String> = emptyList(),
    val avoidIngredients: List<String> = emptyList(),
    val exclusionsConfirmed: Boolean = false,
    val weekdayBedtime: String = "8:00 PM",
    val weekendBedtime: String = "8:30 PM",
    val firstPlanChoice: String? = null,
    val isLoading: Boolean = true,
    val isSaving: Boolean = false,
    val alreadyCompleted: Boolean = false,
    val error: String? = null
) {
    val stages: List<SetupStage> get() = setupStages(firstPlanChoice)
    val stage: SetupStage get() = stages[currentStep]
    val isLastStep: Boolean get() = currentStep == stages.lastIndex
}

@HiltViewModel
class OnboardingViewModel @Inject constructor(
    private val profileRepository: ProfileRepository,
    private val appSession: AppSession
) : ViewModel() {
    private val _state = MutableStateFlow(OnboardingState())
    val state: StateFlow<OnboardingState> = _state.asStateFlow()
    private var loadedProfile: ProfileResponse? = null

    init { load() }

    fun load() {
        viewModelScope.launch {
            _state.value = _state.value.copy(isLoading = true, error = null)
            try {
                val profile = profileRepository.getProfile(forceRefresh = true).getOrThrow()
                loadedProfile = profile
                if (profile.preferences?.get("onboarding_completed")?.let {
                        it.isJsonPrimitive && it.asJsonPrimitive.isBoolean && it.asBoolean
                    } == true) {
                    appSession.hasCompletedOnboarding = true
                    _state.value = _state.value.copy(isLoading = false, alreadyCompleted = true)
                    return@launch
                }
                val details = profile.householdDetails()
                val originals = profile.household?.get("kids")?.takeIf { it.isJsonArray }?.asJsonArray
                    ?.filter { it.isJsonObject }?.map { it.asJsonObject }
                _state.value = _state.value.copy(
                    adultCount = details.adultCount ?: 1,
                    kids = details.children.mapIndexed { index, child ->
                        SetupChild(child.name.orEmpty(), child.ageYears, originals?.getOrNull(index)?.deepCopy()
                            ?: com.google.gson.JsonObject())
                    },
                    allergies = details.allergies,
                    avoidIngredients = details.avoidIngredients,
                    weekdayBedtime = details.weekdayBedtime ?: "8:00 PM",
                    weekendBedtime = details.weekendBedtime ?: "8:30 PM",
                    isLoading = false
                )
            } catch (e: CancellationException) {
                throw e
            } catch (_: Exception) {
                loadedProfile = null
                _state.value = _state.value.copy(isLoading = false, error = "Couldn't load your family details. Retry before continuing.")
            }
        }
    }

    fun nextStep() {
        val s = _state.value
        if (s.isLoading || s.isSaving || loadedProfile == null) return
        if (s.stage == SetupStage.Choice && s.firstPlanChoice == null) return
        if (s.stage == SetupStage.Exclusions && !s.exclusionsConfirmed) {
            _state.value = s.copy(error = "Review ingredients to avoid before continuing, including if there are none.")
            return
        }
        if (s.stage == SetupStage.Household && (s.adultCount + s.kids.size !in 1..24 || s.kids.any { it.age == null || it.age !in 0..120 })) {
            _state.value = s.copy(error = "Add at least one household member and enter a valid age for each child.")
            return
        }
        if (!s.isLastStep) _state.value = s.copy(currentStep = s.currentStep + 1, error = null)
    }

    fun previousStep() {
        val s = _state.value
        if (!s.isSaving && s.currentStep > 0) _state.value = s.copy(currentStep = s.currentStep - 1, error = null)
    }

    fun setAdultCount(count: Int) {
        if (count in 0..24) _state.value = _state.value.copy(adultCount = count)
    }

    fun addKid() { _state.value = _state.value.copy(kids = _state.value.kids + SetupChild()) }

    fun updateKidName(index: Int, name: String) {
        _state.value = _state.value.copy(kids = _state.value.kids.mapIndexed { i, kid -> if (i == index) kid.copy(name = name) else kid })
    }

    fun updateKidAge(index: Int, age: String) {
        _state.value = _state.value.copy(kids = _state.value.kids.mapIndexed { i, kid -> if (i == index) kid.copy(age = age.toIntOrNull()) else kid })
    }

    fun removeKid(index: Int) { _state.value = _state.value.copy(kids = _state.value.kids.filterIndexed { i, _ -> i != index }) }

    fun toggleAllergy(allergy: String) {
        val current = _state.value.allergies
        _state.value = _state.value.copy(exclusionsConfirmed = false, allergies = if (current.any { it.equals(allergy, ignoreCase = true) })
            current.filterNot { it.equals(allergy, ignoreCase = true) } else current + allergy)
    }

    fun addExclusion(value: String) {
        val name = value.trim()
        if (name.isNotEmpty()) _state.value = _state.value.copy(exclusionsConfirmed = false,
            avoidIngredients = (_state.value.avoidIngredients + name).distinctBy { it.lowercase() })
    }

    fun removeAvoidIngredient(name: String) {
        _state.value = _state.value.copy(exclusionsConfirmed = false,
            avoidIngredients = _state.value.avoidIngredients.filterNot { it.equals(name, ignoreCase = true) })
    }

    fun confirmExclusions(confirmed: Boolean) { _state.value = _state.value.copy(exclusionsConfirmed = confirmed) }

    fun setBedtime(weekday: String? = null, weekend: String? = null) {
        _state.value = _state.value.copy(weekdayBedtime = weekday ?: _state.value.weekdayBedtime,
            weekendBedtime = weekend ?: _state.value.weekendBedtime)
    }

    fun selectFirstPlan(choice: String) {
        if (choice in listOf("meals", "routines", "chores") && !_state.value.isSaving) {
            _state.value = _state.value.copy(firstPlanChoice = choice, currentStep = 0, error = null)
        }
    }

    fun completeOnboarding(onSaved: () -> Unit) {
        val s = _state.value
        if (s.isSaving || s.isLoading || loadedProfile == null || !s.isLastStep || s.firstPlanChoice == null) return
        if (s.firstPlanChoice == "meals" && !s.exclusionsConfirmed) {
            _state.value = s.copy(error = "Review ingredients to avoid before saving.")
            return
        }
        _state.value = s.copy(isSaving = true, error = null)
        viewModelScope.launch {
            try {
                // Merge with the latest profile so unrelated preferences and schedule survive.
                val current = profileRepository.getProfile(forceRefresh = true).getOrThrow()
                val patch = current.setupPatch(s.adultCount, s.kids,
                    allergies = s.allergies.takeIf { s.firstPlanChoice == "meals" },
                    weekdayBedtime = s.weekdayBedtime.takeIf { s.firstPlanChoice == "routines" },
                    weekendBedtime = s.weekendBedtime.takeIf { s.firstPlanChoice == "routines" },
                    avoidIngredients = s.avoidIngredients.takeIf { s.firstPlanChoice == "meals" })
                val saved = profileRepository.updateProfile(patch).getOrThrow()
                check(saved.preferences?.get("onboarding_completed")?.let {
                    it.isJsonPrimitive && it.asJsonPrimitive.isBoolean && it.asBoolean
                } == true)
                appSession.hasCompletedOnboarding = true
                _state.value = _state.value.copy(isSaving = false)
                onSaved()
            } catch (e: CancellationException) {
                throw e
            } catch (_: IllegalArgumentException) {
                _state.value = _state.value.copy(isSaving = false,
                    error = "Some family details need review before setup can be saved. Check household members and exclusions.")
            } catch (_: Exception) {
                _state.value = _state.value.copy(isSaving = false,
                    error = "Your setup wasn't saved. Check your connection and try again. Your entries are still here.")
            }
        }
    }
}
