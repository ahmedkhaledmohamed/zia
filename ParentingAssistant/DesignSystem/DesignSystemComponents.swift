import SwiftUI

// MARK: - DSButton

enum DSButtonStyle {
    case primary
    case secondary
    case ghost
}

struct DSButton: View {
    let title: String
    let icon: String?
    let style: DSButtonStyle
    let action: () -> Void

    init(
        _ title: String,
        icon: String? = nil,
        style: DSButtonStyle = .primary,
        action: @escaping () -> Void
    ) {
        self.title = title
        self.icon = icon
        self.style = style
        self.action = action
    }

    var body: some View {
        Button(action: action) {
            HStack(spacing: DS.Spacing.xs) {
                if let icon = icon {
                    Image(systemName: icon)
                }
                Text(title)
                    .font(DS.Typography.labelLarge)
            }
            .frame(maxWidth: .infinity)
            .padding(.horizontal, DS.Spacing.md)
            .padding(.vertical, DS.Spacing.sm)
            .background(backgroundColor)
            .foregroundColor(foregroundColor)
            .cornerRadius(DS.Radius.md)
            .overlay(
                RoundedRectangle(cornerRadius: DS.Radius.md)
                    .stroke(borderColor, lineWidth: style == .secondary ? 1.5 : 0)
            )
        }
    }

    private var backgroundColor: Color {
        switch style {
        case .primary: return DS.Colors.primary
        case .secondary: return DS.Colors.surface
        case .ghost: return Color.clear
        }
    }

    private var foregroundColor: Color {
        switch style {
        case .primary: return .white
        case .secondary: return DS.Colors.primary
        case .ghost: return DS.Colors.primary
        }
    }

    private var borderColor: Color {
        switch style {
        case .primary, .ghost: return Color.clear
        case .secondary: return DS.Colors.primary
        }
    }
}

// MARK: - DSCard

struct DSCard<Content: View>: View {
    let title: String?
    let subtitle: String?
    let content: Content

    init(
        title: String? = nil,
        subtitle: String? = nil,
        @ViewBuilder content: () -> Content
    ) {
        self.title = title
        self.subtitle = subtitle
        self.content = content()
    }

    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            if let title = title {
                Text(title)
                    .font(DS.Typography.titleMedium)
                    .foregroundColor(DS.Colors.textPrimary)
            }

            if let subtitle = subtitle {
                Text(subtitle)
                    .font(DS.Typography.bodyMedium)
                    .foregroundColor(DS.Colors.textSecondary)
            }

            content
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.lg)
        .shadow(color: Color.black.opacity(0.05), radius: 8, x: 0, y: 2)
    }
}

// MARK: - ChatBubble

enum ChatBubbleRole {
    case user
    case assistant
}

struct ChatBubble: View {
    let text: String
    let role: ChatBubbleRole
    let timestamp: Date?

    init(text: String, role: ChatBubbleRole, timestamp: Date? = nil) {
        self.text = text
        self.role = role
        self.timestamp = timestamp
    }

    var body: some View {
        HStack {
            if role == .user {
                Spacer(minLength: 40)
            }

            VStack(alignment: role == .user ? .trailing : .leading, spacing: DS.Spacing.xxs) {
                Text(text)
                    .font(DS.Typography.bodyMedium)
                    .foregroundColor(textColor)
                    .padding(.horizontal, DS.Spacing.md)
                    .padding(.vertical, DS.Spacing.sm)
                    .background(backgroundColor)
                    .cornerRadius(DS.Radius.md)

                if let timestamp = timestamp {
                    Text(timestamp, style: .time)
                        .font(DS.Typography.labelSmall)
                        .foregroundColor(DS.Colors.textTertiary)
                        .padding(.horizontal, DS.Spacing.xs)
                }
            }

            if role == .assistant {
                Spacer(minLength: 40)
            }
        }
    }

    private var backgroundColor: Color {
        switch role {
        case .user: return DS.Colors.userBubble
        case .assistant: return DS.Colors.assistantBubble
        }
    }

    private var textColor: Color {
        switch role {
        case .user: return .white
        case .assistant: return DS.Colors.textPrimary
        }
    }
}

// MARK: - Previews

#Preview("DSButton Styles") {
    VStack(spacing: DS.Spacing.md) {
        DSButton("Primary Button", icon: "star.fill", style: .primary) {}
        DSButton("Secondary Button", icon: "heart", style: .secondary) {}
        DSButton("Ghost Button", icon: "hand.wave", style: .ghost) {}
    }
    .padding()
    .background(DS.Colors.background)
}

#Preview("DSCard") {
    DSCard(title: "Card Title", subtitle: "This is a subtitle") {
        Text("Card content goes here. This can be any SwiftUI view.")
            .font(DS.Typography.bodyMedium)
            .foregroundColor(DS.Colors.textSecondary)
    }
    .padding()
    .background(DS.Colors.background)
}

#Preview("ChatBubble") {
    VStack(spacing: DS.Spacing.md) {
        ChatBubble(
            text: "Hi! I need help planning meals for this week.",
            role: .user,
            timestamp: Date()
        )

        ChatBubble(
            text: "I'd be happy to help! What are your dietary preferences and any allergies I should know about?",
            role: .assistant,
            timestamp: Date()
        )
    }
    .padding()
    .background(DS.Colors.background)
}
