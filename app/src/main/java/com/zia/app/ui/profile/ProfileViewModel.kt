package com.zia.app.ui.profile

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.zia.app.data.api.models.ProfileResponse
import com.zia.app.data.api.models.UsageSummaryResponse
import com.zia.app.data.api.ApiClient
import com.zia.app.data.repository.ArtifactRepository
import com.zia.app.data.repository.ProfileRepository
import com.zia.app.domain.AppSession
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

data class ProfileUiState(
    val isLoading: Boolean = true,
    val profile: ProfileResponse? = null,
    val usage: UsageSummaryResponse? = null,
    val savedCount: Int = 0,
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
            val profile = profileRepository.getProfile(forceRefresh = true).getOrNull()
            val artifacts = artifactRepository.getArtifacts().getOrDefault(emptyList())
            val usage = try { apiClient.getUsageSummary() } catch (_: Exception) { null }

            _uiState.value = ProfileUiState(
                isLoading = false,
                profile = profile,
                usage = usage,
                savedCount = artifacts.size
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
