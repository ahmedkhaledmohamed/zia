import SwiftUI

// MARK: - Mock Message Model

struct ChatMessage: Identifiable {
    let id = UUID()
    let text: String
    let role: ChatBubbleRole
    let timestamp: Date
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
    @State private var statusMessage = ""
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

                        // Show loading indicator
                        if isLoading, !statusMessage.isEmpty {
                            HStack {
                                Text(statusMessage)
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
        statusMessage = ""
        errorMessage = nil

        // Stream response from backend
        assistClient.streamChat(
            goal: userGoal,
            onToken: { token in
                statusMessage = token
            },
            onFinal: { responseText in
                // Add assistant response
                let assistantMessage = ChatMessage(
                    text: responseText,
                    role: .assistant,
                    timestamp: Date()
                )
                messages.append(assistantMessage)
                isLoading = false
                statusMessage = ""
            },
            onError: { error in
                // Show error as assistant message
                let errorMsg = ChatMessage(
                    text: "I'm sorry, something went wrong. \(error)",
                    role: .assistant,
                    timestamp: Date()
                )
                messages.append(errorMsg)
                isLoading = false
                statusMessage = ""
            }
        )
    }
}

#Preview {
    NavigationStack {
        ChatView()
    }
}
