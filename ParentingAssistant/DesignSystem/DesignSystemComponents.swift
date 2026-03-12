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
                        .foregroundColor(foregroundColor)
                }
                Text(title)
                    .font(DS.Typography.labelLarge)
                    .foregroundColor(foregroundColor)
            }
            .frame(maxWidth: .infinity)
            .padding(.horizontal, DS.Spacing.md)
            .padding(.vertical, DS.Spacing.sm)
            .background(backgroundColor)
            .cornerRadius(DS.Radius.md)
            .overlay(
                RoundedRectangle(cornerRadius: DS.Radius.md)
                    .stroke(borderColor, lineWidth: style == .secondary ? 1.5 : 0)
            )
        }
        .buttonStyle(.plain)
    }

    private var backgroundColor: Color {
        switch style {
        case .primary: return DS.Colors.primaryButton
        case .secondary: return DS.Colors.surface
        case .ghost: return Color.clear
        }
    }

    private var foregroundColor: Color {
        switch style {
        case .primary: return .white
        case .secondary: return DS.Colors.primaryButton
        case .ghost: return DS.Colors.primaryButton
        }
    }

    private var borderColor: Color {
        switch style {
        case .primary, .ghost: return Color.clear
        case .secondary: return DS.Colors.primaryButton
        }
    }
}

// MARK: - DSCard

struct DSCard<Content: View>: View {
    let icon: String?
    let iconColor: Color?
    let title: String?
    let subtitle: String?
    let content: Content

    init(
        icon: String? = nil,
        iconColor: Color? = nil,
        title: String? = nil,
        subtitle: String? = nil,
        @ViewBuilder content: () -> Content
    ) {
        self.icon = icon
        self.iconColor = iconColor
        self.title = title
        self.subtitle = subtitle
        self.content = content()
    }

    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            // Header with optional icon
            if icon != nil || title != nil || subtitle != nil {
                HStack(spacing: DS.Spacing.sm) {
                    if let icon = icon {
                        ZStack {
                            Circle()
                                .fill((iconColor ?? DS.Colors.primary).opacity(0.15))
                                .frame(width: 36, height: 36)

                            Image(systemName: icon)
                                .font(.system(size: 16))
                                .foregroundColor(iconColor ?? DS.Colors.primary)
                        }
                    }

                    VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                        if let title = title {
                            Text(title)
                                .font(DS.Typography.titleMedium)
                                .foregroundColor(DS.Colors.textPrimary)
                        }

                        if let subtitle = subtitle {
                            Text(subtitle)
                                .font(DS.Typography.bodySmall)
                                .foregroundColor(DS.Colors.textSecondary)
                        }
                    }
                }
            }

            content
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
        .shadow(color: Color.black.opacity(0.05), radius: 8, x: 0, y: 2)
    }
}

// MARK: - DSSummaryRow

/// A standardized tappable row with icon, title, subtitle, optional badge, and chevron
struct DSSummaryRow: View {
    let icon: String
    let iconColor: Color
    let title: String
    let subtitle: String?
    let badge: String?
    let showChevron: Bool
    let action: () -> Void

    init(
        icon: String,
        iconColor: Color = DS.Colors.primary,
        title: String,
        subtitle: String? = nil,
        badge: String? = nil,
        showChevron: Bool = true,
        action: @escaping () -> Void
    ) {
        self.icon = icon
        self.iconColor = iconColor
        self.title = title
        self.subtitle = subtitle
        self.badge = badge
        self.showChevron = showChevron
        self.action = action
    }

    var body: some View {
        Button(action: action) {
            HStack(spacing: DS.Spacing.md) {
                // Icon badge
                ZStack {
                    Circle()
                        .fill(iconColor.opacity(0.15))
                        .frame(width: 44, height: 44)

                    Image(systemName: icon)
                        .font(.system(size: 20))
                        .foregroundColor(iconColor)
                }

                // Content
                VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                    Text(title)
                        .font(DS.Typography.labelLarge)
                        .foregroundColor(DS.Colors.textPrimary)
                        .lineLimit(1)

                    if let subtitle = subtitle {
                        Text(subtitle)
                            .font(DS.Typography.caption.font)
                            .foregroundColor(DS.Colors.textSecondary)
                            .lineLimit(1)
                    }
                }

                Spacer()

                // Optional badge
                if let badge = badge {
                    Text(badge)
                        .font(DS.Typography.labelSmall)
                        .foregroundColor(DS.Colors.primary)
                        .padding(.horizontal, DS.Spacing.sm)
                        .padding(.vertical, DS.Spacing.xxs)
                        .background(DS.Colors.primary.opacity(0.1))
                        .cornerRadius(DS.Radius.sm)
                }

                // Chevron
                if showChevron {
                    Image(systemName: "chevron.right")
                        .font(.system(size: 14, weight: .medium))
                        .foregroundColor(DS.Colors.textTertiary)
                }
            }
            .padding(DS.Spacing.md)
            .background(DS.Colors.surface)
            .cornerRadius(DS.Radius.md)
            .shadow(color: Color.black.opacity(0.03), radius: 4, x: 0, y: 2)
        }
        .buttonStyle(.plain)
    }
}

// MARK: - DSSettingsRow

/// A compact settings row for use inside cards (no background, with dividers)
struct DSSettingsRow<Accessory: View>: View {
    let icon: String
    let title: String
    let subtitle: String?
    let accessory: Accessory

    init(
        icon: String,
        title: String,
        subtitle: String? = nil,
        @ViewBuilder accessory: () -> Accessory
    ) {
        self.icon = icon
        self.title = title
        self.subtitle = subtitle
        self.accessory = accessory()
    }

    var body: some View {
        HStack(spacing: DS.Spacing.md) {
            Image(systemName: icon)
                .foregroundColor(DS.Colors.textSecondary)
                .font(.system(size: 18, weight: .medium))
                .frame(width: 24)

            VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                Text(title)
                    .font(DS.Typography.bodyMedium)
                    .foregroundColor(DS.Colors.textPrimary)

                if let subtitle = subtitle {
                    Text(subtitle)
                        .font(DS.Typography.labelSmall)
                        .foregroundColor(DS.Colors.textSecondary)
                }
            }

            Spacer()

            accessory
        }
        .padding(.vertical, DS.Spacing.xs)
    }
}

// MARK: - DSSettingsRowChevron

/// Simple chevron accessory for navigation rows
struct DSSettingsRowChevron: View {
    var body: some View {
        Image(systemName: "chevron.right")
            .font(.system(size: 14))
            .foregroundColor(DS.Colors.textTertiary)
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

// MARK: - DSFeatureHeader

/// Simple header component for guided ritual screens (Meal Planner, Bedtime, Chores)
/// Shows title and subtitle without icon for a clean, focused look
struct DSFeatureHeader: View {
    let title: String
    let subtitle: String

    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.xs) {
            Text(title)
                .font(DS.Typography.displayMedium)
                .foregroundColor(DS.Colors.textPrimary)
            Text(subtitle)
                .font(DS.Typography.bodyLarge)
                .foregroundColor(DS.Colors.textSecondary)
        }
        .padding(.top, DS.Spacing.md)
    }
}

// MARK: - FeatureHeaderView

/// Shared header component for vertical flow screens (Meal Planner, Bedtime, Chores)
/// Includes icon for visual emphasis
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
                .background(isSelected ? DS.Colors.primaryButton : DS.Colors.surface)
                .cornerRadius(DS.Radius.pill)
                .overlay(
                    RoundedRectangle(cornerRadius: DS.Radius.pill)
                        .stroke(isSelected ? DS.Colors.primaryButton : DS.Colors.border, lineWidth: 1)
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

// MARK: - DSMissionChip

/// A mission chip for agent-driven entry points
/// Pill-shaped button with icon, title, and optional subtitle - looks like a first-class AI action
struct DSMissionChip: View {
    let icon: String
    let iconColor: Color
    let title: String
    let subtitle: String?
    let action: () -> Void

    init(
        icon: String,
        iconColor: Color = DS.Colors.primary,
        title: String,
        subtitle: String? = nil,
        action: @escaping () -> Void
    ) {
        self.icon = icon
        self.iconColor = iconColor
        self.title = title
        self.subtitle = subtitle
        self.action = action
    }

    var body: some View {
        Button(action: action) {
            HStack(spacing: DS.Spacing.sm) {
                // Icon with colored background
                ZStack {
                    Circle()
                        .fill(iconColor.opacity(0.15))
                        .frame(width: 36, height: 36)

                    Image(systemName: icon)
                        .font(.system(size: 16))
                        .foregroundColor(iconColor)
                }

                // Title and optional subtitle
                VStack(alignment: .leading, spacing: 2) {
                    Text(title)
                        .font(DS.Typography.labelLarge)
                        .foregroundColor(DS.Colors.textPrimary)

                    if let subtitle = subtitle {
                        Text(subtitle)
                            .font(DS.Typography.caption.font)
                            .foregroundColor(DS.Colors.textSecondary)
                            .lineLimit(1)
                    }
                }

                // Chevron to indicate action
                Image(systemName: "chevron.right")
                    .font(.system(size: 12, weight: .medium))
                    .foregroundColor(DS.Colors.textTertiary)
            }
            .padding(.horizontal, DS.Spacing.md)
            .padding(.vertical, DS.Spacing.sm)
            .background(DS.Colors.surface)
            .cornerRadius(DS.Radius.lg)
            .shadow(color: Color.black.opacity(0.05), radius: 4, x: 0, y: 2)
        }
        .buttonStyle(MissionChipButtonStyle(iconColor: iconColor))
    }
}

/// Custom button style for mission chips that doesn't interfere with ScrollView gestures
struct MissionChipButtonStyle: ButtonStyle {
    let iconColor: Color

    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .overlay(
                RoundedRectangle(cornerRadius: DS.Radius.lg)
                    .stroke(configuration.isPressed ? iconColor : iconColor.opacity(0.3), lineWidth: configuration.isPressed ? 2 : 1)
            )
            .scaleEffect(configuration.isPressed ? 0.98 : 1.0)
            .animation(.easeInOut(duration: 0.1), value: configuration.isPressed)
    }
}

// MARK: - DSCreateCard

/// Large tappable card for primary actions (e.g., "Plan meals", "Bedtime help")
/// Designed to be prominent entry points in the Create section
struct DSCreateCard: View {
    let icon: String
    let iconColor: Color
    let title: String
    let subtitle: String
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            HStack(spacing: DS.Spacing.md) {
                // Icon badge
                ZStack {
                    Circle()
                        .fill(iconColor.opacity(0.15))
                        .frame(width: 52, height: 52)

                    Image(systemName: icon)
                        .font(.system(size: 24))
                        .foregroundColor(iconColor)
                }

                // Content
                VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                    Text(title)
                        .font(DS.Typography.titleSmall)
                        .foregroundColor(DS.Colors.textPrimary)

                    Text(subtitle)
                        .font(DS.Typography.bodySmall)
                        .foregroundColor(DS.Colors.textSecondary)
                        .lineLimit(2)
                }

                Spacer()

                // Chevron
                Image(systemName: "chevron.right")
                    .font(.system(size: 16, weight: .medium))
                    .foregroundColor(DS.Colors.textTertiary)
            }
            .padding(DS.Spacing.md)
            .background(DS.Colors.surface)
            .cornerRadius(DS.Radius.md)
            .shadow(color: Color.black.opacity(0.05), radius: 8, x: 0, y: 2)
        }
        .buttonStyle(.plain)
    }
}

// MARK: - DSAgentCell

/// Compact grid cell for the "Ask Zia" agent grid on the home screen
struct DSAgentCell: View {
    let icon: String
    let iconColor: Color
    let title: String
    let subtitle: String
    var isLocked: Bool = false
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                // Icon circle with optional lock badge
                ZStack(alignment: .topTrailing) {
                    ZStack {
                        Circle()
                            .fill(iconColor.opacity(isLocked ? 0.08 : 0.15))
                            .frame(width: 36, height: 36)

                        Image(systemName: icon)
                            .font(.system(size: 16))
                            .foregroundColor(iconColor.opacity(isLocked ? 0.5 : 1))
                    }

                    if isLocked {
                        Text("Plus")
                            .font(.system(size: 8, weight: .bold))
                            .foregroundColor(.white)
                            .padding(.horizontal, 4)
                            .padding(.vertical, 1)
                            .background(Color(hex: "#F59E0B"))
                            .cornerRadius(DS.Radius.pill)
                            .offset(x: 6, y: -4)
                    }
                }

                // Title
                HStack(spacing: 4) {
                    Text(title)
                        .font(DS.Typography.labelLarge)
                        .foregroundColor(isLocked ? DS.Colors.textSecondary : DS.Colors.textPrimary)
                        .lineLimit(1)

                    if isLocked {
                        Image(systemName: "lock.fill")
                            .font(.system(size: 10))
                            .foregroundColor(DS.Colors.textTertiary)
                    }
                }

                // Subtitle
                Text(subtitle)
                    .font(DS.Typography.caption.font)
                    .foregroundColor(DS.Colors.textSecondary)
                    .lineLimit(1)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(DS.Spacing.md)
            .background(DS.Colors.surface)
            .cornerRadius(DS.Radius.md)
            .shadow(color: Color.black.opacity(0.03), radius: 4, x: 0, y: 2)
        }
        .buttonStyle(.plain)
    }
}

// MARK: - DSEmptyStateView

/// Generic empty state view for screens with no content
struct DSEmptyStateView: View {
    let icon: String
    let title: String
    let message: String
    let actionTitle: String?
    let action: (() -> Void)?

    init(
        icon: String,
        title: String,
        message: String,
        actionTitle: String? = nil,
        action: (() -> Void)? = nil
    ) {
        self.icon = icon
        self.title = title
        self.message = message
        self.actionTitle = actionTitle
        self.action = action
    }

    var body: some View {
        VStack(spacing: DS.Spacing.lg) {
            // Icon
            Image(systemName: icon)
                .font(.system(size: 56))
                .foregroundColor(DS.Colors.textTertiary)

            // Text content
            VStack(spacing: DS.Spacing.sm) {
                Text(title)
                    .font(DS.Typography.titleMedium)
                    .foregroundColor(DS.Colors.textPrimary)
                    .multilineTextAlignment(.center)

                Text(message)
                    .font(DS.Typography.body.font)
                    .foregroundColor(DS.Colors.textSecondary)
                    .multilineTextAlignment(.center)
                    .lineLimit(3)
            }
            .padding(.horizontal, DS.Spacing.xl)

            // Optional action button
            if let actionTitle = actionTitle, let action = action {
                DSButton(actionTitle, icon: nil, style: .primary) {
                    action()
                }
                .padding(.horizontal, DS.Spacing.xl)
            }
        }
        .frame(maxWidth: .infinity)
        .padding(.vertical, DS.Spacing.xxl)
    }
}

// MARK: - DSErrorBannerView

/// Consistent error banner with optional retry action
struct DSErrorBannerView: View {
    let message: String
    let retry: (() -> Void)?

    init(message: String, retry: (() -> Void)? = nil) {
        self.message = message
        self.retry = retry
    }

    var body: some View {
        HStack(spacing: DS.Spacing.sm) {
            Image(systemName: "exclamationmark.triangle.fill")
                .foregroundColor(DS.Colors.error)
                .font(.system(size: 18))

            Text(message)
                .font(DS.Typography.bodyMedium)
                .foregroundColor(DS.Colors.textPrimary)
                .lineLimit(2)

            Spacer()

            if let retry = retry {
                Button("Retry") {
                    retry()
                }
                .font(DS.Typography.labelMedium)
                .foregroundColor(DS.Colors.primary)
            }
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.error.opacity(0.1))
        .cornerRadius(DS.Radius.md)
    }
}

// MARK: - DSSuccessBannerView

/// Consistent success banner for confirmations
struct DSSuccessBannerView: View {
    let message: String

    var body: some View {
        HStack(spacing: DS.Spacing.sm) {
            Image(systemName: "checkmark.circle.fill")
                .foregroundColor(DS.Colors.success)
                .font(.system(size: 18))

            Text(message)
                .font(DS.Typography.bodyMedium)
                .foregroundColor(DS.Colors.textPrimary)
                .lineLimit(2)

            Spacer()
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.success.opacity(0.1))
        .cornerRadius(DS.Radius.md)
    }
}

// MARK: - DSLoadingCardView

/// Loading indicator card with optional message
struct DSLoadingCardView: View {
    let message: String?

    init(message: String? = nil) {
        self.message = message
    }

    var body: some View {
        HStack(spacing: DS.Spacing.md) {
            ProgressView()
                .progressViewStyle(CircularProgressViewStyle(tint: DS.Colors.primary))

            if let message = message {
                Text(message)
                    .font(DS.Typography.bodyMedium)
                    .foregroundColor(DS.Colors.textSecondary)
                    .italic()
            }

            Spacer()
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
    }
}

// MARK: - DSLoadingView

/// Full-screen loading indicator
struct DSLoadingView: View {
    let message: String?

    init(message: String? = nil) {
        self.message = message
    }

    var body: some View {
        VStack(spacing: DS.Spacing.md) {
            ProgressView()
                .progressViewStyle(CircularProgressViewStyle(tint: DS.Colors.primary))
                .scaleEffect(1.2)

            if let message = message {
                Text(message)
                    .font(DS.Typography.body.font)
                    .foregroundColor(DS.Colors.textSecondary)
            }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(DS.Colors.background)
    }
}

// MARK: - DSFeedbackButtons

/// Feedback state for thumbs up/down interactions
enum DSFeedbackState: Equatable {
    case none
    case thumbsUp
    case thumbsDown
}

/// Inline thumbs up/down feedback buttons
/// Shows after AI responses to collect user feedback
struct DSFeedbackButtons: View {
    let onThumbsUp: () -> Void
    let onThumbsDown: () -> Void
    var currentFeedback: DSFeedbackState = .none
    var isSubmitting: Bool = false

    var body: some View {
        HStack(spacing: DS.Spacing.md) {
            // Thumbs up button
            Button(action: onThumbsUp) {
                HStack(spacing: DS.Spacing.xs) {
                    Image(systemName: currentFeedback == .thumbsUp ? "hand.thumbsup.fill" : "hand.thumbsup")
                        .font(.system(size: 16))
                    if currentFeedback == .thumbsUp {
                        Text("Helpful")
                            .font(DS.Typography.labelSmall)
                    }
                }
                .foregroundColor(thumbsUpColor)
                .padding(.horizontal, DS.Spacing.sm)
                .padding(.vertical, DS.Spacing.xs)
                .background(currentFeedback == .thumbsUp ? DS.Colors.success.opacity(0.15) : Color.clear)
                .cornerRadius(DS.Radius.sm)
            }
            .disabled(isSubmitting)

            // Thumbs down button
            Button(action: {
                onThumbsDown()
                // M0.3: Record negative feedback for review prompt suppression
                ReviewManager.shared.recordEvent(.negativeFeedback)
            }) {
                HStack(spacing: DS.Spacing.xs) {
                    Image(systemName: currentFeedback == .thumbsDown ? "hand.thumbsdown.fill" : "hand.thumbsdown")
                        .font(.system(size: 16))
                    if currentFeedback == .thumbsDown {
                        Text("Not helpful")
                            .font(DS.Typography.labelSmall)
                    }
                }
                .foregroundColor(thumbsDownColor)
                .padding(.horizontal, DS.Spacing.sm)
                .padding(.vertical, DS.Spacing.xs)
                .background(currentFeedback == .thumbsDown ? DS.Colors.error.opacity(0.15) : Color.clear)
                .cornerRadius(DS.Radius.sm)
            }
            .disabled(isSubmitting)

            if isSubmitting {
                ProgressView()
                    .progressViewStyle(CircularProgressViewStyle(tint: DS.Colors.textTertiary))
                    .scaleEffect(0.8)
            }
        }
    }

    private var thumbsUpColor: Color {
        switch currentFeedback {
        case .thumbsUp: return DS.Colors.success
        case .thumbsDown: return DS.Colors.textTertiary
        case .none: return DS.Colors.textSecondary
        }
    }

    private var thumbsDownColor: Color {
        switch currentFeedback {
        case .thumbsDown: return DS.Colors.error
        case .thumbsUp: return DS.Colors.textTertiary
        case .none: return DS.Colors.textSecondary
        }
    }
}

// MARK: - DSFeedbackReasonSheet

/// Sheet for collecting optional reason for feedback
struct DSFeedbackReasonSheet: View {
    let feedbackType: DSFeedbackState
    let reasonTags: [String]
    let onSubmit: (String?, [String]) -> Void
    let onDismiss: () -> Void

    @State private var selectedTags: Set<String> = []
    @State private var customReason: String = ""
    @FocusState private var isReasonFocused: Bool

    var body: some View {
        NavigationView {
            ScrollView {
                VStack(alignment: .leading, spacing: DS.Spacing.lg) {
                    // Header
                    VStack(alignment: .leading, spacing: DS.Spacing.xs) {
                        Text(headerTitle)
                            .font(DS.Typography.titleMedium)
                            .foregroundColor(DS.Colors.textPrimary)

                        Text("Your feedback helps us improve suggestions for your family.")
                            .font(DS.Typography.bodyMedium)
                            .foregroundColor(DS.Colors.textSecondary)
                    }

                    // Reason tags
                    if !reasonTags.isEmpty {
                        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                            Text("What could be better?")
                                .font(DS.Typography.labelMedium)
                                .foregroundColor(DS.Colors.textSecondary)

                            FlowLayout(spacing: DS.Spacing.sm) {
                                ForEach(reasonTags, id: \.self) { tag in
                                    ReasonTagButton(
                                        tag: formatTag(tag),
                                        isSelected: selectedTags.contains(tag)
                                    ) {
                                        if selectedTags.contains(tag) {
                                            selectedTags.remove(tag)
                                        } else {
                                            selectedTags.insert(tag)
                                        }
                                    }
                                }
                            }
                        }
                    }

                    // Custom reason text field
                    VStack(alignment: .leading, spacing: DS.Spacing.xs) {
                        Text("Tell us more (optional)")
                            .font(DS.Typography.labelMedium)
                            .foregroundColor(DS.Colors.textSecondary)

                        TextEditor(text: $customReason)
                            .font(DS.Typography.bodyMedium)
                            .frame(minHeight: 80)
                            .padding(DS.Spacing.sm)
                            .background(DS.Colors.surface)
                            .cornerRadius(DS.Radius.md)
                            .overlay(
                                RoundedRectangle(cornerRadius: DS.Radius.md)
                                    .stroke(DS.Colors.border, lineWidth: 1)
                            )
                            .focused($isReasonFocused)
                    }

                    // Submit button
                    DSButton("Submit Feedback", icon: "paperplane.fill", style: .primary) {
                        onSubmit(
                            customReason.isEmpty ? nil : customReason,
                            Array(selectedTags)
                        )
                    }
                    .padding(.top, DS.Spacing.sm)

                    // Skip button
                    Button("Skip") {
                        onDismiss()
                    }
                    .font(DS.Typography.labelMedium)
                    .foregroundColor(DS.Colors.textSecondary)
                    .frame(maxWidth: .infinity)
                }
                .padding(DS.Spacing.lg)
            }
            .background(DS.Colors.background)
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button(action: onDismiss) {
                        Image(systemName: "xmark")
                            .foregroundColor(DS.Colors.textSecondary)
                    }
                }
            }
        }
    }

    private var headerTitle: String {
        switch feedbackType {
        case .thumbsUp: return "Thanks for the feedback!"
        case .thumbsDown: return "Help us improve"
        case .none: return "Share your feedback"
        }
    }

    private func formatTag(_ tag: String) -> String {
        // Convert snake_case to Title Case
        tag.replacingOccurrences(of: "_", with: " ").capitalized
    }
}

/// Button for selecting reason tags
private struct ReasonTagButton: View {
    let tag: String
    let isSelected: Bool
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            Text(tag)
                .font(DS.Typography.labelSmall)
                .foregroundColor(isSelected ? .white : DS.Colors.textPrimary)
                .padding(.horizontal, DS.Spacing.sm)
                .padding(.vertical, DS.Spacing.xs)
                .background(isSelected ? DS.Colors.primaryButton : DS.Colors.surface)
                .cornerRadius(DS.Radius.pill)
                .overlay(
                    RoundedRectangle(cornerRadius: DS.Radius.pill)
                        .stroke(isSelected ? DS.Colors.primaryButton : DS.Colors.border, lineWidth: 1)
                )
        }
        .buttonStyle(.plain)
    }
}

// Note: FlowLayout is defined in OnboardingFlowView.swift and shared across the app

/// A compact horizontal scrolling row of suggestion pills
struct DSSuggestionPill: View {
    let suggestion: Suggestion
    let onTap: () -> Void

    var body: some View {
        Button(action: onTap) {
            HStack(spacing: DS.Spacing.xs) {
                Image(systemName: suggestion.icon)
                    .font(.system(size: 14))
                    .foregroundColor(suggestionColor)

                Text(suggestion.title)
                    .font(DS.Typography.labelSmall)
                    .foregroundColor(DS.Colors.textPrimary)
                    .lineLimit(1)
            }
            .padding(.horizontal, DS.Spacing.sm)
            .padding(.vertical, DS.Spacing.xs)
            .background(suggestionColor.opacity(0.1))
            .cornerRadius(DS.Radius.pill)
            .overlay(
                RoundedRectangle(cornerRadius: DS.Radius.pill)
                    .stroke(suggestionColor.opacity(0.3), lineWidth: 1)
            )
        }
        .buttonStyle(.plain)
    }

    private var suggestionColor: Color {
        Color(hex: suggestion.color)
    }
}

// MARK: - Previews

#Preview {
    VStack(spacing: DS.Spacing.xl) {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            Text("No feedback yet:")
                .font(DS.Typography.labelSmall)
                .foregroundColor(DS.Colors.textSecondary)
            DSFeedbackButtons(onThumbsUp: {}, onThumbsDown: {})
        }

        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            Text("Thumbs up selected:")
                .font(DS.Typography.labelSmall)
                .foregroundColor(DS.Colors.textSecondary)
            DSFeedbackButtons(
                onThumbsUp: {},
                onThumbsDown: {},
                currentFeedback: .thumbsUp
            )
        }

        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            Text("Thumbs down selected:")
                .font(DS.Typography.labelSmall)
                .foregroundColor(DS.Colors.textSecondary)
            DSFeedbackButtons(
                onThumbsUp: {},
                onThumbsDown: {},
                currentFeedback: .thumbsDown
            )
        }

        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            Text("Submitting:")
                .font(DS.Typography.labelSmall)
                .foregroundColor(DS.Colors.textSecondary)
            DSFeedbackButtons(
                onThumbsUp: {},
                onThumbsDown: {},
                isSubmitting: true
            )
        }
    }
    .padding()
    .background(DS.Colors.background)
}

#Preview {
    DSFeedbackReasonSheet(
        feedbackType: .thumbsDown,
        reasonTags: ["not_relevant", "too_long", "ignored_preferences", "too_complicated"],
        onSubmit: { _, _ in },
        onDismiss: {}
    )
}

#Preview {
    DSEmptyStateView(
        icon: "tray",
        title: "No saved items yet",
        message: "Save meal plans and routines to access them later",
        actionTitle: "Create Something",
        action: {}
    )
    .background(DS.Colors.background)
}

#Preview {
    VStack(spacing: DS.Spacing.md) {
        DSErrorBannerView(
            message: "Failed to load data. Please try again.",
            retry: {}
        )

        DSErrorBannerView(
            message: "Network connection lost."
        )
    }
    .padding()
    .background(DS.Colors.background)
}

#Preview {
    DSSuccessBannerView(message: "Successfully saved to your items!")
        .padding()
        .background(DS.Colors.background)
}

#Preview {
    VStack(spacing: DS.Spacing.md) {
        DSLoadingCardView(message: "Generating your meal plan...")
        DSLoadingCardView()
    }
    .padding()
    .background(DS.Colors.background)
}

#Preview {
    VStack(spacing: DS.Spacing.xl) {
        DSFeatureHeader(
            title: "Meal Planner",
            subtitle: "Tell me about your week and I'll plan dinners that fit."
        )

        DSFeatureHeader(
            title: "Bedtime Routine",
            subtitle: "I'll design a calm, age-appropriate wind-down for tonight."
        )

        DSFeatureHeader(
            title: "Weekly Chore Chart",
            subtitle: "Let's share the load fairly across your family."
        )
    }
    .padding()
    .background(DS.Colors.background)
}

#Preview {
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

#Preview {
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

#Preview {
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

#Preview {
    VStack(spacing: DS.Spacing.md) {
        DSButton("Primary Button", icon: "star.fill", style: .primary) {}
        DSButton("Secondary Button", icon: "heart", style: .secondary) {}
        DSButton("Ghost Button", icon: "hand.wave", style: .ghost) {}
    }
    .padding()
    .background(DS.Colors.background)
}

#Preview {
    VStack(spacing: DS.Spacing.md) {
        DSCard(title: "Card Title", subtitle: "This is a subtitle") {
            Text("Card content goes here. This can be any SwiftUI view.")
                .font(DS.Typography.bodyMedium)
                .foregroundColor(DS.Colors.textSecondary)
        }

        DSCard(icon: "fork.knife", iconColor: DS.Colors.badgeFresh, title: "Meal Plan", subtitle: "5 dinners this week") {
            Text("Chicken tacos, pasta, stir fry...")
                .font(DS.Typography.bodyMedium)
                .foregroundColor(DS.Colors.textSecondary)
        }
    }
    .padding()
    .background(DS.Colors.background)
}

#Preview {
    VStack(spacing: DS.Spacing.md) {
        DSSummaryRow(
            icon: "fork.knife",
            iconColor: DS.Colors.badgeFresh,
            title: "Dinner: Chicken Tacos",
            subtitle: "Prep time ~30 min"
        ) {}

        DSSummaryRow(
            icon: "moon.fill",
            iconColor: DS.Colors.badgeSleep,
            title: "Bedtime at 7:30 PM",
            subtitle: "4 steps · 45 min routine",
            badge: "Active"
        ) {}

        DSSummaryRow(
            icon: "checklist",
            iconColor: DS.Colors.primary,
            title: "3 chores today",
            subtitle: "Kitchen, vacuum, trash"
        ) {}
    }
    .padding()
    .background(DS.Colors.background)
}

#Preview {
    DSCard(title: "Settings") {
        VStack(spacing: 0) {
            DSSettingsRow(icon: "bell", title: "Notifications") {
                DSSettingsRowChevron()
            }
            Divider()
            DSSettingsRow(icon: "house", title: "Household Profile", subtitle: "Manage family members") {
                DSSettingsRowChevron()
            }
            Divider()
            DSSettingsRow(icon: "sparkles", title: "AI Assist", subtitle: "Enable AI features") {
                Toggle("", isOn: .constant(true))
                    .labelsHidden()
            }
        }
    }
    .padding()
    .background(DS.Colors.background)
}

#Preview {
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

#Preview {
    VStack(spacing: DS.Spacing.md) {
        DSMissionChip(
            icon: "fork.knife",
            iconColor: DS.Colors.badgeFresh,
            title: "Plan dinners this week",
            subtitle: "5 easy family meals"
        ) {}

        DSMissionChip(
            icon: "moon.fill",
            iconColor: DS.Colors.badgeSleep,
            title: "Fix bedtime battles",
            subtitle: "Calm evening routine"
        ) {}

        DSMissionChip(
            icon: "checklist",
            iconColor: DS.Colors.accent,
            title: "Lighten housework",
            subtitle: "Weekly chore schedule"
        ) {}
    }
    .padding()
    .background(DS.Colors.background)
}

#Preview {
    VStack(spacing: DS.Spacing.md) {
        DSCreateCard(
            icon: "fork.knife",
            iconColor: DS.Colors.badgeFresh,
            title: "Plan meals",
            subtitle: "Plan delicious dinners for your family"
        ) {}

        DSCreateCard(
            icon: "moon.fill",
            iconColor: DS.Colors.badgeSleep,
            title: "Bedtime help",
            subtitle: "Create a calming routine for peaceful nights"
        ) {}

        DSCreateCard(
            icon: "checklist",
            iconColor: DS.Colors.accent,
            title: "Household help",
            subtitle: "Organize chores for the whole family"
        ) {}
    }
    .padding()
    .background(DS.Colors.background)
}

// MARK: - DSSuggestionCard (Step 3: Proactive Suggestions)

/// A card displaying a proactive suggestion with accept/dismiss actions
struct DSSuggestionCard: View {
    let suggestion: Suggestion
    let onAccept: () -> Void
    let onDismiss: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.md) {
            // Header with icon and title
            HStack(spacing: DS.Spacing.sm) {
                // Icon
                ZStack {
                    Circle()
                        .fill(iconColor.opacity(0.15))
                        .frame(width: 40, height: 40)

                    Image(systemName: suggestion.icon)
                        .font(.system(size: 18))
                        .foregroundColor(iconColor)
                }

                VStack(alignment: .leading, spacing: 2) {
                    Text(suggestion.title)
                        .font(DS.Typography.labelLarge)
                        .foregroundColor(DS.Colors.textPrimary)

                    HStack(spacing: 4) {
                        Image(systemName: "lightbulb.fill")
                            .font(.system(size: 10))
                        Text("Suggestion")
                            .font(DS.Typography.labelSmall)
                    }
                    .foregroundColor(DS.Colors.textTertiary)
                }

                Spacer()

                // Dismiss button
                Button {
                    onDismiss()
                } label: {
                    Image(systemName: "xmark")
                        .font(.system(size: 14, weight: .medium))
                        .foregroundColor(DS.Colors.textTertiary)
                        .padding(DS.Spacing.xs)
                }
            }

            // Body text
            Text(suggestion.description)
                .font(DS.Typography.body.font)
                .foregroundColor(DS.Colors.textSecondary)
                .fixedSize(horizontal: false, vertical: true)

            // Action buttons
            HStack(spacing: DS.Spacing.sm) {
                // Primary action
                Button {
                    onAccept()
                } label: {
                    Text(suggestion.actionLabel)
                        .font(DS.Typography.labelMedium)
                        .foregroundColor(.white)
                        .padding(.horizontal, DS.Spacing.md)
                        .padding(.vertical, DS.Spacing.sm)
                        .background(iconColor)
                        .cornerRadius(DS.Radius.pill)
                }

                // Dismiss text action
                Button {
                    onDismiss()
                } label: {
                    Text("Not now")
                        .font(DS.Typography.labelMedium)
                        .foregroundColor(DS.Colors.textSecondary)
                        .padding(.horizontal, DS.Spacing.md)
                        .padding(.vertical, DS.Spacing.sm)
                }

                Spacer()
            }
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
        .shadow(color: Color.black.opacity(0.05), radius: 8, x: 0, y: 2)
        .overlay(
            RoundedRectangle(cornerRadius: DS.Radius.md)
                .stroke(iconColor.opacity(0.2), lineWidth: 1)
        )
    }

    private var iconColor: Color {
        // Map suggestion type to feature colors
        switch suggestion.type {
        case "meal_plan", "grocery_list", "pantry_check":
            return DS.Colors.featureMeals
        case "bedtime_routine", "morning_routine":
            return DS.Colors.featureRoutines
        case "chores", "weekly_reset":
            return DS.Colors.featureChores
        default:
            return DS.Colors.primary
        }
    }
}
