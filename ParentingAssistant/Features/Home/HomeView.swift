import SwiftUI

// MARK: - Home View State

enum HomeViewState {
    case loading
    case loaded(TodaySummary)
    case empty
    case error(String)
}

// MARK: - Home View

struct HomeView: View {
    // Bindings for onboarding handoff navigation
    @Binding var navigateToMeals: Bool
    @Binding var navigateToRoutines: Bool

    // Dashboard client
    @StateObject private var dashboardClient = DashboardClient()

    // View state
    @State private var viewState: HomeViewState = .loading

    // Local navigation state
    @State private var navigateToBedtime = false
    @State private var navigateToChores = false
    @State private var navigateToSaved = false
    @State private var navigateToPantry = false
    @State private var navigateToChat = false
    @State private var selectedMission: Mission?
    @State private var selectedArtifactId: Int?

    // Default initializer for standalone use
    init(navigateToMeals: Binding<Bool> = .constant(false),
         navigateToRoutines: Binding<Bool> = .constant(false)) {
        self._navigateToMeals = navigateToMeals
        self._navigateToRoutines = navigateToRoutines
    }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: DS.Spacing.xl) {
                    // Hero Header
                    heroHeader

                    // Mission chips - quick access to AI workflows
                    missionChipsSection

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
                loadDashboard()
            }
            .refreshable {
                await refreshDashboard()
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
                ChatView(initialMission: selectedMission)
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

    // MARK: - Mission Chips Section

    private var missionChipsSection: some View {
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
                    iconColor: DS.Colors.badgeFresh,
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
                    iconColor: DS.Colors.badgeSleep,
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
                    iconColor: DS.Colors.accent,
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
                iconColor: DS.Colors.badgeFresh,
                title: "Plan meals",
                subtitle: "Plan delicious dinners your family will love"
            ) {
                navigateToMeals = true
            }

            DSCreateCard(
                icon: "moon.fill",
                iconColor: DS.Colors.badgeSleep,
                title: "Bedtime help",
                subtitle: "Create a calming routine for peaceful nights"
            ) {
                navigateToBedtime = true
            }

            DSCreateCard(
                icon: "checklist",
                iconColor: DS.Colors.accent,
                title: "Household help",
                subtitle: "Organize chores for the whole family"
            ) {
                navigateToChores = true
            }
        }
    }

    // MARK: - Quick Access Section

    private var quickAccessSection: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            Text("Quick Access")
                .font(DS.Typography.subtitle.font)
                .foregroundColor(DS.Colors.textPrimary)
                .padding(.top, DS.Spacing.md)

            HStack(spacing: DS.Spacing.md) {
                // Pantry button
                QuickAccessButton(icon: "basket.fill", title: "Pantry") {
                    navigateToPantry = true
                }

                // Saved Items button
                QuickAccessButton(icon: "bookmark.fill", title: "Saved") {
                    navigateToSaved = true
                }
            }
        }
    }

    // MARK: - Data Loading

    private func loadDashboard() {
        Task {
            viewState = .loading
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
    let title: String
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            VStack(spacing: DS.Spacing.xs) {
                Image(systemName: icon)
                    .font(.system(size: 28))
                    .foregroundColor(DS.Colors.primary)

                Text(title)
                    .font(DS.Typography.caption.font)
                    .foregroundColor(DS.Colors.textPrimary)
            }
            .frame(maxWidth: .infinity)
            .padding(DS.Spacing.md)
            .background(DS.Colors.surface)
            .cornerRadius(DS.Radius.md)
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

#Preview("Home - Loading") {
    HomeView()
}

#Preview("Home - With Content") {
    // Preview with mock data would go here
    HomeView()
}
