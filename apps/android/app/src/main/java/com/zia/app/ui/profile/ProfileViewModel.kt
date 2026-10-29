package com.zia.app.ui.profile

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.zia.app.data.api.ApiClient
import com.zia.app.data.api.models.ProfileResponse
import com.zia.app.data.api.models.UsageSummaryResponse
import com.zia.app.data.repository.ArtifactRepository
import com.zia.app.data.repository.ProfileRepository
import com.zia.app.domain.AppSession
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

data class ProfileUiState(
    val isLoading: Boolean = true,
    val profile: ProfileResponse? = null,
    val usage: UsageSummaryResponse? = null,
    val savedCount: Int? = null,
    val profileError: String? = null,
    val usageError: String? = null,
    val showDeleteConfirm: Boolean = false
)

@HiltViewModel
class ProfileViewModel @Inject constructor(
    private val profileRepository: ProfileRepository,
    private val artifactRepository: ArtifactRepository,
    private val apiClient: ApiClient,
    private val appSession: AppSession
) : ViewModel() {

    private val _uiState = MutableStateFlow(ProfileUiState())
    val uiState: StateFlow<ProfileUiState> = _uiState.asStateFlow()

    init {
        loadProfile()
    }

    fun loadProfile() {
        viewModelScope.launch {
            _uiState.value = _uiState.value.copy(isLoading = true)
            val profile = profileRepository.getProfile(forceRefresh = true)
            val artifacts = artifactRepository.getArtifacts()
            val usage = try {
                Result.success(apiClient.getUsageSummary())
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                Result.failure(e)
            }

            _uiState.value = _uiState.value.copy(
                isLoading = false,
                profile = profile.getOrNull(),
                usage = usage.getOrNull(),
                savedCount = artifacts.getOrNull()?.size,
                profileError = if (profile.isFailure) "Couldn't load household details. Try again." else null,
                usageError = if (usage.isFailure) "Couldn't load usage. Try again." else null
            )
        }
    }

    fun signOut() {
        profileRepository.clearCache()
        appSession.signOut()
    }

    fun showDeleteConfirm() {
        _uiState.value = _uiState.value.copy(showDeleteConfirm = true)
    }

    fun dismissDeleteConfirm() {
        _uiState.value = _uiState.value.copy(showDeleteConfirm = false)
    }

    fun deleteAccount() {
        viewModelScope.launch {
            try {
                apiClient.deleteAccount()
                signOut()
            } catch (_: Exception) { }
        }
    }
}
