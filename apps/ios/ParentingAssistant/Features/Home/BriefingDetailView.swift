import SwiftUI

/// Full-screen view showing the complete daily briefing
struct BriefingDetailView: View {
    let briefing: DailyBriefingResponse
    var suggestions: [Suggestion] = []
    var onSuggestionAccept: ((Suggestion) -> Void)?
    var onSuggestionDismiss: ((Suggestion) -> Void)?

    @Environment(\.dismiss) private var dismiss
    @EnvironmentObject var deepLinkManager: DeepLinkManager

    // State for presenting saved artifacts
    @State private var showSavedMealPlans = false
    @State private var showSavedRoutines = false
    @State private var showSavedChores = false
    @State private var visibleSuggestions: [Suggestion] = []

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: DS.Spacing.lg) {
                    // Header with icon
                    headerSection

                    // Full briefing text
                    Text(briefing.text)
                        .font(DS.Typography.body.font)
                        .foregroundColor(DS.Colors.textPrimary)
                        .lineSpacing(4)

                    // Suggestions section
                    if !visibleSuggestions.isEmpty {
                        suggestionsSection
                    }

                    // Your Plans section
                    quickActionsSection

                    Spacer(minLength: DS.Spacing.xl)
                }
                .padding(DS.Spacing.lg)
            }
            .background(DS.Colors.background)
            .navigationTitle(navigationTitle)
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button("Done") {
                        dismiss()
                    }
                    .foregroundColor(DS.Colors.primary)
                }
            }
            // Sheets for viewing saved artifacts
            .sheet(isPresented: $showSavedMealPlans) {
                NavigationStack {
                    FilteredArtifactsView(filter: .mealPlan)
                }
            }
            .sheet(isPresented: $showSavedRoutines) {
                NavigationStack {
                    FilteredArtifactsView(filter: .bedtimeRoutine)
                }
            }
            .sheet(isPresented: $showSavedChores) {
                NavigationStack {
                    FilteredArtifactsView(filter: .choreSchedule)
                }
            }
            .onAppear {
                visibleSuggestions = suggestions
            }
        }
    }

    /// Navigation title based on briefing type
    private var navigationTitle: String {
        switch briefing.briefingType {
        case "morning":
            return "Morning Briefing"
        case "afternoon":
            return "Afternoon Update"
        case "evening":
            return "Evening Briefing"
        default:
            return "Daily Briefing"
        }
    }

    // MARK: - Header Section

    private var headerSection: some View {
        HStack(spacing: DS.Spacing.md) {
            // Icon based on briefing type
            ZStack {
                Circle()
                    .fill(DS.Colors.primary.opacity(0.15))
                    .frame(width: 56, height: 56)

                Image(systemName: headerIcon)
                    .font(.system(size: 24))
                    .foregroundColor(DS.Colors.primary)
            }

            VStack(alignment: .leading, spacing: 4) {
                Text(headerGreeting)
                    .font(DS.Typography.title.font)
                    .foregroundColor(DS.Colors.textPrimary)

                Text(formattedDate)
                    .font(DS.Typography.caption.font)
                    .foregroundColor(DS.Colors.textSecondary)
            }

            Spacer()
        }
        .padding(.bottom, DS.Spacing.sm)
    }

    /// Icon for header based on briefing type
    private var headerIcon: String {
        switch briefing.briefingType {
        case "morning":
            return "sun.max.fill"
        case "afternoon":
            return "sun.haze.fill"
        case "evening":
            return "moon.stars.fill"
        default:
            return "calendar"
        }
    }

    /// Greeting for header based on briefing type
    private var headerGreeting: String {
        switch briefing.briefingType {
        case "morning":
            return "Good Morning"
        case "afternoon":
            return "Good Afternoon"
        case "evening":
            return "Good Evening"
        default:
            return briefing.notification.title
        }
    }

    private var formattedDate: String {
        let formatter = DateFormatter()
        formatter.dateFormat = "EEEE, MMMM d"
        return formatter.string(from: Date())
    }

    // MARK: - Quick Actions Section

    private var quickActionsSection: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            Text("Your Plans")
                .font(DS.Typography.subtitle.font)
                .foregroundColor(DS.Colors.textPrimary)
                .padding(.top, DS.Spacing.md)

            VStack(spacing: DS.Spacing.xs) {
                // Meal plan action
                actionButton(
                    icon: "fork.knife",
                    iconColor: DS.Colors.featureMeals,
                    title: briefing.hasMealPlan ? "View Saved Meal Plan" : "Plan Tonight's Dinner",
                    hasContent: briefing.hasMealPlan
                ) {
                    if briefing.hasMealPlan {
                        showSavedMealPlans = true
                    } else {
                        navigateTo(.mealPlanner)
                    }
                }

                // Routine action
                actionButton(
                    icon: "moon.fill",
                    iconColor: DS.Colors.featureRoutines,
                    title: briefing.hasRoutine ? "View Bedtime Routine" : "Create Bedtime Routine",
                    hasContent: briefing.hasRoutine
                ) {
                    if briefing.hasRoutine {
                        showSavedRoutines = true
                    } else {
                        navigateTo(.bedtimeRoutine)
                    }
                }

                // Chores action
                actionButton(
                    icon: "checklist",
                    iconColor: DS.Colors.featureChores,
                    title: briefing.hasChores ? "View Chore Schedule" : "Plan Household Chores",
                    hasContent: briefing.hasChores
                ) {
                    if briefing.hasChores {
                        showSavedChores = true
                    } else {
                        navigateTo(.chores)
                    }
                }
            }
            .padding(DS.Spacing.md)
            .background(DS.Colors.surface)
            .cornerRadius(DS.Radius.md)
        }
    }

    // MARK: - Suggestions Section

    private var suggestionsSection: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            Text("Suggestions")
                .font(DS.Typography.subtitle.font)
                .foregroundColor(DS.Colors.textPrimary)
                .padding(.top, DS.Spacing.md)

            ForEach(visibleSuggestions) { suggestion in
                DSSuggestionCard(
                    suggestion: suggestion,
                    onAccept: {
                        onSuggestionAccept?(suggestion)
                        dismiss()
                    },
                    onDismiss: {
                        withAnimation {
                            visibleSuggestions.removeAll { $0.id == suggestion.id }
                        }
                        onSuggestionDismiss?(suggestion)
                    }
                )
            }
        }
    }

    private func actionButton(
        icon: String,
        iconColor: Color,
        title: String,
        hasContent: Bool,
        action: @escaping () -> Void
    ) -> some View {
        Button(action: action) {
            HStack(spacing: DS.Spacing.sm) {
                // Icon
                ZStack {
                    Circle()
                        .fill(iconColor.opacity(0.15))
                        .frame(width: 36, height: 36)

                    Image(systemName: icon)
                        .font(.system(size: 16))
                        .foregroundColor(iconColor)
                }

                // Title
                Text(title)
                    .font(DS.Typography.body.font)
                    .foregroundColor(DS.Colors.textPrimary)

                Spacer()

                // Status indicator or chevron
                if hasContent {
                    Image(systemName: "checkmark.circle.fill")
                        .font(.system(size: 16))
                        .foregroundColor(DS.Colors.success)
                }

                Image(systemName: "chevron.right")
                    .font(.system(size: 12, weight: .medium))
                    .foregroundColor(DS.Colors.textTertiary)
            }
            .padding(.vertical, DS.Spacing.xs)
        }
        .buttonStyle(.plain)
    }

    /// Navigate to a destination by setting deep link and dismissing
    private func navigateTo(_ destination: DeepLinkDestination) {
        deepLinkManager.pendingDestination = destination
        dismiss()
    }
}

// MARK: - Filtered Artifacts View

/// A simplified view showing artifacts filtered by type
/// Used when viewing saved content from the briefing
struct FilteredArtifactsView: View {
    let filter: ArtifactType
    @Environment(\.dismiss) private var dismiss
    @StateObject private var artifactsClient = ArtifactsClient()
    @State private var artifacts: [Artifact] = []
    @State private var isLoading = true
    @State private var errorMessage: String?

    private var title: String {
        switch filter {
        case .mealPlan:
            return "Saved Meal Plans"
        case .bedtimeRoutine:
            return "Saved Routines"
        case .choreSchedule:
            return "Saved Chore Schedules"
        }
    }

    var body: some View {
        Group {
            if isLoading {
                DSLoadingView(message: "Loading...")
            } else if artifacts.isEmpty {
                DSEmptyStateView(
                    icon: "tray",
                    title: "Nothing saved yet",
                    message: "Your saved \(filter == .mealPlan ? "meal plans" : filter == .bedtimeRoutine ? "routines" : "chore schedules") will appear here."
                )
            } else {
                List {
                    ForEach(artifacts) { artifact in
                        NavigationLink(destination: ArtifactDetailView(artifact: artifact)) {
                            ArtifactCardContent(artifact: artifact)
                        }
                        .listRowInsets(EdgeInsets(top: DS.Spacing.sm, leading: DS.Spacing.lg, bottom: DS.Spacing.sm, trailing: DS.Spacing.lg))
                        .listRowBackground(DS.Colors.background)
                    }
                }
                .listStyle(.plain)
                .scrollContentBackground(.hidden)
            }
        }
        .background(DS.Colors.background)
        .navigationTitle(title)
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItem(placement: .navigationBarTrailing) {
                Button("Done") {
                    dismiss()
                }
                .foregroundColor(DS.Colors.primary)
            }
        }
        .onAppear {
            loadArtifacts()
        }
    }

    private func loadArtifacts() {
        Task {
            do {
                let result = try await artifactsClient.listArtifacts(type: filter, limit: 10)
                await MainActor.run {
                    self.artifacts = result
                    self.isLoading = false
                }
            } catch {
                await MainActor.run {
                    self.isLoading = false
                    self.errorMessage = "Failed to load saved items"
                }
            }
        }
    }
}

#Preview {
    BriefingDetailView(
        briefing: DailyBriefingResponse(
            text: "Good morning! Here's what's planned for today:\n\n🍽️ **Dinner**: Chicken stir-fry with vegetables - remember Emma doesn't like bell peppers, so we'll use snap peas instead.\n\n🌙 **Bedtime**: Start wind-down at 7:30pm. Bath time, then story time with the new dinosaur book.\n\n✅ **Chores**: It's Max's turn to set the table and Emma's turn to feed the dog.",
            briefingType: "morning",
            hasMealPlan: true,
            hasRoutine: true,
            hasChores: true,
            notification: DailyBriefingResponse.NotificationContent(
                title: "Good Morning!",
                body: "Chicken stir-fry for dinner, bedtime at 8pm"
            )
        )
    )
    .environmentObject(DeepLinkManager.shared)
}
