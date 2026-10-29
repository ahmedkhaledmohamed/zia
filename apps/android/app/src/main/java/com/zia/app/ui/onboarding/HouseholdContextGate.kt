package com.zia.app.ui.onboarding

import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.viewModelScope
import com.zia.app.data.api.models.HouseholdContextTask
import com.zia.app.data.repository.ProfileRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

/** Preserve the task composition and its existing draft beneath the review. */
@Composable
fun HouseholdContextGate(task: HouseholdContextTask, accountId: Int?, onBack: () -> Unit, content: @Composable () -> Unit) {
    val model: HouseholdContextGateViewModel = hiltViewModel(key = "context-check-$accountId-${task.name}")
    val state by model.state.collectAsState()
    val lifecycle = LocalLifecycleOwner.current.lifecycle
    DisposableEffect(lifecycle, model) {
        val observer = LifecycleEventObserver { _, event -> if (event == Lifecycle.Event.ON_RESUME) model.check(task) }
        lifecycle.addObserver(observer)
        onDispose { lifecycle.removeObserver(observer) }
    }
    LaunchedEffect(task) { model.check(task) }
    content()
    if (!state.ready || state.checking) Dialog(onDismissRequest = {}, properties = DialogProperties(
        dismissOnBackPress = false, dismissOnClickOutside = false, usePlatformDefaultWidth = false)) {
        Surface(Modifier.fillMaxSize()) {
            if (state.checking || state.error != null) Column(Modifier.fillMaxSize().padding(24.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
                if (state.checking) CircularProgressIndicator() else {
                    Text(state.error.orEmpty())
                    Button(onClick = { model.check(task) }) { Text("Retry household check") }
                }
                TextButton(onClick = onBack) { Text("Back") }
            } else HouseholdContextScreen(task, accountId, onBack, onSaved = { model.check(task) })
        }
    }
}

data class HouseholdContextCheck(val ready: Boolean = false, val checking: Boolean = true, val error: String? = null)

@HiltViewModel
class HouseholdContextGateViewModel @Inject constructor(private val profiles: ProfileRepository) : ViewModel() {
    private val _state = MutableStateFlow(HouseholdContextCheck())
    val state = _state.asStateFlow()
    private var inFlight = false
    fun check(task: HouseholdContextTask) {
        if (inFlight) return
        inFlight = true; _state.value = _state.value.copy(checking = true, error = null)
        viewModelScope.launch {
            try {
                val profile = profiles.getProfile(forceRefresh = true).getOrThrow()
                _state.value = HouseholdContextCheck(ready = profile.contextReviews?.get(task.name) == true, checking = false)
            } catch (e: CancellationException) { throw e }
            catch (_: Exception) { _state.value = HouseholdContextCheck(checking = false,
                error = "Couldn't verify your household details. Check your connection and retry.") }
            finally { inFlight = false }
        }
    }
}
