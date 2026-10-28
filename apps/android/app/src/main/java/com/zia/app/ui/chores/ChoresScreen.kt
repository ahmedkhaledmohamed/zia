package com.zia.app.ui.chores

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Bookmark
import androidx.compose.material.icons.filled.BookmarkBorder
import androidx.compose.material.icons.filled.Stop
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.google.gson.JsonObject
import com.zia.app.data.api.SseClient
import com.zia.app.data.api.SseEvent
import com.zia.app.data.api.models.AssistRequest
import com.zia.app.data.repository.ArtifactRepository
import com.zia.app.ui.components.DSButton
import com.zia.app.ui.components.DSButtonStyle
import com.zia.app.ui.theme.DS
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

data class ChoresState(
    val isGenerating: Boolean = false,
    val streamingText: String = "",
    val planText: String = "",
    val finalData: JsonObject? = null,
    val isSaved: Boolean = false,
    val error: String? = null
)

@HiltViewModel
class ChoresViewModel @Inject constructor(
    private val sseClient: SseClient,
    private val artifactRepository: ArtifactRepository
) : ViewModel() {

    private val _state = MutableStateFlow(ChoresState())
    val state: StateFlow<ChoresState> = _state.asStateFlow()

    fun generate() {
        val streaming = StringBuilder()
        _state.value = ChoresState(isGenerating = true)

        viewModelScope.launch {
            sseClient.postStream(
                "/v1/assist/stream",
                AssistRequest(goal = "Create a weekly chore chart for my family", mode = "chores")
            ).collect { event ->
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
            val result = artifactRepository.createArtifact("chore_schedule", "Weekly Chore Chart", data)
            if (result.isSuccess) _state.value = _state.value.copy(isSaved = true)
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ChoresScreen(
    onBack: () -> Unit = {},
    viewModel: ChoresViewModel = hiltViewModel()
) {
    val state by viewModel.state.collectAsState()

    Column(modifier = Modifier.fillMaxSize()) {
        TopAppBar(
            title = { Text("Chore Chart", style = DS.Typography.subtitle) },
            navigationIcon = {
                IconButton(onClick = onBack) {
                    Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back")
                }
            },
            actions = {
                if (state.finalData != null) {
                    IconButton(onClick = { viewModel.save() }) {
                        Icon(
                            if (state.isSaved) Icons.Default.Bookmark else Icons.Default.BookmarkBorder,
                            contentDescription = "Save",
                            tint = DS.Colors.featureChores
                        )
                    }
                }
            }
        )

        Column(
            modifier = Modifier
                .weight(1f)
                .verticalScroll(rememberScrollState())
                .padding(DS.Spacing.lg),
            verticalArrangement = Arrangement.spacedBy(DS.Spacing.lg)
        ) {
            if (state.planText.isEmpty() && !state.isGenerating) {
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(DS.Radius.md),
                    colors = CardDefaults.cardColors(containerColor = DS.Colors.featureChoresSoft)
                ) {
                    Column(modifier = Modifier.padding(DS.Spacing.xl)) {
                        Text("📋", style = DS.Typography.displayLarge)
                        Spacer(modifier = Modifier.height(DS.Spacing.md))
                        Text("Weekly Chore Chart", style = DS.Typography.subtitle, color = DS.Colors.featureChores)
                        Text(
                            "Fair distribution of tasks based on family members' ages and abilities.",
                            style = DS.Typography.body,
                            color = DS.Colors.textSecondary
                        )
                    }
                }
                DSButton(text = "Generate Chore Chart", onClick = { viewModel.generate() })
            }

            if (state.isGenerating || state.streamingText.isNotEmpty()) {
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(DS.Radius.md),
                    colors = CardDefaults.cardColors(containerColor = DS.Colors.featureChoresSoft)
                ) {
                    Column(modifier = Modifier.padding(DS.Spacing.lg)) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Text("📋 Chore Chart", style = DS.Typography.subtitle, color = DS.Colors.featureChores)
                            if (state.isGenerating) {
                                IconButton(onClick = { viewModel.cancel() }) {
                                    Icon(Icons.Default.Stop, contentDescription = "Stop", tint = DS.Colors.danger)
                                }
                            }
                        }
                        Spacer(modifier = Modifier.height(DS.Spacing.sm))
                        Text(state.streamingText, style = DS.Typography.body)
                        if (state.isGenerating) {
                            Spacer(modifier = Modifier.height(DS.Spacing.sm))
                            LinearProgressIndicator(modifier = Modifier.fillMaxWidth())
                        }
                    }
                }
            }

            if (state.planText.isNotEmpty() && !state.isGenerating) {
                DSButton(
                    text = "Regenerate",
                    onClick = { viewModel.generate() },
                    style = DSButtonStyle.Secondary
                )
            }
        }
    }
}
