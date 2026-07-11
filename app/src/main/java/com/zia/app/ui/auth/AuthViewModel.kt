package com.zia.app.ui.auth

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.zia.app.data.api.ApiClient
import com.zia.app.data.api.models.GoogleSignInRequest
import com.zia.app.domain.AppSession
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

data class AuthUiState(
    val isLoading: Boolean = false,
    val error: String? = null
)

@HiltViewModel
class AuthViewModel @Inject constructor(
    private val apiClient: ApiClient,
    private val appSession: AppSession
) : ViewModel() {

    private val _uiState = MutableStateFlow(AuthUiState())
    val uiState: StateFlow<AuthUiState> = _uiState.asStateFlow()

    fun onGoogleIdToken(idToken: String) {
        viewModelScope.launch {
            _uiState.value = AuthUiState(isLoading = true)
            try {
                val response = apiClient.signInWithGoogle(GoogleSignInRequest(idToken))
                appSession.signIn(response.userId, response.jwt)
            } catch (e: Exception) {
                _uiState.value = AuthUiState(error = e.message ?: "Sign in failed")
            }
        }
    }

    fun onSignInError(message: String) {
        _uiState.value = AuthUiState(error = message)
    }

    fun clearError() {
        _uiState.value = _uiState.value.copy(error = null)
    }
}
