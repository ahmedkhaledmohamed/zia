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
    @State private var selectedArtifactId: Int?
    @State private var suggestionPrompt: String?  // Step 3: Prompt from accepted suggestion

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
                    // Hero Header
                    heroHeader

                    // Daily Briefing Card (if loaded)
                    briefingCard

                    // Streak Card (Step 42: Run Mode)
                    streakCard

                    // Weekly Review Card (Step 4) - show on Sunday/Monday
                    weeklyReviewCard

                    // Active Grocery Session Card (Step 43)
                    activeGrocerySessionCard

                    // Proactive Suggestions Section (Step 3)
                    suggestionsSection

                    // Quick Actions - AI workflow shortcuts
                    quickActionsSection

                    // Content based on state
                    switch viewState {
                    case .loading:
                        loadingView
                    case .loaded(let summary):
                        todaySection(summary: summary)
                        quickAccessSection
                    case .empty:
                        createSection
                        quickAccessSection
                    case .error(let message):
                        DSErrorBannerView(message: message) {
                            loadDashboard()
                        }
                        createSection
                        quickAccessSection
                    }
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
                ChatView(initialMission: selectedMission, initialPrompt: suggestionPrompt)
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
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            Text(greetingText)
                .font(DS.Typography.title.font)
                .foregroundColor(DS.Colors.textPrimary)

            Text(subtitleText)
                .font(DS.Typography.body.font)
                .foregroundColor(DS.Colors.textSecondary)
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
                VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                    HStack {
                        // Icon
                        ZStack {
                            Circle()
                                .fill(DS.Colors.primary.opacity(0.15))
                                .frame(width: 40, height: 40)

                            Image(systemName: briefingIcon(for: briefing.briefingType))
                                .font(.system(size: 18))
                                .foregroundColor(DS.Colors.primary)
                        }

                        VStack(alignment: .leading, spacing: 2) {
                            Text(briefingTitle(for: briefing.briefingType))
                                .font(DS.Typography.labelLarge)
                                .foregroundColor(DS.Colors.textPrimary)

                            Text(briefingSubtitle(for: briefing.briefingType))
                                .font(DS.Typography.caption.font)
                                .foregroundColor(DS.Colors.textSecondary)
                        }

                        Spacer()

                        Image(systemName: "chevron.right")
                            .font(.system(size: 14, weight: .medium))
                            .foregroundColor(DS.Colors.textTertiary)
                    }

                    // Briefing summary text
                    Text(briefing.notification.body)
                        .font(DS.Typography.body.font)
                        .foregroundColor(DS.Colors.textSecondary)
                        .lineLimit(2)

                    // Tags showing what's included
                    HStack(spacing: DS.Spacing.xs) {
                        if briefing.hasMealPlan {
                            briefingTag(icon: "fork.knife", text: "Meals")
                        }
                        if briefing.hasRoutine {
                            briefingTag(icon: "moon.fill", text: "Routine")
                        }
                        if briefing.hasChores {
                            briefingTag(icon: "checklist", text: "Chores")
                        }
                    }
                }
                .padding(DS.Spacing.md)
                .background(DS.Colors.surface)
                .cornerRadius(DS.Radius.md)
                .shadow(color: Color.black.opacity(0.05), radius: 8, x: 0, y: 2)
            }
            .buttonStyle(.plain)
            .sheet(isPresented: $showBriefingDetail) {
                BriefingDetailView(briefing: briefing)
                    .environmentObject(DeepLinkManager.shared)
            }
        } else if briefingClient.isLoading {
            // Loading skeleton for briefing
            HStack(spacing: DS.Spacing.md) {
                Circle()
                    .fill(DS.Colors.border)
                    .frame(width: 40, height: 40)

                VStack(alignment: .leading, spacing: DS.Spacing.xs) {
                    RoundedRectangle(cornerRadius: DS.Radius.sm)
                        .fill(DS.Colors.border)
                        .frame(width: 160, height: 16)

                    RoundedRectangle(cornerRadius: DS.Radius.sm)
                        .fill(DS.Colors.divider)
                        .frame(width: 120, height: 12)
                }

                Spacer()
            }
            .padding(DS.Spacing.md)
            .background(DS.Colors.surface)
            .cornerRadius(DS.Radius.md)
            .redacted(reason: .placeholder)
            .shimmering()
        }
    }

    private func briefingTag(icon: String, text: String) -> some View {
        HStack(spacing: 4) {
            Image(systemName: icon)
                .font(.system(size: 10))
            Text(text)
                .font(DS.Typography.labelSmall)
        }
        .foregroundColor(DS.Colors.textSecondary)
        .padding(.horizontal, DS.Spacing.xs)
        .padding(.vertical, 4)
        .background(DS.Colors.background)
        .cornerRadius(DS.Radius.sm)
    }

    // MARK: - Streak Card (Step 42)

    @ViewBuilder
    private var streakCard: some View {
        if let stats = routineRunClient.stats, stats.currentStreak > 0 {
            HStack(spacing: DS.Spacing.md) {
                // Streak flame icon
                ZStack {
                    Circle()
                        .fill(Color.orange.opacity(0.15))
                        .frame(width: 48, height: 48)

                    Image(systemName: "flame.fill")
                        .font(.system(size: 24))
                        .foregroundColor(.orange)
                }

                VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                    HStack(spacing: DS.Spacing.xs) {
                        Text("\(stats.currentStreak) Day Streak!")
                            .font(DS.Typography.titleSmall)
                            .foregroundColor(DS.Colors.textPrimary)

                        if stats.currentStreak >= 7 {
                            Image(systemName: "star.fill")
                                .font(.system(size: 12))
                                .foregroundColor(.yellow)
                        }
                    }

                    Text(streakMessage(for: stats.currentStreak))
                        .font(DS.Typography.caption.font)
                        .foregroundColor(DS.Colors.textSecondary)
                }

                Spacer()

                // Completion rate badge
                VStack(spacing: 2) {
                    Text("\(Int(stats.completionRate))%")
                        .font(DS.Typography.titleSmall)
                        .foregroundColor(DS.Colors.primary)
                    Text("Complete")
                        .font(.system(size: 10))
                        .foregroundColor(DS.Colors.textTertiary)
                }
            }
            .padding(DS.Spacing.md)
            .background(DS.Colors.surface)
            .cornerRadius(DS.Radius.md)
            .shadow(color: Color.black.opacity(0.05), radius: 8, x: 0, y: 2)
        }
    }

    private func streakMessage(for streak: Int) -> String {
        switch streak {
        case 1:
            return "Great start! Keep it going!"
        case 2...3:
            return "You're building momentum!"
        case 4...6:
            return "Fantastic consistency!"
        case 7...13:
            return "One whole week! Amazing!"
        case 14...29:
            return "Two weeks strong!"
        default:
            return "You're a routine champion!"
        }
    }

    // MARK: - Weekly Review Card (Step 4)

    @ViewBuilder
    private var weeklyReviewCard: some View {
        // Only show on Sunday or Monday
        let dayOfWeek = Calendar.current.component(.weekday, from: Date())
        let isReviewDay = dayOfWeek == 1 || dayOfWeek == 2 // Sunday or Monday

        if isReviewDay {
            Button {
                showWeeklyReview = true
            } label: {
                HStack(spacing: DS.Spacing.md) {
                    ZStack {
                        Circle()
                            .fill(Color.purple.opacity(0.15))
                            .frame(width: 44, height: 44)

                        Image(systemName: "chart.bar.doc.horizontal")
                            .font(.system(size: 20))
                            .foregroundColor(.purple)
                    }

                    VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                        Text("Weekly Review Ready")
                            .font(DS.Typography.labelLarge)
                            .foregroundColor(DS.Colors.textPrimary)

                        Text("See how your family did this week")
                            .font(DS.Typography.caption.font)
                            .foregroundColor(DS.Colors.textSecondary)
                    }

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
                            .stroke(DS.Colors.border, lineWidth: 3)
                            .frame(width: 48, height: 48)

                        Circle()
                            .trim(from: 0, to: session.progressPercent / 100)
                            .stroke(DS.Colors.success, style: StrokeStyle(lineWidth: 3, lineCap: .round))
                            .frame(width: 48, height: 48)
                            .rotationEffect(.degrees(-90))

                        Image(systemName: "cart.fill")
                            .font(.system(size: 20))
                            .foregroundColor(DS.Colors.primary)
                    }

                    VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                        Text("Shopping in Progress")
                            .font(DS.Typography.labelLarge)
                            .foregroundColor(DS.Colors.textPrimary)

                        Text("\(session.itemsChecked) of \(session.itemsTotal) items checked")
                            .font(DS.Typography.caption.font)
                            .foregroundColor(DS.Colors.textSecondary)
                    }

                    Spacer()

                    // Resume button
                    Text("Resume")
                        .font(DS.Typography.labelMedium)
                        .foregroundColor(DS.Colors.primary)
                        .padding(.horizontal, DS.Spacing.sm)
                        .padding(.vertical, DS.Spacing.xs)
                        .background(DS.Colors.primary.opacity(0.1))
                        .cornerRadius(DS.Radius.pill)
                }
                .padding(DS.Spacing.md)
                .background(DS.Colors.surface)
                .cornerRadius(DS.Radius.md)
                .shadow(color: Color.black.opacity(0.05), radius: 8, x: 0, y: 2)
            }
            .buttonStyle(.plain)
        }
    }

    // MARK: - Proactive Suggestions Section (Step 3)

    @ViewBuilder
    private var suggestionsSection: some View {
        if !suggestionsClient.suggestions.isEmpty {
            VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                ForEach(suggestionsClient.suggestions) { suggestion in
                    DSSuggestionCard(
                        suggestion: suggestion,
                        onAccept: {
                            handleSuggestionAccept(suggestion)
                        },
                        onDismiss: {
                            handleSuggestionDismiss(suggestion)
                        }
                    )
                    .transition(.asymmetric(
                        insertion: .opacity.combined(with: .move(edge: .top)),
                        removal: .opacity.combined(with: .move(edge: .trailing))
                    ))
                }
            }
            .animation(.spring(response: 0.4, dampingFraction: 0.8), value: suggestionsClient.suggestions.count)
        }
    }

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
        // Remove from UI immediately with animation
        withAnimation {
            suggestionsClient.suggestions.removeAll { $0.id == suggestion.id }
        }
        // Call API in background to persist dismissal
        Task {
            try? await suggestionsClient.dismiss(suggestionId: suggestion.id)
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

    /// Briefing subtitle based on briefing type from backend
    private func briefingSubtitle(for briefingType: String) -> String {
        switch briefingType {
        case "morning":
            return "Start your day organized"
        case "afternoon":
            return "Check in on today's progress"
        case "evening":
            return "Wind down and prepare for tomorrow"
        default:
            return "Your family's plans at a glance"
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

    private var subtitleText: String {
        switch viewState {
        case .loaded:
            return "Here's what's happening today"
        case .empty, .error:
            return "What would you like help with?"
        case .loading:
            return "Loading your plans..."
        }
    }

    // MARK: - Quick Actions Section

    private var quickActionsSection: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            Text("Quick Actions")
                .font(DS.Typography.subtitle.font)
                .foregroundColor(DS.Colors.textPrimary)

            ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: DS.Spacing.sm) {
                    ForEach(Missions.all) { mission in
                        DSMissionChip(
                            icon: mission.icon,
                            iconColor: mission.iconColor,
                            title: mission.title,
                            subtitle: mission.subtitle
                        ) {
                            selectedMission = mission
                            navigateToChat = true
                        }
                    }
                }
                .padding(.horizontal, DS.Spacing.lg)
            }
            .padding(.horizontal, -DS.Spacing.lg)
        }
    }

    // MARK: - Loading View

    private var loadingView: some View {
        VStack(spacing: DS.Spacing.md) {
            // Skeleton cards for Today section
            ForEach(0..<3, id: \.self) { _ in
                skeletonCard
            }
        }
    }

    private var skeletonCard: some View {
        HStack(spacing: DS.Spacing.md) {
            // Icon placeholder
            RoundedRectangle(cornerRadius: DS.Radius.sm)
                .fill(DS.Colors.border)
                .frame(width: 44, height: 44)

            VStack(alignment: .leading, spacing: DS.Spacing.xs) {
                // Title placeholder
                RoundedRectangle(cornerRadius: DS.Radius.sm)
                    .fill(DS.Colors.border)
                    .frame(width: 140, height: 16)

                // Subtitle placeholder
                RoundedRectangle(cornerRadius: DS.Radius.sm)
                    .fill(DS.Colors.divider)
                    .frame(width: 100, height: 12)
            }

            Spacer()
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
        .redacted(reason: .placeholder)
        .shimmering()
    }

    // MARK: - Today Section Title

    /// Returns "Tonight" after 5 PM, "Today" otherwise
    private var todaySectionTitle: String {
        let hour = Calendar.current.component(.hour, from: Date())
        return hour >= 17 ? "Tonight" : "Today"
    }

    // MARK: - Today Section

    private func todaySection(summary: TodaySummary) -> some View {
        VStack(alignment: .leading, spacing: DS.Spacing.md) {
            // Section header
            Text(todaySectionTitle)
                .font(DS.Typography.subtitle.font)
                .foregroundColor(DS.Colors.textPrimary)

            // Overview card if available
            if let overviewText = summary.overviewText {
                DSCard {
                    Text(overviewText)
                        .font(DS.Typography.body.font)
                        .foregroundColor(DS.Colors.textSecondary)
                }
            }

            // Summary rows in a card container
            VStack(spacing: 0) {
                // Meals row
                todaySummaryRow(
                    icon: "fork.knife",
                    iconColor: DS.Colors.featureMeals,
                    title: summary.meals.title,
                    subtitle: summary.meals.subtitle,
                    isActive: summary.meals.status == .active
                ) {
                    navigateToMeals = true
                }

                Divider()
                    .padding(.leading, 60)

                // Routine row
                todaySummaryRow(
                    icon: "moon.fill",
                    iconColor: DS.Colors.featureRoutines,
                    title: summary.routine.title,
                    subtitle: summary.routine.subtitle,
                    isActive: summary.routine.status == .active
                ) {
                    navigateToBedtime = true
                }

                Divider()
                    .padding(.leading, 60)

                // Chores row
                todaySummaryRow(
                    icon: "checklist",
                    iconColor: DS.Colors.featureChores,
                    title: summary.chores.title,
                    subtitle: summary.chores.subtitle,
                    isActive: summary.chores.status == .active
                ) {
                    navigateToChores = true
                }
            }
            .background(DS.Colors.surface)
            .cornerRadius(DS.Radius.md)
            .shadow(color: Color.black.opacity(0.05), radius: 8, x: 0, y: 2)
        }
    }

    /// Individual summary row inside the Today card
    private func todaySummaryRow(
        icon: String,
        iconColor: Color,
        title: String,
        subtitle: String,
        isActive: Bool,
        action: @escaping () -> Void
    ) -> some View {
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
                    HStack {
                        Text(title)
                            .font(DS.Typography.labelLarge)
                            .foregroundColor(DS.Colors.textPrimary)
                            .lineLimit(1)

                        if isActive {
                            Text("Ready")
                                .font(DS.Typography.labelSmall)
                                .foregroundColor(DS.Colors.success)
                                .padding(.horizontal, DS.Spacing.xs)
                                .padding(.vertical, 2)
                                .background(DS.Colors.success.opacity(0.1))
                                .cornerRadius(DS.Radius.sm)
                        }
                    }

                    Text(subtitle)
                        .font(DS.Typography.caption.font)
                        .foregroundColor(isActive ? DS.Colors.textSecondary : DS.Colors.textTertiary)
                        .lineLimit(1)
                }

                Spacer()

                // Chevron
                Image(systemName: "chevron.right")
                    .font(.system(size: 14, weight: .medium))
                    .foregroundColor(DS.Colors.textTertiary)
            }
            .padding(DS.Spacing.md)
        }
        .buttonStyle(.plain)
    }

    // MARK: - Create Section

    private var createSection: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.md) {
            // Section header
            Text("Get Started")
                .font(DS.Typography.subtitle.font)
                .foregroundColor(DS.Colors.textPrimary)

            DSCreateCard(
                icon: "fork.knife",
                iconColor: DS.Colors.featureMeals,
                title: "Plan meals",
                subtitle: "Plan delicious dinners your family will love"
            ) {
                navigateToMeals = true
            }

            DSCreateCard(
                icon: "moon.fill",
                iconColor: DS.Colors.featureRoutines,
                title: "Bedtime help",
                subtitle: "Create a calming routine for peaceful nights"
            ) {
                navigateToBedtime = true
            }

            DSCreateCard(
                icon: "checklist",
                iconColor: DS.Colors.featureChores,
                title: "Household help",
                subtitle: "Organize chores for the whole family"
            ) {
                navigateToChores = true
            }
        }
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
        // Step 3: Load proactive suggestions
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
