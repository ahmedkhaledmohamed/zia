import SwiftUI
import WidgetKit

// MARK: - MealPlannerView

struct MealPlannerView: View {
    @StateObject private var assistClient = AssistClient()
    @StateObject private var artifactsClient = ArtifactsClient()
    @StateObject private var calendarManager = CalendarManager.shared
    @StateObject private var feedbackClient = FeedbackClient()
    @EnvironmentObject var notificationManager: NotificationManager
    @State private var showGroceryList = false
    @State private var groceryChecklistItems: [GrocerySessionItem]? = nil  // nil = hidden, set = show
    @State private var showSavedArtifacts = false
    @State private var isGenerating = false
    @State private var isSaving = false
    @State private var isAddingToCalendar = false
    @State private var statusMessage = ""
    @State private var streamingText = ""  // Accumulated streaming tokens
    @State private var errorMessage: String?
    @State private var saveSuccessMessage: String?
    @State private var showPaywall = false  // M-PAY.3: Paywall sheet
    @State private var quotaBannerText: String?  // M-PAY.3: Soft gate banner

    // Feedback state
    @State private var feedbackState: DSFeedbackState = .none
    @State private var showFeedbackSheet = false
    @State private var currentRunId: Int?

    // Dynamic meal data from backend
    @State private var meals: [MealPlanDay] = []
    @State private var planText: String = ""
    @State private var groceryList: GroceryList?
    @State private var missingGroceryList: GroceryList?  // Pantry-filtered list

    // User inputs for meal generation - presets
    @State private var selectedDays: Int = 5
    @State private var selectedEffort: String = "balanced"
    @State private var selectedCuisine: String = "mixed"
    @State private var usePantry = true  // Use pantry by default

    // Preset options
    private let daysOptions: [(value: Int, label: String)] = [
        (3, "3 days"),
        (5, "5 days"),
        (7, "Full week")
    ]

    private let effortOptions: [(value: String, label: String)] = [
        ("quick", "Quick & Easy"),
        ("balanced", "Balanced"),
        ("weekend", "Weekend Cooking")
    ]

    private let cuisineOptions: [(value: String, label: String)] = [
        ("mixed", "Mixed"),
        ("italian", "Italian"),
        ("mexican", "Mexican"),
        ("asian", "Asian"),
        ("comfort", "Comfort Food")
    ]

    // Notification reminder toggle
    @State private var mealReminderEnabled = false
    @State private var mealReminderTime = Date()

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: DS.Spacing.xl) {
                // Error message
                if let error = errorMessage {
                    DSErrorBannerView(message: error) {
                        errorMessage = nil
                        regenerateMeals()
                    }
                }

                // Success message
                if let success = saveSuccessMessage {
                    DSSuccessBannerView(message: success)
                }

                // Empty state with presets OR content
                if !hasContent && !isGenerating {
                    // Presets section
                    PresetSection(title: "Customize Your Plan") {
                        VStack(alignment: .leading, spacing: DS.Spacing.lg) {
                            PresetChipGroup(
                                label: "Number of Days",
                                options: daysOptions,
                                selection: $selectedDays
                            )

                            PresetChipGroup(
                                label: "Effort Level",
                                options: effortOptions,
                                selection: $selectedEffort
                            )

                            PresetChipGroup(
                                label: "Cuisine Mood",
                                options: cuisineOptions,
                                selection: $selectedCuisine
                            )

                            // Pantry toggle
                            Toggle(isOn: $usePantry) {
                                HStack(spacing: DS.Spacing.sm) {
                                    Image(systemName: "basket.fill")
                                        .foregroundColor(DS.Colors.accent)
                                    VStack(alignment: .leading, spacing: 2) {
                                        Text("Use My Pantry")
                                            .font(DS.Typography.labelMedium)
                                            .foregroundColor(DS.Colors.textPrimary)
                                        Text("Only show items I need to buy")
                                            .font(DS.Typography.caption.font)
                                            .foregroundColor(DS.Colors.textSecondary)
                                    }
                                }
                            }
                            .tint(DS.Colors.featureMeals)
                        }
                    }

                    // Empty state with generate button
                    FeatureEmptyStateView(
                        icon: "fork.knife",
                        iconColor: DS.Colors.badgeFresh,
                        title: "What's for Dinner?",
                        description: "Tell me about your week and I'll plan dinners that fit.",
                        buttonTitle: "Plan this week's dinners",
                        buttonIcon: "sparkles",
                        isLoading: isGenerating
                    ) {
                        regenerateMeals()
                    }
                }

                // Loading/streaming indicator
                if isGenerating {
                    if !streamingText.isEmpty {
                        // Show streaming AI response as it arrives
                        DSCard(title: "Your Meal Plan", subtitle: "Generating...") {
                            VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                                Text(streamingText)
                                    .font(DS.Typography.bodyMedium)
                                    .foregroundColor(DS.Colors.textPrimary)
                                    .lineLimit(nil)

                                // Typing indicator
                                HStack(spacing: DS.Spacing.xs) {
                                    ProgressView()
                                        .scaleEffect(0.8)
                                    Text("Writing...")
                                        .font(DS.Typography.caption.font)
                                        .foregroundColor(DS.Colors.textSecondary)
                                }
                                .padding(.top, DS.Spacing.sm)
                            }
                        }
                    } else {
                        DSLoadingCardView(message: statusMessage.isEmpty ? "Planning your week's dinners…" : statusMessage)
                    }
                }

                // Display meal plan content
                if hasContent {
                    if !planText.isEmpty {
                        DSCard(title: "Your Meal Plan", subtitle: "Generated by AI") {
                            VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                                Text(planText)
                                    .font(DS.Typography.bodyMedium)
                                    .foregroundColor(DS.Colors.textPrimary)
                                    .lineLimit(nil)

                                // Feedback buttons
                                Divider()
                                    .padding(.vertical, DS.Spacing.xs)

                                HStack {
                                    Text("Was this helpful?")
                                        .font(DS.Typography.caption.font)
                                        .foregroundColor(DS.Colors.textTertiary)
                                    Spacer()
                                    DSFeedbackButtons(
                                        onThumbsUp: { handleFeedback(.thumbsUp) },
                                        onThumbsDown: { handleFeedback(.thumbsDown) },
                                        currentFeedback: feedbackState,
                                        isSubmitting: feedbackClient.isSubmitting
                                    )
                                }
                            }
                        }
                    }

                    // Meal Cards (from backend) - if structured data available
                    ForEach(meals) { meal in
                        DSCard(title: meal.title, subtitle: meal.metadata ?? "") {
                            VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                                Text(meal.description)
                                    .font(DS.Typography.bodyMedium)
                                    .foregroundColor(DS.Colors.textSecondary)
                                    .lineLimit(nil)
                            }
                        }
                    }

                    // Pantry settings (when content exists)
                    VStack(spacing: DS.Spacing.md) {
                        Toggle(isOn: $usePantry) {
                            HStack(spacing: DS.Spacing.md) {
                                Image(systemName: "basket.fill")
                                    .foregroundColor(DS.Colors.accent)
                                VStack(alignment: .leading, spacing: 2) {
                                    Text("Use My Pantry")
                                        .font(DS.Typography.titleSmall)
                                        .foregroundColor(DS.Colors.textPrimary)

                                    Text("Generate grocery list with only missing items")
                                        .font(DS.Typography.bodySmall)
                                        .foregroundColor(DS.Colors.textSecondary)
                                }
                            }
                        }
                        .tint(DS.Colors.featureMeals)
                    }
                    .padding(DS.Spacing.md)
                    .background(DS.Colors.surface)
                    .cornerRadius(DS.Radius.md)
                }

                // Reminder Toggle (show if we have a meal plan)
                if !meals.isEmpty || !planText.isEmpty {
                    VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                        // Time picker (always show)
                        HStack {
                            Text("Reminder Time")
                                .font(DS.Typography.bodyMedium)
                                .foregroundColor(DS.Colors.textSecondary)

                            Spacer()

                            DatePicker("", selection: $mealReminderTime, displayedComponents: .hourAndMinute)
                                .labelsHidden()
                        }

                        // Toggle to enable/disable reminder
                        Toggle(isOn: $mealReminderEnabled) {
                            HStack(spacing: DS.Spacing.sm) {
                                Image(systemName: "bell.fill")
                                    .foregroundColor(mealReminderEnabled ? DS.Colors.featureMeals : DS.Colors.textTertiary)

                                VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                                    Text("Dinner Prep Reminder")
                                        .font(DS.Typography.titleSmall)
                                        .foregroundColor(DS.Colors.textPrimary)

                                    Text("Get reminded on weekdays to start dinner")
                                        .font(DS.Typography.bodySmall)
                                        .foregroundColor(DS.Colors.textSecondary)
                                }
                            }
                        }
                        .tint(DS.Colors.featureMeals)
                        .onChange(of: mealReminderEnabled) { _, newValue in
                            handleMealReminderToggle(newValue)
                        }
                    }
                    .padding(DS.Spacing.md)
                    .background(DS.Colors.surface)
                    .cornerRadius(DS.Radius.md)
                }

                // Action Buttons (only show when we have content)
                if hasContent {
                    // Horizontal row of actions when meal plan exists
                    VStack(spacing: DS.Spacing.sm) {
                        HStack(spacing: DS.Spacing.sm) {
                            DSButton(
                                "Save meal plan",
                                icon: "square.and.arrow.down.fill",
                                style: .primary
                            ) {
                                saveCurrentMealPlan()
                            }
                            .disabled(isGenerating || isSaving)

                            DSButton(
                                "Try again",
                                icon: "arrow.clockwise",
                                style: .secondary
                            ) {
                                regenerateMeals()
                            }
                            .disabled(isGenerating)
                        }

                        // Show grocery list buttons only if we have grocery data
                        if let grocery = groceryList {
                            HStack(spacing: DS.Spacing.sm) {
                                DSButton(
                                    "View List",
                                    icon: "list.bullet",
                                    style: .secondary
                                ) {
                                    showGroceryList = true
                                }

                                DSButton(
                                    "Start Shopping",
                                    icon: GateService.shared.canAccess(feature: .groceryShopping) ? "cart.fill" : "lock.fill",
                                    style: .primary
                                ) {
                                    guard GateService.shared.canAccess(feature: .groceryShopping) else {
                                        showPaywall = true
                                        return
                                    }
                                    // Debug: Print grocery list contents
                                    print("[MealPlannerView] groceryList aisles: \(grocery.aisles)")
                                    if let missing = missingGroceryList {
                                        print("[MealPlannerView] missingGroceryList aisles: \(missing.aisles)")
                                    }
                                    print("[MealPlannerView] usePantry: \(usePantry)")

                                    // Convert grocery list to session items
                                    let sourceList = usePantry && missingGroceryList != nil ? missingGroceryList! : grocery
                                    let items = convertToSessionItems(sourceList)
                                    print("[MealPlannerView] Converted to \(items.count) items, setting state...")
                                    groceryChecklistItems = items
                                }
                            }
                        }

                        // Add to Calendar button - show for all states except denied/restricted
                        if calendarManager.authorizationStatus != .denied && calendarManager.authorizationStatus != .restricted {
                            DSButton(
                                "Add to Calendar",
                                icon: "calendar.badge.plus",
                                style: .secondary
                            ) {
                                addToCalendar()
                            }
                            .disabled(isAddingToCalendar)
                        } else {
                            Text("Calendar access is off. Turn it on in Settings to add plans to your calendar.")
                                .font(DS.Typography.bodySmall)
                                .foregroundColor(DS.Colors.textSecondary)
                                .padding(.horizontal, DS.Spacing.md)
                                .padding(.top, DS.Spacing.sm)
                        }
                    }
                    .padding(.top, DS.Spacing.sm)
                }
            }
            .padding(DS.Spacing.lg)
        }
        .background(DS.Colors.background)
        .navigationTitle("Meal Planner")
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItem(placement: .navigationBarTrailing) {
                Button(action: {
                    showSavedArtifacts = true
                }) {
                    Image(systemName: "folder.fill")
                        .foregroundColor(DS.Colors.featureMeals)
                }
                .buttonStyle(.plain)
            }
        }
        .sheet(isPresented: $showGroceryList) {
            GroceryListSheet(
                groceryList: usePantry && missingGroceryList != nil ? missingGroceryList : groceryList,
                isPantryFiltered: usePantry && missingGroceryList != nil
            )
        }
        .sheet(isPresented: $showSavedArtifacts) {
            SavedArtifactsView()
        }
        .sheet(isPresented: $showFeedbackSheet) {
            DSFeedbackReasonSheet(
                feedbackType: feedbackState,
                reasonTags: feedbackState == .thumbsUp
                    ? (feedbackClient.reasonTags?.positive ?? [])
                    : (feedbackClient.reasonTags?.negative ?? []),
                onSubmit: { reason, tags in
                    submitFeedback(reason: reason, tags: tags)
                    showFeedbackSheet = false
                },
                onDismiss: {
                    showFeedbackSheet = false
                }
            )
            .presentationDetents([.medium, .large])
        }
        .fullScreenCover(isPresented: Binding(
            get: { groceryChecklistItems != nil },
            set: { if !$0 { groceryChecklistItems = nil } }
        )) {
            if let items = groceryChecklistItems {
                NavigationStack {
                    GroceryChecklistView(
                        items: items,
                        artifactId: nil,
                        onComplete: {
                            groceryChecklistItems = nil
                        }
                    )
                }
            }
        }
        .task {
            try? await feedbackClient.fetchReasonTags()
        }
        .onAppear {
            Analytics.capture("screen_viewed", properties: ["screen": "meal_planner"])
            calendarManager.checkAuthorizationStatus()
        }
        .sheet(isPresented: $showPaywall) {
            PaywallView(triggerReason: "quota_exhausted")
        }
        .overlay(alignment: .top) {
            if let bannerText = quotaBannerText {
                PaywallBanner(text: bannerText)
                    .padding(.horizontal, DS.Spacing.md)
                    .padding(.top, DS.Spacing.sm)
            }
        }
    }

    // Computed property to check if we have content
    private var hasContent: Bool {
        !meals.isEmpty || !planText.isEmpty
    }

    private func regenerateMeals() {
        guard !isGenerating else { return }

        // M-PAY.3: Check quota gate
        let gateAction = GateService.shared.quotaGateAction(for: "ai_plans")
        switch gateAction {
        case .hardGate:
            showPaywall = true
            return
        case .softGate(let text):
            quotaBannerText = text
        case .allow:
            quotaBannerText = nil
        }

        isGenerating = true
        statusMessage = ""
        streamingText = ""  // Reset streaming text
        errorMessage = nil
        feedbackState = .none  // Reset feedback state for new generation
        currentRunId = nil

        // Build goal from preset selections
        var goal = "Plan \(selectedDays) kid-friendly dinners"

        // Add effort level context
        switch selectedEffort {
        case "quick":
            goal += " that are quick and easy (30 minutes or less)"
        case "weekend":
            goal += " with a focus on weekend batch cooking and meal prep"
        default: // balanced
            goal += " with a mix of quick meals and some that take more time"
        }

        // Add cuisine preference
        switch selectedCuisine {
        case "italian":
            goal += ". Focus on Italian-inspired dishes"
        case "mexican":
            goal += ". Focus on Mexican-inspired dishes"
        case "asian":
            goal += ". Focus on Asian-inspired dishes"
        case "comfort":
            goal += ". Focus on comfort food classics"
        default: // mixed
            goal += ". Include a variety of cuisines"
        }

        // Call MealPlanner agent via AssistClient
        assistClient.generateMealPlan(
            goal: goal,
            onProgress: { progress in
                // Accumulate streaming tokens for real-time display
                streamingText += progress
            },
            completion: { result in
                isGenerating = false
                statusMessage = ""
                streamingText = ""  // Clear streaming text

                switch result {
                case .success(let data):
                    Analytics.capture("meal_plan_generated")
                    // Update UI with meal plan data
                    planText = data.planText
                    meals = data.meals
                    groceryList = data.grocery
                    missingGroceryList = data.missingGrocery
                    errorMessage = nil

                case .failure(let error):
                    // Show error message
                    errorMessage = "Could not generate meal plan: \(error.localizedDescription)"
                    meals = []
                    groceryList = nil
                    missingGroceryList = nil
                }
            }
        )
    }

    private func saveCurrentMealPlan() {
        guard !planText.isEmpty else { return }
        Analytics.capture("meal_plan_saved")

        isSaving = true
        errorMessage = nil
        saveSuccessMessage = nil

        // Build payload with plan text and structured data
        var payload: [String: AnyCodable] = [:]
        payload["plan_text"] = AnyCodable(planText)

        // Add grocery list if available
        if let grocery = groceryList {
            var groceryDict: [String: AnyCodable] = [:]
            var aislesDict: [String: AnyCodable] = [:]
            for (aisle, items) in grocery.aisles {
                aislesDict[aisle] = AnyCodable(items.map { AnyCodable($0) })
            }
            groceryDict["aisles"] = AnyCodable(aislesDict)
            payload["grocery"] = AnyCodable(groceryDict)
        }

        // Add meals if available
        if !meals.isEmpty {
            let mealsArray = meals.map { meal -> [String: AnyCodable] in
                var mealDict: [String: AnyCodable] = [:]
                mealDict["title"] = AnyCodable(meal.title)
                mealDict["description"] = AnyCodable(meal.description)
                if let meta = meal.metadata {
                    mealDict["metadata"] = AnyCodable(meta)
                }
                return mealDict
            }
            payload["meals"] = AnyCodable(mealsArray.map { AnyCodable($0) })
        }

        // Generate title with date
        let formatter = DateFormatter()
        formatter.dateStyle = .medium
        let title = "Meal Plan - \(formatter.string(from: Date()))"

        Task {
            do {
                _ = try await artifactsClient.saveArtifact(
                    type: .mealPlan,
                    title: title,
                    payload: payload
                )
                isSaving = false
                saveSuccessMessage = "Meal plan saved successfully!"

                // Track for App Store review prompt
                ReviewManager.shared.recordMealPlanSaved()

                // M1.1: Write meal data to widget
                let mealData = WidgetMealData(
                    mealName: title,
                    mealDescription: String(planText.prefix(100)),
                    planDate: Date()
                )
                WidgetDataStore.write(mealData, forKey: WidgetDataKey.mealData)
                WidgetCenter.shared.reloadTimelines(ofKind: "TodaysDinner")

                // M1.2: Store dinner info for content-aware notifications
                let dinnerName = meals.first?.title ?? title
                UserDefaults.standard.set(dinnerName, forKey: "todaysDinnerName")
                UserDefaults.standard.set(nil, forKey: "todaysDinnerPrepTime")

                // Re-schedule dinner reminder with meal name if reminder is enabled
                if mealReminderEnabled {
                    let calendar = Calendar.current
                    let hour = calendar.component(.hour, from: mealReminderTime)
                    let minute = calendar.component(.minute, from: mealReminderTime)
                    NotificationManager.shared.scheduleDinnerReminder(
                        hour: hour,
                        minute: minute,
                        mealName: dinnerName,
                        prepTime: nil
                    )
                }

                // Clear success message after 3 seconds
                DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
                    saveSuccessMessage = nil
                }
            } catch {
                isSaving = false
                errorMessage = "Failed to save meal plan: \(error.localizedDescription)"
            }
        }
    }

    private func handleMealReminderToggle(_ enabled: Bool) {
        Task {
            // Request authorization if needed
            let authorized = await notificationManager.requestAuthorizationIfNeeded()

            guard authorized else {
                // Revert toggle if not authorized
                await MainActor.run {
                    mealReminderEnabled = false
                    errorMessage = "Please enable notifications in Settings to receive reminders."
                }
                return
            }

            if enabled {
                // Extract hour and minute from selected time
                let calendar = Calendar.current
                let hour = calendar.component(.hour, from: mealReminderTime)
                let minute = calendar.component(.minute, from: mealReminderTime)

                // M1.2: Schedule content-aware dinner reminder with meal name
                let dinnerName = UserDefaults.standard.string(forKey: "todaysDinnerName")
                let prepTime = UserDefaults.standard.string(forKey: "todaysDinnerPrepTime")
                notificationManager.scheduleDinnerReminder(
                    hour: hour,
                    minute: minute,
                    mealName: dinnerName,
                    prepTime: prepTime
                )

                // Format time for display
                let formatter = DateFormatter()
                formatter.timeStyle = .short
                let timeString = formatter.string(from: mealReminderTime)

                await MainActor.run {
                    saveSuccessMessage = "Reminder set for \(timeString) on weekdays"
                    DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
                        saveSuccessMessage = nil
                    }
                }
            } else {
                // Cancel meal reminder
                notificationManager.cancelMealReminder()

                await MainActor.run {
                    saveSuccessMessage = "Reminder cancelled"
                    DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
                        saveSuccessMessage = nil
                    }
                }
            }
        }
    }

    private func addToCalendar() {
        Task {
            isAddingToCalendar = true
            errorMessage = nil
            saveSuccessMessage = nil

            // Request authorization if needed
            let authorized = await calendarManager.requestAccessIfNeeded()

            guard authorized else {
                await MainActor.run {
                    errorMessage = "Calendar access is required. Please enable it in Settings."
                    isAddingToCalendar = false
                }
                return
            }

            // Create event with current meal plan
            do {
                try await calendarManager.createMealEvent(
                    title: "Dinner Plan",
                    planText: planText
                )

                await MainActor.run {
                    saveSuccessMessage = "Added to calendar successfully!"
                    isAddingToCalendar = false

                    DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
                        saveSuccessMessage = nil
                    }
                }
            } catch {
                await MainActor.run {
                    errorMessage = "Failed to add to calendar: \(error.localizedDescription)"
                    isAddingToCalendar = false
                }
            }
        }
    }

    // MARK: - Feedback Handling

    private func handleFeedback(_ type: DSFeedbackState) {
        // If already submitted same feedback, ignore
        if feedbackState == type {
            return
        }

        feedbackState = type

        // For thumbs down, show reason sheet
        // For thumbs up, submit immediately
        if type == .thumbsDown {
            showFeedbackSheet = true
        } else {
            submitFeedback(reason: nil, tags: [])
        }
    }

    private func submitFeedback(reason: String?, tags: [String]) {
        Task {
            do {
                _ = try await feedbackClient.submitFeedback(
                    type: feedbackState == .thumbsUp ? .thumbsUp : .thumbsDown,
                    targetType: .assistResponse,
                    runId: currentRunId,
                    intent: "meal_planning",
                    reason: reason,
                    reasonTags: tags.isEmpty ? nil : tags,
                    responseSnippet: String(planText.prefix(200))
                )
            } catch {
                // Silently fail - feedback is best-effort
                print("Failed to submit feedback: \(error)")
            }
        }
    }

    // MARK: - Grocery Session Helpers

    /// Convert GroceryList to session items for interactive checklist
    private func convertToSessionItems(_ grocery: GroceryList) -> [GrocerySessionItem] {
        var items: [GrocerySessionItem] = []
        for (aisle, itemNames) in grocery.aisles {
            for name in itemNames {
                items.append(GrocerySessionItem(
                    name: name,
                    aisle: aisle.capitalized,
                    quantity: 1,
                    unit: ""
                ))
            }
        }
        return items
    }
}

// MARK: - Grocery List Sheet

struct GroceryListSheet: View {
    @Environment(\.dismiss) private var dismiss
    let groceryList: GroceryList?
    let isPantryFiltered: Bool

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: DS.Spacing.lg) {
                    // Show pantry filtering info if applicable
                    if isPantryFiltered {
                        HStack {
                            Image(systemName: "basket.fill")
                                .foregroundColor(DS.Colors.accent)
                            Text("Showing only items missing from your pantry")
                                .font(DS.Typography.bodySmall)
                                .foregroundColor(DS.Colors.textSecondary)
                            Spacer()
                        }
                        .padding(DS.Spacing.sm)
                        .background(DS.Colors.surface.opacity(0.5))
                        .cornerRadius(DS.Radius.sm)
                    }
                    if let grocery = groceryList {
                        // Display backend-provided grocery list organized by aisle
                        ForEach(grocery.aisles.keys.sorted(), id: \.self) { aisle in
                            if let items = grocery.aisles[aisle], !items.isEmpty {
                                VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                                    Text(aisle.capitalized)
                                        .font(DS.Typography.titleSmall)
                                        .foregroundColor(DS.Colors.textPrimary)

                                    ForEach(items, id: \.self) { item in
                                        HStack {
                                            Image(systemName: "circle")
                                                .foregroundColor(DS.Colors.textTertiary)
                                                .font(.system(size: 12))
                                            Text(item)
                                                .font(DS.Typography.bodyMedium)
                                                .foregroundColor(DS.Colors.textPrimary)
                                            Spacer()
                                        }
                                        .padding(.vertical, DS.Spacing.xxs)
                                    }
                                }
                                .padding(DS.Spacing.md)
                                .background(DS.Colors.surface)
                                .cornerRadius(DS.Radius.md)
                            }
                        }
                    } else {
                        // Empty state
                        VStack(spacing: DS.Spacing.md) {
                            Image(systemName: "cart")
                                .font(.system(size: 48))
                                .foregroundColor(DS.Colors.textTertiary)
                            Text("No grocery list available")
                                .font(DS.Typography.bodyLarge)
                                .foregroundColor(DS.Colors.textSecondary)
                        }
                        .frame(maxWidth: .infinity, maxHeight: .infinity)
                        .padding(DS.Spacing.xl)
                    }
                }
                .padding(DS.Spacing.md)
            }
            .background(DS.Colors.background)
            .navigationTitle("Grocery List")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button("Done") {
                        dismiss()
                    }
                    .foregroundColor(DS.Colors.featureMeals)
                }
            }
        }
    }
}

#Preview {
    MealPlannerView()
}

#Preview {
    GroceryListSheet(groceryList: GroceryList(aisles: [
        "produce": ["Lettuce", "Tomatoes", "Onions"],
        "meat": ["Chicken breast"],
        "dairy": ["Shredded cheese"],
        "pantry": ["Pasta", "Marinara sauce"]
    ]), isPantryFiltered: false)
}

#Preview {
    GroceryListSheet(groceryList: nil, isPantryFiltered: false)
}
