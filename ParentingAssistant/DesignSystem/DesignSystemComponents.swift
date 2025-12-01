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

// MARK: - FeatureHeaderView

/// Shared header component for vertical flow screens (Meal Planner, Bedtime, Chores)
struct FeatureHeaderView: View {
    let icon: String
    let iconColor: Color
    let title: String
    let subtitle: String

    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.md) {
            // Icon badge
            ZStack {
                Circle()
                    .fill(iconColor.opacity(0.15))
                    .frame(width: 56, height: 56)

                Image(systemName: icon)
                    .font(.system(size: 24))
                    .foregroundColor(iconColor)
            }

            // Title and subtitle
            VStack(alignment: .leading, spacing: DS.Spacing.xs) {
                Text(title)
                    .font(DS.Typography.title.font)
                    .foregroundColor(DS.Colors.textPrimary)

                Text(subtitle)
                    .font(DS.Typography.body.font)
                    .foregroundColor(DS.Colors.textSecondary)
            }
        }
        .padding(.top, DS.Spacing.lg)
    }
}

// MARK: - FeatureEmptyStateView

/// Consistent empty state for vertical flow screens
struct FeatureEmptyStateView: View {
    let icon: String
    let iconColor: Color
    let title: String
    let description: String
    let buttonTitle: String
    let buttonIcon: String
    let isLoading: Bool
    let action: () -> Void

    var body: some View {
        VStack(spacing: DS.Spacing.xl) {
            // Large icon
            ZStack {
                Circle()
                    .fill(iconColor.opacity(0.1))
                    .frame(width: 100, height: 100)

                Image(systemName: icon)
                    .font(.system(size: 44))
                    .foregroundColor(iconColor)
            }

            // Text content
            VStack(spacing: DS.Spacing.sm) {
                Text(title)
                    .font(DS.Typography.titleMedium)
                    .foregroundColor(DS.Colors.textPrimary)
                    .multilineTextAlignment(.center)

                Text(description)
                    .font(DS.Typography.body.font)
                    .foregroundColor(DS.Colors.textSecondary)
                    .multilineTextAlignment(.center)
                    .lineLimit(3)
            }
            .padding(.horizontal, DS.Spacing.lg)

            // Generate button
            DSButton(
                buttonTitle,
                icon: buttonIcon,
                style: .primary
            ) {
                action()
            }
            .disabled(isLoading)
            .padding(.horizontal, DS.Spacing.lg)
        }
        .frame(maxWidth: .infinity)
        .padding(.vertical, DS.Spacing.xl)
    }
}

// MARK: - PresetChip

/// A selectable chip for preset options
struct PresetChip: View {
    let label: String
    let isSelected: Bool
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            Text(label)
                .font(DS.Typography.labelMedium)
                .foregroundColor(isSelected ? .white : DS.Colors.textPrimary)
                .padding(.horizontal, DS.Spacing.md)
                .padding(.vertical, DS.Spacing.sm)
                .background(isSelected ? DS.Colors.primary : DS.Colors.surface)
                .cornerRadius(DS.Radius.pill)
                .overlay(
                    RoundedRectangle(cornerRadius: DS.Radius.pill)
                        .stroke(isSelected ? DS.Colors.primary : DS.Colors.border, lineWidth: 1)
                )
        }
        .buttonStyle(.plain)
    }
}

// MARK: - PresetChipGroup

/// A horizontal scrolling group of preset chips with a label
struct PresetChipGroup<T: Hashable>: View {
    let label: String
    let options: [(value: T, label: String)]
    @Binding var selection: T

    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            Text(label)
                .font(DS.Typography.labelMedium)
                .foregroundColor(DS.Colors.textSecondary)

            ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: DS.Spacing.sm) {
                    ForEach(options, id: \.value) { option in
                        PresetChip(
                            label: option.label,
                            isSelected: selection == option.value
                        ) {
                            selection = option.value
                        }
                    }
                }
            }
        }
    }
}

// MARK: - PresetSection

/// Container for preset options with consistent styling
struct PresetSection: View {
    let title: String
    let content: AnyView

    init<Content: View>(title: String, @ViewBuilder content: () -> Content) {
        self.title = title
        self.content = AnyView(content())
    }

    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.md) {
            Text(title)
                .font(DS.Typography.titleSmall)
                .foregroundColor(DS.Colors.textPrimary)

            content
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
    }
}

// MARK: - Previews

#Preview("FeatureHeaderView") {
    VStack(spacing: DS.Spacing.xl) {
        FeatureHeaderView(
            icon: "fork.knife",
            iconColor: DS.Colors.badgeFresh,
            title: "Meal Planner",
            subtitle: "Plan delicious meals for your family"
        )

        FeatureHeaderView(
            icon: "moon.fill",
            iconColor: DS.Colors.badgeSleep,
            title: "Bedtime Routine",
            subtitle: "Create a calming routine for peaceful nights"
        )
    }
    .padding()
    .background(DS.Colors.background)
}

#Preview("FeatureEmptyStateView") {
    FeatureEmptyStateView(
        icon: "fork.knife",
        iconColor: DS.Colors.badgeFresh,
        title: "No Meal Plan Yet",
        description: "Generate a personalized meal plan with kid-friendly recipes and a shopping list.",
        buttonTitle: "Generate Meal Plan",
        buttonIcon: "sparkles",
        isLoading: false
    ) {}
    .background(DS.Colors.background)
}

#Preview("PresetChips") {
    struct PreviewWrapper: View {
        @State private var selectedDays = 5
        @State private var selectedEffort = "balanced"

        var body: some View {
            VStack(spacing: DS.Spacing.lg) {
                PresetChipGroup(
                    label: "Number of Days",
                    options: [(3, "3 days"), (5, "5 days"), (7, "7 days")],
                    selection: $selectedDays
                )

                PresetChipGroup(
                    label: "Effort Level",
                    options: [
                        ("quick", "Quick & Easy"),
                        ("balanced", "Balanced"),
                        ("weekend", "Weekend Cooking")
                    ],
                    selection: $selectedEffort
                )
            }
            .padding()
            .background(DS.Colors.background)
        }
    }
    return PreviewWrapper()
}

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
