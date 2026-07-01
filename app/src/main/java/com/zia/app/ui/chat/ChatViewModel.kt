package com.zia.app.ui.chat

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.google.gson.JsonObject
import com.zia.app.data.api.ApiClient
import com.zia.app.data.api.SseClient
import com.zia.app.data.api.SseEvent
import com.zia.app.data.api.models.AssistRequest
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

data class ChatMessage(
    val id: String,
    val role: String,
    val content: String,
    val intent: String? = null,
    val artifactData: JsonObject? = null,
    val isStreaming: Boolean = false
)

data class ChatUiState(
    val messages: List<ChatMessage> = emptyList(),
    val isStreaming: Boolean = false,
    val conversationId: Int? = null,
    val error: String? = null,
    val quotaExceeded: String? = null
)

@HiltViewModel
class ChatViewModel @Inject constructor(
    private val sseClient: SseClient,
    private val apiClient: ApiClient
) : ViewModel() {

    private val _uiState = MutableStateFlow(ChatUiState())
    val uiState: StateFlow<ChatUiState> = _uiState.asStateFlow()

    private var streamingContent = StringBuilder()

    init {
        loadActiveConversation()
    }

    private fun loadActiveConversation() {
        viewModelScope.launch {
            try {
                val conversation = apiClient.getActiveConversation()
                _uiState.value = _uiState.value.copy(conversationId = conversation.id)

                val messages = apiClient.getMessages(conversation.id)
                _uiState.value = _uiState.value.copy(
                    messages = messages.map { msg ->
                        ChatMessage(
                            id = msg.id.toString(),
                            role = msg.role,
                            content = msg.content,
                            intent = msg.intent
                        )
                    }
                )
            } catch (_: Exception) { }
        }
    }

    fun sendMessage(text: String, mode: String? = null) {
        if (text.isBlank() || _uiState.value.isStreaming) return

        val userMessage = ChatMessage(
            id = "user-${System.nanoTime()}",
            role = "user",
            content = text
        )

        val assistantMessage = ChatMessage(
            id = "assistant-${System.nanoTime()}",
            role = "assistant",
            content = "",
            isStreaming = true
        )

        _uiState.value = _uiState.value.copy(
            messages = _uiState.value.messages + userMessage + assistantMessage,
            isStreaming = true,
            error = null,
            quotaExceeded = null
        )

        streamingContent.clear()

        val request = AssistRequest(
            goal = text,
            mode = mode,
            conversationId = _uiState.value.conversationId
        )

        viewModelScope.launch {
            sseClient.postStream("/v1/assist/stream", request).collect { event ->
                when (event) {
                    is SseEvent.Token -> {
                        streamingContent.append(event.text)
                        updateStreamingMessage(streamingContent.toString())
                    }
                    is SseEvent.Final -> {
                        val planText = event.data.get("plan_text")?.asString
                        if (planText != null) {
                            streamingContent.clear()
                            streamingContent.append(planText)
                        }
                        val conversationId = event.data.get("conversation_id")?.asInt
                        if (conversationId != null) {
                            _uiState.value = _uiState.value.copy(conversationId = conversationId)
                        }
                        finalizeStreamingMessage(
                            content = streamingContent.toString(),
                            intent = event.data.get("meta")?.asJsonObject?.get("intent")?.asString,
                            artifactData = event.data
                        )
                    }
                    is SseEvent.Done -> {
                        _uiState.value = _uiState.value.copy(isStreaming = false)
                        val conversationId = event.elapsedMs // done event also has conversation_id in some versions
                    }
                    is SseEvent.Error -> {
                        _uiState.value = _uiState.value.copy(
                            isStreaming = false,
                            error = event.message
                        )
                        removeStreamingMessage()
                    }
                    is SseEvent.Refusal -> {
                        finalizeStreamingMessage(content = event.reason)
                        _uiState.value = _uiState.value.copy(isStreaming = false)
                    }
                    is SseEvent.QuotaExceeded -> {
                        _uiState.value = _uiState.value.copy(
                            isStreaming = false,
                            quotaExceeded = event.message
                        )
                        removeStreamingMessage()
                    }
                    is SseEvent.Unauthorized -> {
                        _uiState.value = _uiState.value.copy(isStreaming = false)
                        removeStreamingMessage()
                    }
                    else -> { }
                }
            }
        }
    }

    fun cancelStream() {
        sseClient.cancel()
        _uiState.value = _uiState.value.copy(isStreaming = false)
        finalizeStreamingMessage(content = streamingContent.toString())
    }

    fun newConversation() {
        viewModelScope.launch {
            try {
                val conversation = apiClient.createConversation()
                _uiState.value = ChatUiState(conversationId = conversation.id)
            } catch (_: Exception) { }
        }
    }

    fun clearError() {
        _uiState.value = _uiState.value.copy(error = null, quotaExceeded = null)
    }

    private fun updateStreamingMessage(content: String) {
        val messages = _uiState.value.messages.toMutableList()
        val lastIndex = messages.lastIndex
        if (lastIndex >= 0 && messages[lastIndex].isStreaming) {
            messages[lastIndex] = messages[lastIndex].copy(content = content)
            _uiState.value = _uiState.value.copy(messages = messages)
        }
    }

    private fun finalizeStreamingMessage(
        content: String,
        intent: String? = null,
        artifactData: JsonObject? = null
    ) {
        val messages = _uiState.value.messages.toMutableList()
        val lastIndex = messages.lastIndex
        if (lastIndex >= 0 && messages[lastIndex].isStreaming) {
            messages[lastIndex] = messages[lastIndex].copy(
                content = content,
                intent = intent,
                artifactData = artifactData,
                isStreaming = false
            )
            _uiState.value = _uiState.value.copy(messages = messages)
        }
    }

    private fun removeStreamingMessage() {
        val messages = _uiState.value.messages.toMutableList()
        if (messages.isNotEmpty() && messages.last().isStreaming) {
            messages.removeAt(messages.lastIndex)
            _uiState.value = _uiState.value.copy(messages = messages)
        }
    }
}
