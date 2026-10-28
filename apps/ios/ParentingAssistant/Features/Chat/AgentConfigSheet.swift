import SwiftUI

// MARK: - Config Data Models

/// A single configuration control (chip group)
struct ConfigSection: Identifiable {
    let id: String  // key used in selections dict
    let label: String
    let options: [(value: String, label: String)]
    let defaultValue: String

    var optionValues: [(value: String, label: String)] { options }
}

/// Full configuration for a chat-only agent
struct AgentConfig {
    let mode: String
    let icon: String
    let iconColor: Color
    let title: String
    let subtitle: String
    let sections: [ConfigSection]
    let ctaLabel: String
    let buildPrompt: ([String: String]) -> String
}

// MARK: - Agent Config Sheet

/// Reusable configuration sheet shown before navigating to ChatView
/// Renders agent-specific chip selectors and a CTA button
struct AgentConfigSheet: View {
    let config: AgentConfig
    let onStart: (String, String) -> Void  // (prompt, mode)

    @Environment(\.dismiss) private var dismiss
    @State private var selections: [String: String] = [:]

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: DS.Spacing.xl) {
                    // Header
                    headerSection

                    // Configuration controls
                    PresetSection(title: "Customize") {
                        VStack(alignment: .leading, spacing: DS.Spacing.lg) {
                            ForEach(config.sections) { section in
                                PresetChipGroup(
                                    label: section.label,
                                    options: section.optionValues,
                                    selection: binding(for: section.id, default: section.defaultValue)
                                )
                            }
                        }
                    }

                    Spacer(minLength: DS.Spacing.xxl)

                    // CTA Button
                    Button {
                        let prompt = config.buildPrompt(selections)
                        dismiss()
                        // Small delay so sheet dismisses before navigation
                        DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) {
                            onStart(prompt, config.mode)
                        }
                    } label: {
                        HStack {
                            Image(systemName: "sparkles")
                                .font(.system(size: 16))
                            Text(config.ctaLabel)
                                .font(DS.Typography.labelLarge)
                        }
                        .foregroundColor(.white)
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, DS.Spacing.md)
                        .background(DS.Colors.primaryButton)
                        .cornerRadius(DS.Radius.md)
                    }
                }
                .padding(DS.Spacing.lg)
            }
            .background(DS.Colors.background)
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .navigationBarLeading) {
                    Button {
                        dismiss()
                    } label: {
                        Image(systemName: "xmark")
                            .font(.system(size: 14, weight: .medium))
                            .foregroundColor(DS.Colors.textSecondary)
                    }
                }
            }
        }
        .onAppear {
            // Initialize with defaults
            for section in config.sections {
                if selections[section.id] == nil {
                    selections[section.id] = section.defaultValue
                }
            }
        }
    }

    // MARK: - Header

    private var headerSection: some View {
        VStack(spacing: DS.Spacing.md) {
            ZStack {
                Circle()
                    .fill(config.iconColor.opacity(0.15))
                    .frame(width: 64, height: 64)

                Image(systemName: config.icon)
                    .font(.system(size: 28))
                    .foregroundColor(config.iconColor)
            }

            Text(config.title)
                .font(DS.Typography.title.font)
                .foregroundColor(DS.Colors.textPrimary)

            Text(config.subtitle)
                .font(DS.Typography.body.font)
                .foregroundColor(DS.Colors.textSecondary)
                .multilineTextAlignment(.center)
        }
        .frame(maxWidth: .infinity)
        .padding(.top, DS.Spacing.lg)
    }

    // MARK: - Helpers

    private func binding(for key: String, default defaultValue: String) -> Binding<String> {
        Binding(
            get: { selections[key] ?? defaultValue },
            set: { selections[key] = $0 }
        )
    }
}
