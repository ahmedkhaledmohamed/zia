package com.zia.app.ui.chat

import androidx.compose.foundation.background
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Send
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Stop
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import com.zia.app.ui.components.VoiceInputButton
import com.zia.app.ui.theme.DS

private val missionChips = listOf(
    "🍽️ Plan dinner" to "Plan dinners for this week",
    "🌙 Bedtime routine" to "Create a bedtime routine for my kids",
    "📋 Chore chart" to "Make a weekly chore chart",
    "🛒 Grocery list" to "Make a grocery list from my meal plan",
    "📅 Weekly review" to "How did our family do this week?"
)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ChatScreen(viewModel: ChatViewModel = hiltViewModel()) {
    val uiState by viewModel.uiState.collectAsState()
    var inputText by remember { mutableStateOf("") }
    val listState = rememberLazyListState()

    LaunchedEffect(uiState.messages.size) {
        if (uiState.messages.isNotEmpty()) {
            listState.animateScrollToItem(uiState.messages.lastIndex)
        }
    }

    Column(modifier = Modifier.fillMaxSize()) {
        // Top bar
        TopAppBar(
            title = { Text("Chat", style = DS.Typography.subtitle) },
            actions = {
                IconButton(onClick = { viewModel.newConversation() }) {
                    Icon(Icons.Default.Add, contentDescription = "New chat")
                }
            }
        )

        // Error banner
        uiState.error?.let { error ->
            Surface(
                modifier = Modifier.fillMaxWidth(),
                color = DS.Colors.danger.copy(alpha = 0.1f)
            ) {
                Text(
                    text = error,
                    modifier = Modifier.padding(DS.Spacing.md),
                    color = DS.Colors.danger,
                    style = DS.Typography.caption
                )
            }
        }

        // Messages
        LazyColumn(
            state = listState,
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth()
                .padding(horizontal = DS.Spacing.lg),
            verticalArrangement = Arrangement.spacedBy(DS.Spacing.sm)
        ) {
            item { Spacer(modifier = Modifier.height(DS.Spacing.sm)) }

            items(uiState.messages, key = { it.id }) { message ->
                ChatBubble(message = message)
            }

            if (uiState.isStreaming && uiState.messages.lastOrNull()?.content?.isEmpty() == true) {
                item {
                    Row(
                        modifier = Modifier.padding(DS.Spacing.sm),
                        horizontalArrangement = Arrangement.spacedBy(DS.Spacing.xs)
                    ) {
                        CircularProgressIndicator(
                            modifier = Modifier.size(16.dp),
                            strokeWidth = 2.dp
                        )
                        Text("Thinking...", style = DS.Typography.caption, color = DS.Colors.textTertiary)
                    }
                }
            }

            item { Spacer(modifier = Modifier.height(DS.Spacing.sm)) }
        }

        // Mission chips (show when no messages or not streaming)
        if (uiState.messages.isEmpty() || (!uiState.isStreaming && uiState.messages.size <= 2)) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .horizontalScroll(rememberScrollState())
                    .padding(horizontal = DS.Spacing.lg, vertical = DS.Spacing.sm),
                horizontalArrangement = Arrangement.spacedBy(DS.Spacing.sm)
            ) {
                missionChips.forEach { (label, prompt) ->
                    SuggestionChip(
                        onClick = {
                            viewModel.sendMessage(prompt)
                        },
                        label = { Text(label, style = DS.Typography.labelMedium) },
                        shape = RoundedCornerShape(DS.Radius.pill)
                    )
                }
            }
        }

        // Input bar
        Surface(
            modifier = Modifier.fillMaxWidth(),
            shadowElevation = 8.dp
        ) {
            Row(
                modifier = Modifier
                    .padding(horizontal = DS.Spacing.lg, vertical = DS.Spacing.md)
                    .imePadding(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(DS.Spacing.sm)
            ) {
                OutlinedTextField(
                    value = inputText,
                    onValueChange = { inputText = it },
                    modifier = Modifier.weight(1f),
                    placeholder = { Text("Ask Zia anything...") },
                    singleLine = false,
                    maxLines = 4,
                    keyboardOptions = KeyboardOptions(imeAction = ImeAction.Send),
                    keyboardActions = KeyboardActions(onSend = {
                        if (inputText.isNotBlank() && !uiState.isStreaming) {
                            viewModel.sendMessage(inputText)
                            inputText = ""
                        }
                    }),
                    shape = RoundedCornerShape(DS.Radius.lg)
                )

                VoiceInputButton(
                    onResult = { text ->
                        inputText = text
                        if (text.isNotBlank() && !uiState.isStreaming) {
                            viewModel.sendMessage(text)
                            inputText = ""
                        }
                    }
                )

                if (uiState.isStreaming) {
                    IconButton(onClick = { viewModel.cancelStream() }) {
                        Icon(Icons.Default.Stop, contentDescription = "Stop", tint = DS.Colors.danger)
                    }
                } else {
                    IconButton(
                        onClick = {
                            if (inputText.isNotBlank()) {
                                viewModel.sendMessage(inputText)
                                inputText = ""
                            }
                        },
                        enabled = inputText.isNotBlank()
                    ) {
                        Icon(
                            Icons.AutoMirrored.Filled.Send,
                            contentDescription = "Send",
                            tint = if (inputText.isNotBlank()) DS.Colors.primaryButton else DS.Colors.textTertiary
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun ChatBubble(message: ChatMessage) {
    val isUser = message.role == "user"

    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = if (isUser) Arrangement.End else Arrangement.Start
    ) {
        Box(
            modifier = Modifier
                .widthIn(max = 300.dp)
                .clip(
                    RoundedCornerShape(
                        topStart = DS.Radius.lg,
                        topEnd = DS.Radius.lg,
                        bottomStart = if (isUser) DS.Radius.lg else DS.Spacing.xs,
                        bottomEnd = if (isUser) DS.Spacing.xs else DS.Radius.lg
                    )
                )
                .background(if (isUser) DS.Colors.userBubble else DS.Colors.assistantBubble)
                .padding(horizontal = DS.Spacing.lg, vertical = DS.Spacing.md)
        ) {
            Text(
                text = message.content,
                style = DS.Typography.body,
                color = if (isUser) {
                    androidx.compose.ui.graphics.Color.White
                } else {
                    DS.Colors.textPrimary
                }
            )
        }
    }
}
