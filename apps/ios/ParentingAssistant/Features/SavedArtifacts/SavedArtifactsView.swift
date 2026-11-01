import SwiftUI

/// View for displaying saved AI artifacts (meal plans and routines)
struct SavedArtifactsView: View {
    @StateObject private var artifactsClient = ArtifactsClient()
    @State private var artifacts: [Artifact] = []
    @State private var selectedFilter: ArtifactType?
    @State private var isLoading = false
    @State private var errorMessage: String?

    var body: some View {
        NavigationStack {
            ZStack {
                if isLoading {
                    DSLoadingView(message: "Loading saved items...")
                } else if artifacts.isEmpty {
                    // Empty state
                    DSEmptyStateView(
                        icon: "tray",
                        title: "Nothing saved yet",
                        message: "Save your plans to revisit them anytime."
                    )
                } else {
                    // List of artifacts with swipe-to-delete
                    VStack(spacing: 0) {
                        // Filter chips
                        ScrollView(.horizontal, showsIndicators: false) {
                            HStack(spacing: DS.Spacing.sm) {
                                PresetChip(
                                    label: "All",
                                    isSelected: selectedFilter == nil
                                ) {
                                    selectedFilter = nil
                                    loadArtifacts()
                                }

                                PresetChip(
                                    label: "Meal Plans",
                                    isSelected: selectedFilter == .mealPlan
                                ) {
                                    selectedFilter = .mealPlan
                                    loadArtifacts()
                                }

                                PresetChip(
                                    label: "Routines",
                                    isSelected: selectedFilter == .bedtimeRoutine
                                ) {
                                    selectedFilter = .bedtimeRoutine
                                    loadArtifacts()
                                }

                                PresetChip(
                                    label: "Chores",
                                    isSelected: selectedFilter == .choreSchedule
                                ) {
                                    selectedFilter = .choreSchedule
                                    loadArtifacts()
                                }
                            }
                        }
                        .padding(.horizontal, DS.Spacing.lg)
                        .padding(.top, DS.Spacing.sm)
                        .padding(.bottom, DS.Spacing.sm)
                        .background(DS.Colors.background)

                        // List with swipe actions
                        List {
                            ForEach(artifacts) { artifact in
                                NavigationLink(destination: ArtifactDetailView(artifact: artifact)) {
                                    ArtifactCardContent(artifact: artifact)
                                }
                                .listRowInsets(EdgeInsets(top: DS.Spacing.sm, leading: DS.Spacing.lg, bottom: DS.Spacing.sm, trailing: DS.Spacing.lg))
                                .listRowBackground(DS.Colors.background)
                                .swipeActions(edge: .trailing, allowsFullSwipe: true) {
                                    Button(role: .destructive) {
                                        deleteArtifact(artifact)
                                    } label: {
                                        Label("Delete", systemImage: "trash")
                                    }
                                }
                            }
                        }
                        .listStyle(.plain)
                        .scrollContentBackground(.hidden)
                    }
                }

                // Error message overlay
                if let error = errorMessage {
                    VStack {
                        Spacer()
                        DSErrorBannerView(message: error) {
                            errorMessage = nil
                            loadArtifacts()
                        }
                        .padding(DS.Spacing.md)
                    }
                }
            }
            .background(DS.Colors.background)
            .navigationTitle("Saved Items")
            .navigationBarTitleDisplayMode(.large)
            .onAppear {
                Analytics.capture("screen_viewed", properties: ["screen": "saved_artifacts"])
                if artifacts.isEmpty && !isLoading {
                    loadArtifacts()
                }
            }
        }
    }

    private func loadArtifacts() {
        Task {
            await MainActor.run {
                isLoading = true
                errorMessage = nil
            }

            do {
                let result = try await artifactsClient.listArtifacts(
                    type: selectedFilter,
                    limit: 50
                )
                await MainActor.run {
                    self.artifacts = result
                    self.isLoading = false
                }
            } catch {
                await MainActor.run {
                    self.isLoading = false
                    // Show friendly error message instead of raw JSON
                    if (error as NSError).domain == "api" && (error as NSError).code == 404 {
                        self.errorMessage = "Unable to load saved items. Please try again later."
                    } else if (error as NSError).domain == "ArtifactsClient" && (error as NSError).code == 401 {
                        self.errorMessage = "Please sign in to view saved items."
                    } else {
                        self.errorMessage = "Failed to load saved items. Please try again."
                    }
                }
            }
        }
    }

    private func deleteArtifact(_ artifact: Artifact) {
        Task {
            do {
                // Call backend to delete
                try await artifactsClient.deleteArtifact(id: artifact.id)

                // Optimistically update UI after successful deletion
                await MainActor.run {
                    artifacts.removeAll { $0.id == artifact.id }
                }
            } catch {
                // Show error message if deletion fails
                await MainActor.run {
                    if (error as NSError).domain == "ArtifactsClient" && (error as NSError).code == 401 {
                        self.errorMessage = "Please sign in to delete items."
                    } else if (error as NSError).domain == "api" && (error as NSError).code == 404 {
                        self.errorMessage = "Item not found or already deleted."
                        // Remove from local list anyway since it's gone
                        artifacts.removeAll { $0.id == artifact.id }
                    } else {
                        self.errorMessage = "Failed to delete item. Please try again."
                    }
                }
            }
        }
    }
}

// MARK: - Artifact Card Content

struct ArtifactCardContent: View {
    let artifact: Artifact

    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            // Type badge and date
            HStack {
                Text(artifactTypeLabel(artifact.artifactType))
                    .font(DS.Typography.labelSmall)
                    .foregroundColor(DS.Colors.primary)
                    .padding(.horizontal, DS.Spacing.sm)
                    .padding(.vertical, DS.Spacing.xxs)
                    .background(DS.Colors.primary.opacity(0.1))
                    .cornerRadius(DS.Radius.sm)

                Spacer()

                Text(formatDate(artifact.createdAt))
                    .font(DS.Typography.labelSmall)
                    .foregroundColor(DS.Colors.textTertiary)
            }

            // Title
            Text(artifact.title)
                .font(DS.Typography.titleSmall)
                .foregroundColor(DS.Colors.textPrimary)
                .lineLimit(2)

            // Preview of content
            if let planText = artifact.payload["plan_text"]?.value as? String {
                Text(planText)
                    .font(DS.Typography.bodyMedium)
                    .foregroundColor(DS.Colors.textSecondary)
                    .lineLimit(3)
            }
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
        .shadow(color: Color.black.opacity(0.03), radius: 4, x: 0, y: 2)
    }

    private func artifactTypeLabel(_ type: ArtifactType) -> String {
        switch type {
        case .mealPlan:
            return "Meal Plan"
        case .bedtimeRoutine:
            return "Bedtime Routine"
        case .choreSchedule:
            return "Chore Schedule"
        }
    }

    private func formatDate(_ date: Date) -> String {
        let displayFormatter = DateFormatter()
        displayFormatter.dateStyle = .medium
        displayFormatter.timeStyle = .none
        return displayFormatter.string(from: date)
    }
}

// MARK: - Artifact Detail View

struct ArtifactDetailView: View {
    let artifact: Artifact
    @StateObject private var calendarManager = CalendarManager.shared
    @State private var isAddingToCalendar = false
    @State private var errorMessage: String?
    @State private var successMessage: String?
    @State private var showShopping = false
    @State private var showRoutineRun = false

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: DS.Spacing.lg) {
                // Type and date header
                HStack {
                    Text(artifactTypeLabel(artifact.artifactType))
                        .font(DS.Typography.labelMedium)
                        .foregroundColor(DS.Colors.primary)
                        .padding(.horizontal, DS.Spacing.md)
                        .padding(.vertical, DS.Spacing.sm)
                        .background(DS.Colors.primary.opacity(0.1))
                        .cornerRadius(DS.Radius.md)

                    Spacer()

                    VStack(alignment: .trailing, spacing: 2) {
                        Text(formatDate(artifact.createdAt))
                            .font(DS.Typography.labelMedium)
                            .foregroundColor(DS.Colors.textSecondary)
                        Text(formatTime(artifact.createdAt))
                            .font(DS.Typography.labelSmall)
                            .foregroundColor(DS.Colors.textTertiary)
                    }
                }

                // Main content section
                if let plan = artifact.structuredMealPlan {
                    SavedMealPlanContent(plan: plan)
                } else if let planText = artifact.payload["plan_text"]?.value as? String, !planText.isEmpty {
                    VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                        Text(planText)
                            .font(DS.Typography.bodyLarge)
                            .foregroundColor(DS.Colors.textPrimary)
                            .lineSpacing(4)
                    }
                    .padding(DS.Spacing.md)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .background(DS.Colors.surface)
                    .cornerRadius(DS.Radius.md)
                    .shadow(color: Color.black.opacity(0.02), radius: 2, x: 0, y: 1)
                } else {
                    // Fallback if plan_text is missing
                    VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                        Text("No description available")
                            .font(DS.Typography.bodyMedium)
                            .foregroundColor(DS.Colors.textTertiary)
                            .italic()
                    }
                    .padding(DS.Spacing.md)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .background(DS.Colors.surface)
                    .cornerRadius(DS.Radius.md)
                }

                // Error message
                if let error = errorMessage {
                    DSErrorBannerView(message: error)
                }

                // Success message
                if let success = successMessage {
                    DSSuccessBannerView(message: success)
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
                    Text("Calendar access is off. Turn it on in Settings to add to your calendar.")
                        .font(DS.Typography.bodySmall)
                        .foregroundColor(DS.Colors.textSecondary)
                        .padding(DS.Spacing.md)
                        .background(DS.Colors.surface)
                        .cornerRadius(DS.Radius.md)
                }

                if let plan = artifact.structuredMealPlan, !plan.groceries.isEmpty {
                    DSButton("Start Shopping", icon: "cart.fill", style: .primary) {
                        showShopping = true
                    }
                }

                // Show grocery list if meal plan
                if artifact.artifactType == .mealPlan, artifact.structuredMealPlan == nil,
                   let groceryData = artifact.payload["grocery"]?.value as? [String: AnyCodable],
                   let aislesAnyCodable = groceryData["aisles"]?.value as? [String: AnyCodable] {

                    // Convert [String: AnyCodable] to [String: [String]]
                    let aisles = aislesAnyCodable.compactMapValues { anyCodable -> [String]? in
                        guard let arrayOfAnyCodable = anyCodable.value as? [AnyCodable] else { return nil }
                        return arrayOfAnyCodable.compactMap { $0.value as? String }
                    }

                    if !aisles.isEmpty {

                    Divider()
                        .padding(.vertical, DS.Spacing.sm)

                    // Section header with icon
                    HStack(spacing: DS.Spacing.sm) {
                        Image(systemName: "cart.fill")
                            .foregroundColor(DS.Colors.primary)
                            .font(.system(size: 20))
                        Text("Grocery List")
                            .font(DS.Typography.titleMedium)
                            .foregroundColor(DS.Colors.textPrimary)
                    }

                    ForEach(aisles.keys.sorted(), id: \.self) { aisle in
                        if let items = aisles[aisle], !items.isEmpty {
                            VStack(alignment: .leading, spacing: DS.Spacing.md) {
                                // Aisle header
                                Text(aisle.capitalized)
                                    .font(DS.Typography.titleSmall)
                                    .foregroundColor(DS.Colors.textPrimary)
                                    .fontWeight(.semibold)

                                // Items list
                                VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                                    ForEach(items, id: \.self) { item in
                                        HStack(spacing: DS.Spacing.sm) {
                                            Image(systemName: "circle.fill")
                                                .foregroundColor(DS.Colors.primary.opacity(0.3))
                                                .font(.system(size: 8))
                                            Text(item)
                                                .font(DS.Typography.bodyMedium)
                                                .foregroundColor(DS.Colors.textPrimary)
                                            Spacer()
                                        }
                                    }
                                }
                            }
                            .padding(DS.Spacing.md)
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .background(DS.Colors.surface)
                            .cornerRadius(DS.Radius.md)
                            .shadow(color: Color.black.opacity(0.02), radius: 2, x: 0, y: 1)
                        }
                    }
                    }
                }

                // Show chore schedule if chores
                if artifact.artifactType == .choreSchedule,
                   let daysData = artifact.payload["days"]?.value as? [[String: AnyCodable]],
                   !daysData.isEmpty {

                    Divider()
                        .padding(.vertical, DS.Spacing.sm)

                    // Section header with icon
                    HStack(spacing: DS.Spacing.sm) {
                        Image(systemName: "checkmark.circle.fill")
                            .foregroundColor(DS.Colors.primary)
                            .font(.system(size: 20))
                        Text("Weekly Schedule")
                            .font(DS.Typography.titleMedium)
                            .foregroundColor(DS.Colors.textPrimary)
                    }

                    ForEach(Array(daysData.enumerated()), id: \.offset) { index, dayDict in
                        if let label = dayDict["label"]?.value as? String,
                           let tasksArray = dayDict["tasks"]?.value as? [[String: AnyCodable]] {

                            VStack(alignment: .leading, spacing: DS.Spacing.md) {
                                // Day header with task count
                                HStack {
                                    Text(label)
                                        .font(DS.Typography.titleSmall)
                                        .foregroundColor(DS.Colors.textPrimary)
                                        .fontWeight(.semibold)

                                    Spacer()

                                    // Task count badge
                                    Text("\(tasksArray.count)")
                                        .font(DS.Typography.labelMedium)
                                        .foregroundColor(DS.Colors.primary)
                                        .padding(.horizontal, DS.Spacing.sm)
                                        .padding(.vertical, DS.Spacing.xxs)
                                        .background(DS.Colors.primary.opacity(0.1))
                                        .cornerRadius(DS.Radius.sm)
                                }

                                // Tasks list
                                VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                                    ForEach(Array(tasksArray.enumerated()), id: \.offset) { taskIndex, taskDict in
                                        if let title = taskDict["title"]?.value as? String {
                                            HStack(spacing: DS.Spacing.sm) {
                                                // Checkbox icon
                                                Image(systemName: "circle")
                                                    .foregroundColor(DS.Colors.textTertiary)
                                                    .font(.system(size: 12))

                                                // Task title
                                                Text(title)
                                                    .font(DS.Typography.bodyMedium)
                                                    .foregroundColor(DS.Colors.textPrimary)

                                                Spacer()

                                                // Assignee if available
                                                if let assignee = taskDict["assignee"]?.value as? String {
                                                    Text(assignee)
                                                        .font(DS.Typography.labelSmall)
                                                        .foregroundColor(.white)
                                                        .padding(.horizontal, DS.Spacing.sm)
                                                        .padding(.vertical, DS.Spacing.xxs)
                                                        .background(DS.Colors.primary)
                                                        .cornerRadius(DS.Radius.sm)
                                                }

                                                // Duration if available
                                                if let duration = taskDict["duration_minutes"]?.value as? Int {
                                                    Text("\(duration)m")
                                                        .font(DS.Typography.labelSmall)
                                                        .foregroundColor(DS.Colors.textTertiary)
                                                }
                                            }
                                            .padding(.vertical, DS.Spacing.xxs)
                                        }
                                    }
                                }
                            }
                            .padding(DS.Spacing.md)
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .background(DS.Colors.surface)
                            .cornerRadius(DS.Radius.md)
                            .shadow(color: Color.black.opacity(0.02), radius: 2, x: 0, y: 1)
                        }
                    }
                }

                // Show routine steps if routine
                if !artifact.runnableRoutineSteps.isEmpty {
                    Text("Routine Steps")
                        .font(DS.Typography.titleMedium)
                    ForEach(artifact.runnableRoutineSteps) { step in
                        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                            Text("\(step.order + 1). \(step.title) · \(step.durationMinutes) min")
                                .font(DS.Typography.bodyMedium)
                            Text(step.description)
                                .foregroundStyle(DS.Colors.textSecondary)
                        }
                    }
                    Button("Start Routine") { showRoutineRun = true }
                        .buttonStyle(.borderedProminent)
                } else if artifact.artifactType == .bedtimeRoutine,
                   let stepsData = artifact.payload["steps"]?.value as? [[String: Any]],
                   !stepsData.isEmpty {

                    Divider()
                        .padding(.vertical, DS.Spacing.sm)

                    // Section header with icon
                    HStack(spacing: DS.Spacing.sm) {
                        Image(systemName: "moon.stars.fill")
                            .foregroundColor(DS.Colors.primary)
                            .font(.system(size: 20))
                        Text("Routine Steps")
                            .font(DS.Typography.titleMedium)
                            .foregroundColor(DS.Colors.textPrimary)
                    }

                    ForEach(Array(stepsData.enumerated()), id: \.offset) { index, step in
                        if let timeLabel = step["time_label"] as? String,
                           let title = step["title"] as? String,
                           let description = step["description"] as? String {

                            VStack(alignment: .leading, spacing: DS.Spacing.md) {
                                // Time label and step number
                                HStack(spacing: DS.Spacing.sm) {
                                    // Step number badge
                                    ZStack {
                                        Circle()
                                            .fill(DS.Colors.primary.opacity(0.1))
                                            .frame(width: 28, height: 28)
                                        Text("\(index + 1)")
                                            .font(DS.Typography.labelMedium)
                                            .foregroundColor(DS.Colors.primary)
                                            .fontWeight(.semibold)
                                    }

                                    Text(timeLabel)
                                        .font(DS.Typography.labelMedium)
                                        .foregroundColor(DS.Colors.primary)
                                        .padding(.horizontal, DS.Spacing.md)
                                        .padding(.vertical, DS.Spacing.sm)
                                        .background(DS.Colors.primary.opacity(0.1))
                                        .cornerRadius(DS.Radius.md)

                                    Spacer()
                                }

                                // Step title
                                Text(title)
                                    .font(DS.Typography.titleSmall)
                                    .foregroundColor(DS.Colors.textPrimary)
                                    .fontWeight(.semibold)

                                // Step description
                                Text(description)
                                    .font(DS.Typography.bodyMedium)
                                    .foregroundColor(DS.Colors.textSecondary)
                                    .lineSpacing(2)
                            }
                            .padding(DS.Spacing.md)
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .background(DS.Colors.surface)
                            .cornerRadius(DS.Radius.md)
                            .shadow(color: Color.black.opacity(0.02), radius: 2, x: 0, y: 1)
                        }
                    }
                }
            }
            .padding(DS.Spacing.lg)
        }
        .background(DS.Colors.background)
        .navigationTitle(artifact.title)
        .navigationBarTitleDisplayMode(.inline)
        .sheet(isPresented: $showShopping) {
            if let plan = artifact.structuredMealPlan {
                GroceryChecklistView(items: plan.groceryList.sessionItems, artifactId: artifact.id,
                                     onComplete: { showShopping = false })
            }
        }
        .fullScreenCover(isPresented: $showRoutineRun) {
            RoutineRunView(steps: artifact.runnableRoutineSteps, routineType: "bedtime", artifactId: artifact.id,
                           onComplete: { showRoutineRun = false }, onAbandon: { showRoutineRun = false })
        }
        .onAppear {
            calendarManager.checkAuthorizationStatus()
        }
    }

    private func addToCalendar() {
        Task {
            isAddingToCalendar = true
            errorMessage = nil
            successMessage = nil

            // Request authorization if needed
            let authorized = await calendarManager.requestAccessIfNeeded()

            guard authorized else {
                await MainActor.run {
                    errorMessage = "Calendar access is required. Please enable it in Settings."
                    isAddingToCalendar = false
                }
                return
            }

            // Create event with artifact
            do {
                try await calendarManager.createEvent(
                    for: artifact,
                    kind: artifact.artifactType
                )

                await MainActor.run {
                    successMessage = "Added to calendar successfully!"
                    isAddingToCalendar = false

                    DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
                        successMessage = nil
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

    private func artifactTypeLabel(_ type: ArtifactType) -> String {
        switch type {
        case .mealPlan:
            return "Meal Plan"
        case .bedtimeRoutine:
            return "Bedtime Routine"
        case .choreSchedule:
            return "Chore Schedule"
        }
    }

    private func formatDate(_ date: Date) -> String {
        let displayFormatter = DateFormatter()
        displayFormatter.dateStyle = .medium
        displayFormatter.timeStyle = .none
        return displayFormatter.string(from: date)
    }

    private func formatTime(_ date: Date) -> String {
        let displayFormatter = DateFormatter()
        displayFormatter.dateStyle = .none
        displayFormatter.timeStyle = .short
        return displayFormatter.string(from: date)
    }
}

// MARK: - Previews

#Preview {
    SavedArtifactsView()
}


/// Saved recipe details use the same structured amounts as the shopping request.
private struct SavedMealPlanContent: View {
    let plan: StructuredMealPlan

    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.lg) {
            Text("Saved dinners")
                .font(DS.Typography.titleMedium)
            Text("Day numbers follow this saved plan. It has not been assigned calendar dates.")
                .font(DS.Typography.bodySmall)
                .foregroundColor(DS.Colors.textSecondary)
            ForEach(Array(plan.meals.enumerated()), id: \.offset) { _, meal in
                DisclosureGroup {
                    VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                        Text("Ingredients").font(DS.Typography.labelLarge)
                        ForEach(Array(meal.ingredients.enumerated()), id: \.offset) { _, item in
                            Text("\(item.name): \(quantity(item.quantity, unit: item.unit))")
                                .font(DS.Typography.bodyMedium)
                        }
                        Text("Method").font(DS.Typography.labelLarge)
                        ForEach(Array(meal.instructions.enumerated()), id: \.offset) { index, step in
                            Text("\(index + 1). \(step)").font(DS.Typography.bodyMedium)
                        }
                        Text("Recipe reference: \(meal.recipe_id). Source and kitchen review status are not available in this saved plan. Check ingredients and product labels for your household.")
                            .font(DS.Typography.bodySmall)
                            .foregroundColor(DS.Colors.textSecondary)
                    }
                    .padding(.vertical, DS.Spacing.sm)
                    .frame(maxWidth: .infinity, alignment: .leading)
                } label: {
                    VStack(alignment: .leading, spacing: DS.Spacing.xs) {
                        Text("Day \(meal.day): \(meal.title)")
                            .font(DS.Typography.labelLarge)
                            .foregroundColor(DS.Colors.textPrimary)
                        Text("\(meal.servings) servings")
                            .font(DS.Typography.caption.font)
                            .foregroundColor(DS.Colors.textSecondary)
                    }
                }
                .padding(DS.Spacing.md)
                .background(DS.Colors.surface)
                .cornerRadius(DS.Radius.md)
            }
            DisclosureGroup("Shopping quantities") {
                VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                    ForEach(Array(plan.groceries.enumerated()), id: \.offset) { _, item in
                        Text("\(item.name): \(quantity(item.quantity, unit: item.unit))")
                            .font(DS.Typography.bodyMedium)
                    }
                }
                .padding(.vertical, DS.Spacing.sm)
            }
        }
    }

    private func quantity(_ value: Double?, unit: String) -> String {
        guard let value else { return "Check quantity" }
        return [value.formatted(.number.precision(.fractionLength(0...3))), unit]
            .filter { !$0.isEmpty }.joined(separator: " ")
    }
}
