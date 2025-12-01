import SwiftUI

// MARK: - Chat Message Model

struct ChatMessage: Identifiable {
    let id: UUID
    var text: String  // Mutable for streaming updates
    let role: ChatBubbleRole
    let timestamp: Date
    var isStreaming: Bool  // Track if message is still being streamed

    init(id: UUID = UUID(), text: String, role: ChatBubbleRole, timestamp: Date = Date(), isStreaming: Bool = false) {
        self.id = id
        self.text = text
        self.role = role
        self.timestamp = timestamp
        self.isStreaming = isStreaming
    }
}

// MARK: - ChatView

struct ChatView: View {
    @State private var messageText = ""
    @State private var messages: [ChatMessage] = [
        ChatMessage(
            text: "Hi! I'm your parenting assistant. Ask me anything about meals, routines, or daily chaos.",
            role: .assistant,
            timestamp: Date()
        )
    ]
    @State private var isLoading = false
    @State private var streamingMessageId: UUID?  // Track which message is currently streaming
    @State private var errorMessage: String?
    @StateObject private var assistClient = AssistClient()

    var body: some View {
        VStack(spacing: 0) {
            // Chat Messages
            ScrollViewReader { proxy in
                ScrollView {
                    LazyVStack(spacing: DS.Spacing.md) {
                        ForEach(messages) { message in
                            ChatBubble(
                                text: message.text,
                                role: message.role,
                                timestamp: message.timestamp
                            )
                            .id(message.id)
                        }

                        // Show typing indicator when loading but no streaming message yet
                        if isLoading, streamingMessageId == nil {
                            HStack {
                                ProgressView()
                                    .scaleEffect(0.8)
                                    .padding(.trailing, DS.Spacing.xs)
                                Text("Thinking...")
                                    .font(DS.Typography.bodySmall)
                                    .foregroundColor(DS.Colors.textSecondary)
                                    .italic()
                                Spacer()
                            }
                            .padding(.horizontal, DS.Spacing.lg)
                        }
                    }
                    .padding(DS.Spacing.lg)
                }
                .background(DS.Colors.background)
                .onChange(of: messages.count) { _, _ in
                    if let lastMessage = messages.last {
                        withAnimation {
                            proxy.scrollTo(lastMessage.id, anchor: .bottom)
                        }
                    }
                }
            }

            // Input Bar
            HStack(spacing: DS.Spacing.sm) {
                TextField("Type your message...", text: $messageText)
                    .font(DS.Typography.bodyMedium)
                    .padding(.horizontal, DS.Spacing.md)
                    .padding(.vertical, DS.Spacing.sm)
                    .background(DS.Colors.surface)
                    .cornerRadius(DS.Radius.pill)
                    .overlay(
                        RoundedRectangle(cornerRadius: DS.Radius.pill)
                            .stroke(DS.Colors.border, lineWidth: 1)
                    )

                Button(action: sendMessage) {
                    Image(systemName: "arrow.up.circle.fill")
                        .font(.system(size: 32))
                        .foregroundColor(messageText.isEmpty ? DS.Colors.textTertiary : DS.Colors.primary)
                }
                .disabled(messageText.isEmpty)
            }
            .padding(DS.Spacing.lg)
            .background(DS.Colors.surface)
            .shadow(color: Color.black.opacity(0.05), radius: 8, x: 0, y: -2)
        }
        .navigationTitle("AI Chat")
        .navigationBarTitleDisplayMode(.inline)
    }

    private func sendMessage() {
        guard !messageText.isEmpty, !isLoading else { return }

        let userGoal = messageText

        // Add user message
        let userMessage = ChatMessage(
            text: userGoal,
            role: .user,
            timestamp: Date()
        )
        messages.append(userMessage)
        messageText = ""

        // Start loading state
        isLoading = true
        streamingMessageId = nil
        errorMessage = nil

        // Stream response from backend with real-time token display
        assistClient.streamChatWithTokens(
            goal: userGoal,
            onToken: { token in
                // Check if we already have a streaming message
                if let streamId = streamingMessageId,
                   let index = messages.firstIndex(where: { $0.id == streamId }) {
                    // Append token to existing streaming message
                    messages[index].text += token
                } else {
                    // Create new streaming message with first token
                    let newMessageId = UUID()
                    let streamingMessage = ChatMessage(
                        id: newMessageId,
                        text: token,
                        role: .assistant,
                        timestamp: Date(),
                        isStreaming: true
                    )
                    messages.append(streamingMessage)
                    streamingMessageId = newMessageId
                }
            },
            onFinal: { responseText in
                // Mark streaming as complete
                if let streamId = streamingMessageId,
                   let index = messages.firstIndex(where: { $0.id == streamId }) {
                    // Update with final text (in case postcheck modified it)
                    messages[index].text = responseText
                    messages[index].isStreaming = false
                } else {
                    // Fallback: add complete message if no streaming happened
                    let assistantMessage = ChatMessage(
                        text: responseText,
                        role: .assistant,
                        timestamp: Date()
                    )
                    messages.append(assistantMessage)
                }
                isLoading = false
                streamingMessageId = nil
            },
            onError: { error in
                // Remove incomplete streaming message if any
                if let streamId = streamingMessageId {
                    messages.removeAll { $0.id == streamId }
                }
                // Show error as assistant message
                let errorMsg = ChatMessage(
                    text: "I'm sorry, something went wrong. \(error)",
                    role: .assistant,
                    timestamp: Date()
                )
                messages.append(errorMsg)
                isLoading = false
                streamingMessageId = nil
            }
        )
    }
}

#Preview {
    NavigationStack {
        ChatView()
    }
}
