import SwiftUI

struct RootView: View {
    private enum Destination: String, Identifiable {
        case meals, routines, chores, chat, saved, briefing, review
        var id: String { rawValue }
    }
    @State private var selectedTab = 0
    @State private var destination: Destination?
    @State private var contextRecovery: HouseholdContextTask?
    @StateObject private var session = AppSession.shared
    @StateObject private var week: MealWeekClient
    @EnvironmentObject var deepLinkManager: DeepLinkManager
    @Binding var navigateToMeals: Bool
    @Binding var navigateToRoutines: Bool
    @Binding var navigateToChores: Bool
    @Binding var siriQuestion: String?

    init(navigateToMeals: Binding<Bool> = .constant(false),
         navigateToRoutines: Binding<Bool> = .constant(false),
         navigateToChores: Binding<Bool> = .constant(false),
         siriQuestion: Binding<String?> = .constant(nil)) {
        self._navigateToMeals = navigateToMeals
        self._navigateToRoutines = navigateToRoutines
        self._navigateToChores = navigateToChores
        self._siriQuestion = siriQuestion
        self._week = StateObject(wrappedValue: MealWeekClient(accountId: AppSession.shared.userId ?? 0))
    }

    var body: some View {
        TabView(selection: $selectedTab) {
            MealWeekPage(page: .today, openWeek: { selectedTab = 1 }, openShop: { selectedTab = 2 }, createPlan: { destination = .meals },
                         openBedtime: { destination = .routines }, openChores: { destination = .chores })
                .tabItem { Label("Today", systemImage: "house") }.tag(0)
            MealWeekPage(page: .week, openWeek: { selectedTab = 1 }, openShop: { selectedTab = 2 }, createPlan: { destination = .meals },
                         openBedtime: { destination = .routines }, openChores: { destination = .chores })
                .tabItem { Label("Week", systemImage: "calendar") }.tag(1)
            MealWeekPage(page: .shop, openWeek: { selectedTab = 1 }, openShop: { selectedTab = 2 }, createPlan: { destination = .meals },
                         openBedtime: { destination = .routines }, openChores: { destination = .chores })
                .tabItem { Label("Shop", systemImage: "cart") }.tag(2)
            ProfileView()
                .tabItem { Label("Household", systemImage: "person.2") }.tag(3)
        }
        .environmentObject(week)
        .tint(DS.Colors.primary)
        .task {
            NotificationManager.shared.clearLegacyDinnerReminders()
            contextRecovery = HouseholdContextViewModel.recoveryTask()
            await week.refresh()
            handleHandoff()
            handleDeepLink(deepLinkManager.pendingDestination)
        }
        .onReceive(NotificationCenter.default.publisher(for: Notification.Name("HouseholdContextChanged"))) { _ in Task { await week.refresh() } }
        .onChange(of: navigateToMeals) { _, _ in handleHandoff() }
        .onChange(of: navigateToRoutines) { _, _ in handleHandoff() }
        .onChange(of: navigateToChores) { _, _ in handleHandoff() }
        .onChange(of: siriQuestion) { _, question in if question != nil { destination = .chat } }
        .onChange(of: deepLinkManager.pendingDestination) { _, value in handleDeepLink(value) }
        .onReceive(NotificationCenter.default.publisher(for: Notification.Name("ShowMorningBriefing"))) { _ in destination = .briefing }
        .sheet(isPresented: Binding(get: { contextRecovery != nil || week.needsFoodReview || week.panel != nil || week.pending != nil || destination != nil }, set: { showing in
            if !showing { contextRecovery = nil; week.needsFoodReview = false; week.dismissPanel(); destination = nil }
        }), onDismiss: { if !week.conflict { Task { await week.refresh() } } }, content: {
            if let recovery = contextRecovery {
                NavigationStack {
                    HouseholdContextEditor(task: recovery) {
                        contextRecovery = nil
                        switch recovery {
                        case .meals: destination = .meals
                        case .routines: destination = .routines
                        case .chores: destination = .chores
                        case .all: break
                        }
                    }
                }
            } else if week.needsFoodReview {
                NavigationStack {
                    HouseholdContextEditor(task: .meals) {
                        week.finishFoodReview(saved: true)
                    }
                    .toolbar { ToolbarItem(placement: .cancellationAction) { Button("Close") { week.finishFoodReview() } } }
                }.interactiveDismissDisabled()
            } else if week.panel != nil || week.pending != nil {
                MealWeekChangeView().environmentObject(week)
            } else {
                NavigationStack {
                    destinationView
                        .toolbar {
                            ToolbarItem(placement: .cancellationAction) { Button("Close") { destination = nil } }
                        }
                }
            }
        })
        .alert("Meal planning update", isPresented: Binding(get: { week.notice != nil }, set: { if !$0 { week.notice = nil } })) {
            Button("OK") { week.notice = nil }
        } message: { Text(week.notice ?? "") }
    }

    @ViewBuilder private var destinationView: some View {
        switch destination {
        case .meals:
            MealPlannerView(onChooseDates: { id in
                Task { await week.assignSaved(id); destination = nil }
            })
        case .routines: BedtimeRoutineView()
        case .chores: ChoresView()
        case .chat: ChatView(siriQuestion: siriQuestion)
        case .saved: SavedArtifactsView()
        case .briefing: RequestedBriefingView()
        case .review: WeeklyReviewView()
        case nil: EmptyView()
        }
    }

    private func handleHandoff() {
        if navigateToMeals { destination = .meals; navigateToMeals = false } else if navigateToRoutines { destination = .routines; navigateToRoutines = false } else if navigateToChores { destination = .chores; navigateToChores = false }
    }

    private func handleDeepLink(_ value: DeepLinkDestination?) {
        guard let value else { return }
        switch value {
        case .home: selectedTab = 0
        case .chat(let question): siriQuestion = question; destination = .chat
        case .profile: selectedTab = 3
        case .mealPlanner: destination = .meals
        case .bedtimeRoutine: destination = .routines
        case .chores: destination = .chores
        case .groceryList: selectedTab = 2
        case .briefing: destination = .briefing
        case .weeklyReview: destination = .review
        case .savedArtifacts: destination = .saved
        }
        deepLinkManager.pendingDestination = nil
    }
}

/// Briefings are fetched only when explicitly opened.
private struct RequestedBriefingView: View {
    @StateObject private var client = BriefingClient()
    @State private var error: String?
    var body: some View {
        Group {
            if let briefing = client.latestBriefing {
                BriefingDetailView(briefing: briefing, suggestions: [], onSuggestionAccept: { _ in }, onSuggestionDismiss: { _ in })
                    .environmentObject(DeepLinkManager.shared)
            } else if let error {
                VStack { Text(error); Button("Retry") { Task { await load() } } }.padding()
            } else { ProgressView("Loading briefing…") }
        }.task { await load() }
    }
    private func load() async {
        error = nil
        do { _ = try await client.fetchDailyBriefing() } catch { self.error = "Couldn't load your briefing. Try again." }
    }
}
