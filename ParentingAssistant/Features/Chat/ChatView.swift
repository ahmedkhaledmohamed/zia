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
            text: "Hi! I'm your parenting assistant. I can help with meal planning, bedtime routines, chores, and more. What would you like help with today?",
            role: .assistant,
            timestamp: Date().addingTimeInterval(-300)
        ),
        ChatMessage(
            text: "I need help planning healthy dinners for this week. My kids are picky eaters.",
            role: .user,
            timestamp: Date().addingTimeInterval(-240)
        ),
        ChatMessage(
            text: "I'd be happy to help with that! To create the best meal plan for your family, could you tell me:\n\n1. How old are your kids?\n2. Any specific foods they don't like?\n3. Any allergies or dietary restrictions?",
            role: .assistant,
            timestamp: Date().addingTimeInterval(-180)
        ),
        ChatMessage(
            text: "My kids are 5 and 7. They don't like mushrooms or spicy food. No allergies.",
            role: .user,
            timestamp: Date().addingTimeInterval(-120)
        ),
        ChatMessage(
            text: "Perfect! I'll create a kid-friendly meal plan with no mushrooms or spicy ingredients. Give me a moment...",
            role: .assistant,
            timestamp: Date().addingTimeInterval(-60)
        )
    ]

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
                    }
                    .padding(DS.Spacing.md)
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
            .padding(DS.Spacing.md)
            .background(DS.Colors.surface)
            .shadow(color: Color.black.opacity(0.05), radius: 8, x: 0, y: -2)
        }
        .navigationTitle("AI Chat")
        .navigationBarTitleDisplayMode(.inline)
    }

    private func sendMessage() {
        guard !messageText.isEmpty else { return }

        // Add user message
        let userMessage = ChatMessage(
            text: messageText,
            role: .user,
            timestamp: Date()
        )
        messages.append(userMessage)
        messageText = ""

        // TODO: Step 24 - Wire to real /v1/assist/stream API
        // For now, simulate an assistant response
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.0) {
            let assistantMessage = ChatMessage(
                text: "I received your message! In Step 24, this will connect to the real API and stream responses.",
                role: .assistant,
                timestamp: Date()
            )
            messages.append(assistantMessage)
        }
    }
}

#Preview {
    NavigationStack {
        ChatView()
    }
}
