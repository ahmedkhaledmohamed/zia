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
                    ProgressView("Loading saved items...")
                        .padding()
                } else if artifacts.isEmpty {
                    // Empty state
                    VStack(spacing: DS.Spacing.md) {
                        Image(systemName: "tray")
                            .font(.system(size: 64))
                            .foregroundColor(DS.Colors.textTertiary)
                        Text("No saved items yet")
                            .font(DS.Typography.titleMedium)
                            .foregroundColor(DS.Colors.textPrimary)
                        Text("Save meal plans and routines to access them later")
                            .font(DS.Typography.bodyMedium)
                            .foregroundColor(DS.Colors.textSecondary)
                            .multilineTextAlignment(.center)
                            .padding(.horizontal, DS.Spacing.xl)
                    }
                } else {
                    // List of artifacts with swipe-to-delete
                    VStack(spacing: 0) {
                        // Filter buttons
                        HStack(spacing: DS.Spacing.sm) {
                            FilterButton(
                                title: "All",
                                isSelected: selectedFilter == nil
                            ) {
                                selectedFilter = nil
                                loadArtifacts()
                            }

                            FilterButton(
                                title: "Meal Plans",
                                isSelected: selectedFilter == .mealPlan
                            ) {
                                selectedFilter = .mealPlan
                                loadArtifacts()
                            }

                            FilterButton(
                                title: "Routines",
                                isSelected: selectedFilter == .bedtimeRoutine
                            ) {
                                selectedFilter = .bedtimeRoutine
                                loadArtifacts()
                            }

                            FilterButton(
                                title: "Chores",
                                isSelected: selectedFilter == .choreSchedule
                            ) {
                                selectedFilter = .choreSchedule
                                loadArtifacts()
                            }

                            Spacer()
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
                        HStack {
                            Image(systemName: "exclamationmark.triangle.fill")
                                .foregroundColor(.red)
                            Text(error)
                                .font(DS.Typography.bodyMedium)
                                .foregroundColor(.red)
                            Spacer()
                        }
                        .padding(DS.Spacing.md)
                        .background(DS.Colors.surface)
                        .cornerRadius(DS.Radius.md)
                        .shadow(radius: 4)
                        .padding(DS.Spacing.md)
                    }
                }
            }
            .background(DS.Colors.background)
            .navigationTitle("Saved Items")
            .navigationBarTitleDisplayMode(.large)
            .onAppear {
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

// MARK: - Filter Button

struct FilterButton: View {
    let title: String
    let isSelected: Bool
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            Text(title)
                .font(DS.Typography.labelMedium)
                .foregroundColor(isSelected ? .white : DS.Colors.primary)
                .padding(.horizontal, DS.Spacing.md)
                .padding(.vertical, DS.Spacing.sm)
                .background(isSelected ? DS.Colors.primary : DS.Colors.surface)
                .cornerRadius(DS.Radius.md)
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
                if let planText = artifact.payload["plan_text"]?.value as? String, !planText.isEmpty {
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
                    HStack {
                        Image(systemName: "exclamationmark.triangle.fill")
                            .foregroundColor(.red)
                        Text(error)
                            .font(DS.Typography.bodyMedium)
                            .foregroundColor(.red)
                        Spacer()
                    }
                    .padding(DS.Spacing.md)
                    .background(DS.Colors.surface)
                    .cornerRadius(DS.Radius.md)
                }

                // Success message
                if let success = successMessage {
                    HStack {
                        Image(systemName: "checkmark.circle.fill")
                            .foregroundColor(.green)
                        Text(success)
                            .font(DS.Typography.bodyMedium)
                            .foregroundColor(.green)
                        Spacer()
                    }
                    .padding(DS.Spacing.md)
                    .background(DS.Colors.surface)
                    .cornerRadius(DS.Radius.md)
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

                // Show grocery list if meal plan
                if artifact.artifactType == .mealPlan,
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
                if artifact.artifactType == .bedtimeRoutine,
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

#Preview("Saved Artifacts - Empty") {
    SavedArtifactsView()
}

#Preview("Artifact Card Content") {
    let testArtifact = Artifact(
        id: 1,
        userId: 1,
        artifactType: .mealPlan,
        title: "Meal Plan - Nov 17, 2025",
        payload: ["plan_text": AnyCodable("Here's your weekly meal plan with 5 delicious dinners...")],
        createdAt: Date()
    )
    ArtifactCardContent(artifact: testArtifact)
        .padding()
        .background(DS.Colors.background)
}

#Preview("Meal Plan Detail - Full") {
    let mealPlanArtifact = Artifact(
        id: 1,
        userId: 1,
        artifactType: .mealPlan,
        title: "Family Meal Plan - Week of Nov 21",
        payload: [
            "plan_text": AnyCodable("""
            Here's your family-friendly meal plan for the week with 5 delicious dinners. All recipes are kid-approved and easy to prepare!

            Monday: Spaghetti with Marinara Sauce
            Tuesday: Chicken Tacos with Fresh Salsa
            Wednesday: Baked Salmon with Roasted Vegetables
            Thursday: Homemade Pizza Night
            Friday: Slow Cooker Beef Stew

            Each meal includes preparation tips and can be customized to your family's preferences.
            """),
            "grocery": AnyCodable([
                "aisles": [
                    "produce": ["tomatoes", "lettuce", "onions", "bell peppers", "carrots", "potatoes"],
                    "meat": ["ground beef", "chicken breast", "salmon fillets"],
                    "dairy": ["mozzarella cheese", "cheddar cheese", "milk"],
                    "pantry": ["pasta", "rice", "olive oil", "flour", "tomato sauce"],
                    "bakery": ["tortillas", "pizza dough"]
                ]
            ])
        ],
        createdAt: Date()
    )

    NavigationStack {
        ArtifactDetailView(artifact: mealPlanArtifact)
    }
}

#Preview("Bedtime Routine Detail - Full") {
    let routineArtifact = Artifact(
        id: 2,
        userId: 1,
        artifactType: .bedtimeRoutine,
        title: "Toddler Bedtime Routine (Ages 2-4)",
        payload: [
            "plan_text": AnyCodable("""
            A calming bedtime routine designed for toddlers aged 2-4 years. This routine helps establish healthy sleep habits and creates a peaceful transition to bedtime.

            Total Duration: ~45 minutes
            Recommended Start Time: 7:00 PM
            Target Bedtime: 7:45 PM

            This routine is flexible and can be adjusted based on your child's needs and family schedule.
            """),
            "steps": AnyCodable([
                [
                    "time_label": "7:00 PM",
                    "title": "Bath Time",
                    "description": "Warm bath with gentle soap. Keep it fun but calm with bath toys. Duration: 10-15 minutes."
                ],
                [
                    "time_label": "7:15 PM",
                    "title": "Pajamas & Teeth Brushing",
                    "description": "Get into comfy pajamas and brush teeth together. Make it a fun routine with a special toothbrush or song."
                ],
                [
                    "time_label": "7:25 PM",
                    "title": "Story Time",
                    "description": "Read 2-3 short bedtime stories. Choose calming books and let your child help turn the pages. Cuddle time is important!"
                ],
                [
                    "time_label": "7:40 PM",
                    "title": "Lights Out & Lullaby",
                    "description": "Dim the lights, sing a gentle lullaby or play soft music. Give hugs and kisses, then quietly leave the room."
                ]
            ])
        ],
        createdAt: Date()
    )

    NavigationStack {
        ArtifactDetailView(artifact: routineArtifact)
    }
}

#Preview("Artifact Detail - Minimal") {
    let minimalArtifact = Artifact(
        id: 3,
        userId: 1,
        artifactType: .mealPlan,
        title: "Quick Meal Plan",
        payload: [
            "plan_text": AnyCodable("A simple meal plan with basic ingredients.")
        ],
        createdAt: Date()
    )

    NavigationStack {
        ArtifactDetailView(artifact: minimalArtifact)
    }
}
