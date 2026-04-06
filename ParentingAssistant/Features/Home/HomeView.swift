import SwiftUI
import WidgetKit

// MARK: - Home View State

enum HomeViewState {
    case loading
    case loaded(TodaySummary)
    case empty
    case error(String)
}

// MARK: - Home View

struct HomeView: View {
    // Bindings for onboarding handoff and Siri navigation
    @Binding var navigateToMeals: Bool
    @Binding var navigateToRoutines: Bool
    @Binding var navigateToChores: Bool
    @Binding var showBriefingFromNotification: Bool

    // Dashboard client
    @StateObject private var dashboardClient = DashboardClient()
    @StateObject private var briefingClient = BriefingClient()
    @StateObject private var routineRunClient = RoutineRunClient()  // Step 42: Streak tracking
    @StateObject private var grocerySessionClient = GrocerySessionClient()  // Step 43: Active session
    @StateObject private var suggestionsClient = SuggestionsClient()  // Step 3: Proactive suggestions

    // View state
    @State private var viewState: HomeViewState = .loading
    @State private var showBriefingDetail = false

    // Local navigation state
    @State private var navigateToBedtime = false
    @State private var navigateToSaved = false
    @State private var navigateToPantry = false
    @State private var navigateToChat = false
    @State private var navigateToGrocerySession = false  // Step 43: Resume shopping
    @State private var showWeeklyReview = false  // Step 4: Weekly review
    @State private var selectedMission: Mission?
    @State private var navigateToPlansHub = false
    @State private var selectedArtifactId: Int?
    @State private var suggestionPrompt: String?  // Step 3: Prompt from accepted suggestion
    @State private var showAgentConfig = false
    @State private var selectedAgentConfig: AgentConfig?
    @State private var configuredMode: String?
    @State private var showPaywall = false  // M-PAY.3: Paywall sheet

    // Default initializer for standalone use
    init(navigateToMeals: Binding<Bool> = .constant(false),
         navigateToRoutines: Binding<Bool> = .constant(false),
         navigateToChores: Binding<Bool> = .constant(false),
         showBriefingFromNotification: Binding<Bool> = .constant(false)) {
        self._navigateToMeals = navigateToMeals
        self._navigateToRoutines = navigateToRoutines
        self._navigateToChores = navigateToChores
        self._showBriefingFromNotification = showBriefingFromNotification
    }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: DS.Spacing.xl) {
                    // 1. Greeting (no subtitle)
                    heroHeader

                    // 2. Contextual Cards (compact single-row format)
                    activeGrocerySessionCard
                    briefingCard
                    weeklyReviewCard

                    // 3. Your Plans Hub (single compact row → navigates to detail)
                    plansHubRow

                    // 4. Ask Zia (2-column agent grid)
                    agentGridSection

                    // 5. Library
                    quickAccessSection
                }
                .padding(DS.Spacing.lg)
            }
            .background(DS.Colors.background)
            .onAppear {
                Analytics.capture("screen_viewed", properties: ["screen": "home"])
                loadDashboard()
                // M0.3: Check for review eligibility on calm home screen
                ReviewManager.shared.requestReviewIfEligible()
                // M1.2: Register notification categories and cancel streak protection (user is active)
                NotificationManager.shared.setupCategories()
                NotificationManager.shared.cancelStreakProtection()
            }
            .refreshable {
                await refreshDashboard()
            }
            .onChange(of: showBriefingFromNotification) { _, shouldShow in
                if shouldShow {
                    // Load and show briefing when triggered by notification
                    Task {
                        await loadBriefingAndShow()
                    }
                    showBriefingFromNotification = false
                }
            }
            .onReceive(NotificationCenter.default.publisher(for: Notification.Name("ShowMorningBriefing"))) { _ in
                // Handle notification posted from NotificationManager
                Task {
                    await loadBriefingAndShow()
                }
            }
            .navigationDestination(isPresented: $navigateToPlansHub) {
                PlansHubView()
            }
            .navigationDestination(isPresented: $navigateToMeals) {
                MealPlannerView()
            }
            .navigationDestination(isPresented: $navigateToBedtime) {
                BedtimeRoutineView()
            }
            .navigationDestination(isPresented: $navigateToChores) {
                ChoresView()
            }
            .navigationDestination(isPresented: $navigateToSaved) {
                SavedArtifactsView()
            }
            .navigationDestination(isPresented: $navigateToPantry) {
                PantryView()
            }
            .navigationDestination(isPresented: $navigateToRoutines) {
                BedtimeRoutineView()
            }
            .navigationDestination(isPresented: $navigateToChat) {
                ChatView(initialMission: selectedMission, initialPrompt: suggestionPrompt, initialMode: configuredMode)
            }
            .sheet(isPresented: $showAgentConfig) {
                if let config = selectedAgentConfig {
                    AgentConfigSheet(config: config) { prompt, mode in
                        selectedMission = nil
                        suggestionPrompt = prompt
                        configuredMode = mode
                        navigateToChat = true
                    }
                }
            }
            .fullScreenCover(isPresented: $navigateToGrocerySession) {
                if let session = grocerySessionClient.activeSession {
                    NavigationStack {
                        GroceryChecklistView(
                            items: session.items,
                            artifactId: session.artifactId,
                            onComplete: {
                                navigateToGrocerySession = false
                                // Refresh to clear the card
                                Task {
                                    try? await grocerySessionClient.fetchActiveSession()
                                }
                            }
                        )
                    }
                }
            }
        }
    }

    // MARK: - Hero Header

    private var heroHeader: some View {
        HStack(spacing: DS.Spacing.sm) {
            Text(greetingText)
                .font(DS.Typography.title.font)
                .foregroundColor(DS.Colors.textPrimary)

            // Inline streak badge
            if let stats = routineRunClient.stats, stats.currentStreak > 0 {
                HStack(spacing: 4) {
                    Image(systemName: "flame.fill")
                        .font(.system(size: 14))
                        .foregroundColor(.orange)
                    Text("\(stats.currentStreak) days")
                        .font(DS.Typography.labelMedium)
                        .foregroundColor(.orange)
                }
                .padding(.horizontal, DS.Spacing.sm)
                .padding(.vertical, DS.Spacing.xs)
                .background(Color.orange.opacity(0.12))
                .cornerRadius(DS.Radius.pill)
            }
        }
        .padding(.top, DS.Spacing.lg)
    }

    // MARK: - Briefing Card

    @ViewBuilder
    private var briefingCard: some View {
        if let briefing = briefingClient.latestBriefing {
            Button {
                showBriefingDetail = true
            } label: {
                HStack(spacing: DS.Spacing.md) {
                    ZStack {
                        Circle()
                            .fill(DS.Colors.primary.opacity(0.15))
                            .frame(width: 36, height: 36)

                        Image(systemName: briefingIcon(for: briefing.briefingType))
                            .font(.system(size: 16))
                            .foregroundColor(DS.Colors.primary)
                    }

                    Text(briefingTitle(for: briefing.briefingType))
                        .font(DS.Typography.labelLarge)
                        .foregroundColor(DS.Colors.textPrimary)

                    Text(briefingTagline(for: briefing))
                        .font(DS.Typography.caption.font)
                        .foregroundColor(DS.Colors.textSecondary)
                        .lineLimit(1)

                    Spacer()

                    Image(systemName: "chevron.right")
                        .font(.system(size: 14, weight: .medium))
                        .foregroundColor(DS.Colors.textTertiary)
                }
                .padding(DS.Spacing.md)
                .background(DS.Colors.surface)
                .cornerRadius(DS.Radius.md)
                .shadow(color: Color.black.opacity(0.05), radius: 8, x: 0, y: 2)
            }
            .buttonStyle(.plain)
            .sheet(isPresented: $showBriefingDetail) {
                BriefingDetailView(
                    briefing: briefing,
                    suggestions: suggestionsClient.suggestions,
                    onSuggestionAccept: { handleSuggestionAccept($0) },
                    onSuggestionDismiss: { handleSuggestionDismiss($0) }
                )
                .environmentObject(DeepLinkManager.shared)
            }
        }
    }

    /// Compact tagline summarizing what's in the briefing
    private func briefingTagline(for briefing: DailyBriefingResponse) -> String {
        var parts: [String] = []
        if briefing.hasMealPlan { parts.append("Meals") }
        if briefing.hasRoutine { parts.append("Routine") }
        if briefing.hasChores { parts.append("Chores") }
        let suggestionCount = suggestionsClient.suggestions.count
        if suggestionCount > 0 {
            parts.append("\(suggestionCount) tip\(suggestionCount == 1 ? "" : "s")")
        }
        if parts.isEmpty { return "Tap to view" }
        return parts.joined(separator: ", ")
    }

    // Streak is now displayed inline in heroHeader

    // MARK: - Weekly Review Card (Step 4)

    @ViewBuilder
    private var weeklyReviewCard: some View {
        // Only show on Sunday or Monday
        let dayOfWeek = Calendar.current.component(.weekday, from: Date())
        let isReviewDay = dayOfWeek == 1 || dayOfWeek == 2 // Sunday or Monday

        if isReviewDay && GateService.shared.canAccess(feature: .weeklyReview) {
            Button {
                showWeeklyReview = true
            } label: {
                HStack(spacing: DS.Spacing.md) {
                    ZStack {
                        Circle()
                            .fill(Color.purple.opacity(0.15))
                            .frame(width: 36, height: 36)

                        Image(systemName: "chart.bar.doc.horizontal")
                            .font(.system(size: 16))
                            .foregroundColor(.purple)
                    }

                    Text("Weekly Review Ready")
                        .font(DS.Typography.labelLarge)
                        .foregroundColor(DS.Colors.textPrimary)

                    Spacer()

                    Image(systemName: "chevron.right")
                        .font(.system(size: 14, weight: .medium))
                        .foregroundColor(DS.Colors.textTertiary)
                }
                .padding(DS.Spacing.md)
                .background(DS.Colors.surface)
                .cornerRadius(DS.Radius.md)
                .shadow(color: Color.black.opacity(0.05), radius: 8, x: 0, y: 2)
            }
            .buttonStyle(.plain)
            .sheet(isPresented: $showWeeklyReview) {
                WeeklyReviewView()
            }
        }
    }

    // MARK: - Active Grocery Session Card (Step 43)

    @ViewBuilder
    private var activeGrocerySessionCard: some View {
        if let session = grocerySessionClient.activeSession {
            Button {
                navigateToGrocerySession = true
            } label: {
                HStack(spacing: DS.Spacing.md) {
                    // Cart icon with progress ring
                    ZStack {
                        Circle()
                            .stroke(DS.Colors.border, lineWidth: 2.5)
                            .frame(width: 36, height: 36)

                        Circle()
                            .trim(from: 0, to: session.progressPercent / 100)
                            .stroke(DS.Colors.success, style: StrokeStyle(lineWidth: 2.5, lineCap: .round))
                            .frame(width: 36, height: 36)
                            .rotationEffect(.degrees(-90))

                        Image(systemName: "cart.fill")
                            .font(.system(size: 14))
                            .foregroundColor(DS.Colors.primary)
                    }

                    Text("Shopping")
                        .font(DS.Typography.labelLarge)
                        .foregroundColor(DS.Colors.textPrimary)

                    Text("\(session.itemsChecked)/\(session.itemsTotal) items")
                        .font(DS.Typography.caption.font)
                        .foregroundColor(DS.Colors.textSecondary)

                    Spacer()

                    Image(systemName: "chevron.right")
                        .font(.system(size: 14, weight: .medium))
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

    // MARK: - Suggestion Handlers (displayed inside briefing detail)

    private func handleSuggestionAccept(_ suggestion: Suggestion) {
        Analytics.capture("suggestion_accepted", properties: ["suggestion_type": suggestion.type])
        Task {
            // Track acceptance (fire and forget)
            try? await suggestionsClient.accept(suggestionId: suggestion.id)

            // Get the prompt from context or use action label
            let prompt = suggestion.prompt ?? "Help me with \(suggestion.title.lowercased())"

            // Navigate to chat with the suggestion's prompt
            await MainActor.run {
                selectedMission = nil  // Clear any existing mission
                suggestionPrompt = prompt
                navigateToChat = true
            }
        }
    }

    private func handleSuggestionDismiss(_ suggestion: Suggestion) {
        Analytics.capture("suggestion_dismissed", properties: ["suggestion_type": suggestion.type])
        // Remove from UI immediately (optimistic)
        withAnimation {
            suggestionsClient.suggestions.removeAll { $0.id == suggestion.id }
        }
        // Call API in background to persist dismissal; restore on failure
        Task {
            do {
                try await suggestionsClient.dismiss(suggestionId: suggestion.id)
            } catch {
                // Restore the suggestion back into the list
                await MainActor.run {
                    withAnimation {
                        suggestionsClient.suggestions.append(suggestion)
                    }
                }
            }
        }
    }

    private var greetingText: String {
        let hour = Calendar.current.component(.hour, from: Date())
        if hour < 12 {
            return "Good morning"
        } else if hour < 17 {
            return "Good afternoon"
        } else {
            return "Good evening"
        }
    }

    /// Briefing title based on briefing type from backend
    private func briefingTitle(for briefingType: String) -> String {
        switch briefingType {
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

    /// Briefing card icon based on briefing type from backend
    private func briefingIcon(for briefingType: String) -> String {
        switch briefingType {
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

    // MARK: - Agent Grid Section

    private var agentGridSection: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            Text("Ask Zia")
                .font(DS.Typography.subtitle.font)
                .foregroundColor(DS.Colors.textPrimary)

            LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: DS.Spacing.sm) {
                ForEach(Missions.all) { mission in
                    let locked = GatedAgent.requiresPlus(mission.modeHint) && !GateService.shared.canAccessAgent(mission.modeHint)
                    DSAgentCell(
                        icon: mission.icon,
                        iconColor: mission.iconColor,
                        title: mission.title,
                        subtitle: mission.subtitle,
                        isLocked: locked
                    ) {
                        if locked {
                            showPaywall = true
                        } else {
                            handleAgentTap(mission)
                        }
                    }
                }
            }
            .sheet(isPresented: $showPaywall) {
                PaywallView(triggerReason: "agent_locked")
            }
        }
    }

    /// Route agent taps: dedicated views for core 3, config sheet for chat-only 5
    private func handleAgentTap(_ mission: Mission) {
        switch mission.modeHint {
        case AssistMode.meals:
            navigateToMeals = true
        case AssistMode.routines:
            navigateToBedtime = true
        case AssistMode.chores:
            navigateToChores = true
        default:
            // Chat-only agent — show config sheet
            if let config = AgentConfigs.forMode(mission.modeHint) {
                selectedAgentConfig = config
                showAgentConfig = true
            } else {
                // Fallback: go directly to chat
                selectedMission = mission
                navigateToChat = true
            }
        }
    }

    // MARK: - Plans Hub Row (compact entry point)

    private var plansHubRow: some View {
        Button {
            navigateToPlansHub = true
        } label: {
            HStack(spacing: DS.Spacing.md) {
                ZStack {
                    Circle()
                        .fill(DS.Colors.primary.opacity(0.15))
                        .frame(width: 36, height: 36)

                    Image(systemName: "list.bullet.clipboard")
                        .font(.system(size: 16))
                        .foregroundColor(DS.Colors.primary)
                }

                Text("Your Plans")
                    .font(DS.Typography.labelLarge)
                    .foregroundColor(DS.Colors.textPrimary)

                Text(plansHubSubtitle)
                    .font(DS.Typography.caption.font)
                    .foregroundColor(DS.Colors.textSecondary)
                    .lineLimit(1)

                Spacer()

                Image(systemName: "chevron.right")
                    .font(.system(size: 14, weight: .medium))
                    .foregroundColor(DS.Colors.textTertiary)
            }
            .padding(DS.Spacing.md)
            .background(DS.Colors.surface)
            .cornerRadius(DS.Radius.md)
            .shadow(color: Color.black.opacity(0.05), radius: 8, x: 0, y: 2)
        }
        .buttonStyle(.plain)
    }

    private var plansHubSubtitle: String {
        if case .loaded(let summary) = viewState {
            let count = summary.activeCount
            if count == 0 { return "Get started" }
            return "\(count) of 3 ready"
        }
        return "Meals, Routines, Chores"
    }

    // MARK: - Library Section

    private var quickAccessSection: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            Text("Library")
                .font(DS.Typography.subtitle.font)
                .foregroundColor(DS.Colors.textPrimary)
                .padding(.top, DS.Spacing.md)

            VStack(spacing: DS.Spacing.sm) {
                // Pantry button
                QuickAccessButton(
                    icon: "refrigerator",
                    iconColor: Color.orange,
                    title: "Pantry",
                    subtitle: "Track ingredients at home"
                ) {
                    navigateToPantry = true
                }

                // Saved Items button
                QuickAccessButton(
                    icon: "bookmark",
                    iconColor: DS.Colors.primary,
                    title: "Saved",
                    subtitle: "Your saved plans & routines"
                ) {
                    navigateToSaved = true
                }
            }
        }
    }

    // MARK: - Data Loading

    private func loadDashboard() {
        Task {
            viewState = .loading

            // Load briefing, streak stats, grocery session, and suggestions in parallel with dashboard
            async let briefingTask: () = loadBriefing()
            async let streakTask: () = loadStreakStats()
            async let groceryTask: () = loadActiveGrocerySession()
            async let suggestionsTask: () = loadSuggestions()  // Step 3

            do {
                let summary = try await dashboardClient.fetchTodaySummary()
                if summary.hasAnyContent {
                    viewState = .loaded(summary)
                } else {
                    viewState = .empty
                }
            } catch {
                // Check if it's an auth error - show empty state instead
                if (error as NSError).code == 401 {
                    viewState = .empty
                } else {
                    viewState = .error("Unable to load your plans. Please try again.")
                }
            }

            // Wait for all parallel tasks to complete (don't block dashboard)
            await briefingTask
            await streakTask
            await groceryTask
            await suggestionsTask
        }
    }

    private func loadSuggestions() async {
        // Step 3: Load proactive suggestions (M-PAY.3: Plus+ only)
        guard GateService.shared.canAccess(feature: .proactiveSuggestions) else { return }
        await suggestionsClient.fetchSuggestions(limit: 2)
    }

    private func loadActiveGrocerySession() async {
        do {
            try await grocerySessionClient.fetchActiveSession()
        } catch {
            // Silently fail - active session is optional
            print("Failed to load active grocery session: \(error)")
        }
    }

    private func loadStreakStats() async {
        do {
            try await routineRunClient.fetchStats()

            // Check for streak milestones and prompt for review
            if let stats = routineRunClient.stats {
                ReviewManager.shared.recordStreakMilestone(days: stats.currentStreak)

                // M1.1: Write streak data to widget
                let streakData = WidgetStreakData(
                    currentStreak: stats.currentStreak,
                    longestStreak: stats.currentStreak,
                    lastCompletedDate: Date()
                )
                WidgetDataStore.write(streakData, forKey: WidgetDataKey.streakData)
                WidgetCenter.shared.reloadTimelines(ofKind: "RoutineStreak")
            }
        } catch {
            // Silently fail - streak is optional enhancement
            print("Failed to load streak stats: \(error)")
        }
    }

    private func loadBriefing() async {
        do {
            _ = try await briefingClient.fetchDailyBriefing()

            // M1.1: Write briefing data to widget
            if let briefing = briefingClient.latestBriefing {
                let briefingData = WidgetBriefingData(
                    greeting: briefingTitle(for: briefing.briefingType),
                    meals: briefing.hasMealPlan ? ["Meals planned for today"] : [],
                    reminders: briefing.hasRoutine ? ["Bedtime routine tonight"] : [],
                    streakMessage: routineRunClient.stats.map { "\($0.currentStreak) day streak" }
                )
                WidgetDataStore.write(briefingData, forKey: WidgetDataKey.briefingData)
                WidgetCenter.shared.reloadTimelines(ofKind: "DailyBriefing")
            }
        } catch {
            // Silently fail - briefing is optional enhancement
            print("Failed to load briefing: \(error)")
        }
    }

    /// Load briefing and show the detail sheet (for notification deep link)
    private func loadBriefingAndShow() async {
        do {
            _ = try await briefingClient.fetchDailyBriefing()
            // Show the briefing detail sheet after loading
            showBriefingDetail = true
        } catch {
            print("Failed to load briefing from notification: \(error)")
        }
    }

    private func refreshDashboard() async {
        do {
            let summary = try await dashboardClient.fetchTodaySummary()
            if summary.hasAnyContent {
                viewState = .loaded(summary)
            } else {
                viewState = .empty
            }
        } catch {
            if (error as NSError).code == 401 {
                viewState = .empty
            } else {
                viewState = .error("Unable to load your plans. Please try again.")
            }
        }
    }
}

// MARK: - Quick Access Button

struct QuickAccessButton: View {
    let icon: String
    let iconColor: Color
    let title: String
    let subtitle: String
    let action: () -> Void

    init(
        icon: String,
        iconColor: Color = DS.Colors.primary,
        title: String,
        subtitle: String = "",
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
            HStack(spacing: DS.Spacing.md) {
                // Icon with colored background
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

                    if !subtitle.isEmpty {
                        Text(subtitle)
                            .font(DS.Typography.caption.font)
                            .foregroundColor(DS.Colors.textSecondary)
                            .lineLimit(1)
                    }
                }

                Spacer()

                // Chevron
                Image(systemName: "chevron.right")
                    .font(.system(size: 14, weight: .medium))
                    .foregroundColor(DS.Colors.textTertiary)
            }
            .padding(DS.Spacing.md)
            .background(DS.Colors.surface)
            .cornerRadius(DS.Radius.md)
            .shadow(color: Color.black.opacity(0.03), radius: 4, x: 0, y: 2)
        }
        .buttonStyle(.plain)
    }
}

// MARK: - Shimmer Effect

struct ShimmerModifier: ViewModifier {
    @State private var phase: CGFloat = 0
    @Environment(\.colorScheme) private var colorScheme

    func body(content: Content) -> some View {
        let shimmerColor = colorScheme == .dark
            ? Color.white.opacity(0.15)
            : Color.white.opacity(0.4)

        content
            .overlay(
                GeometryReader { geometry in
                    LinearGradient(
                        gradient: Gradient(colors: [
                            Color.clear,
                            shimmerColor,
                            Color.clear
                        ]),
                        startPoint: .leading,
                        endPoint: .trailing
                    )
                    .frame(width: geometry.size.width * 2)
                    .offset(x: -geometry.size.width + (geometry.size.width * 2 * phase))
                }
            )
            .mask(content)
            .onAppear {
                withAnimation(.linear(duration: 1.5).repeatForever(autoreverses: false)) {
                    phase = 1
                }
            }
    }
}

extension View {
    func shimmering() -> some View {
        modifier(ShimmerModifier())
    }
}

// MARK: - Previews

#Preview {
    HomeView()
}

#Preview {
    // Preview with mock data would go here
    HomeView()
}
