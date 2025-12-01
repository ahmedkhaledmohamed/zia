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
                        errorBanner(message: message)
                        createSection
                        quickAccessSection
                    }
                }
                .padding(DS.Spacing.lg)
            }
            .background(DS.Colors.background)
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
            // Onboarding handoff navigation
            .navigationDestination(isPresented: $navigateToRoutines) {
                BedtimeRoutineView()
            }
            .onAppear {
                loadDashboard()
            }
            .refreshable {
                await refreshDashboard()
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

    // MARK: - Today Section

    private func todaySection(summary: TodaySummary) -> some View {
        VStack(alignment: .leading, spacing: DS.Spacing.md) {
            // Section header
            Text("Today")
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

            // Summary rows
            TodaySummaryRow(
                icon: "fork.knife",
                iconColor: DS.Colors.badgeFresh,
                item: summary.meals
            ) {
                navigateToMeals = true
            }

            TodaySummaryRow(
                icon: "moon.fill",
                iconColor: DS.Colors.badgeSleep,
                item: summary.routine
            ) {
                navigateToBedtime = true
            }

            TodaySummaryRow(
                icon: "checklist",
                iconColor: DS.Colors.accent,
                item: summary.chores
            ) {
                navigateToChores = true
            }
        }
    }


    // MARK: - Error Banner

    private func errorBanner(message: String) -> some View {
        HStack(spacing: DS.Spacing.sm) {
            Image(systemName: "exclamationmark.triangle.fill")
                .foregroundColor(DS.Colors.error)

            Text(message)
                .font(DS.Typography.body.font)
                .foregroundColor(DS.Colors.textPrimary)

            Spacer()

            Button("Retry") {
                loadDashboard()
            }
            .font(DS.Typography.labelMedium)
            .foregroundColor(DS.Colors.primary)
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.error.opacity(0.1))
        .cornerRadius(DS.Radius.md)
    }

    // MARK: - Create Section

    private var createSection: some View {
        VStack(spacing: DS.Spacing.md) {
            DSButton("Meal Planning", icon: "fork.knife", style: .secondary) {
                navigateToMeals = true
            }

            DSButton("Bedtime Routine", icon: "moon.fill", style: .secondary) {
                navigateToBedtime = true
            }

            DSButton("Household Tasks", icon: "checklist", style: .secondary) {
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

// MARK: - Today Summary Row

struct TodaySummaryRow: View {
    let icon: String
    let iconColor: Color
    let item: TodaySummaryItem
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            HStack(spacing: DS.Spacing.md) {
                // Icon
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
                    Text(item.title)
                        .font(DS.Typography.labelLarge)
                        .foregroundColor(DS.Colors.textPrimary)
                        .lineLimit(1)

                    Text(item.subtitle)
                        .font(DS.Typography.caption.font)
                        .foregroundColor(item.status == .active ? DS.Colors.textSecondary : DS.Colors.textTertiary)
                        .lineLimit(1)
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

    func body(content: Content) -> some View {
        content
            .overlay(
                GeometryReader { geometry in
                    LinearGradient(
                        gradient: Gradient(colors: [
                            Color.clear,
                            Color.white.opacity(0.4),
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
