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

                            Spacer()
                        }
                        .padding(.horizontal, DS.Spacing.md)
                        .padding(.top, DS.Spacing.sm)
                        .padding(.bottom, DS.Spacing.sm)
                        .background(DS.Colors.background)

                        // List with swipe actions
                        List {
                            ForEach(artifacts) { artifact in
                                NavigationLink(destination: ArtifactDetailView(artifact: artifact)) {
                                    ArtifactCardContent(artifact: artifact)
                                }
                                .listRowInsets(EdgeInsets(top: DS.Spacing.sm, leading: DS.Spacing.md, bottom: DS.Spacing.sm, trailing: DS.Spacing.md))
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
                Text(artifact.artifactType == .mealPlan ? "Meal Plan" : "Bedtime Routine")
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

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: DS.Spacing.md) {
                // Type and date
                HStack {
                    Text(artifact.artifactType == .mealPlan ? "Meal Plan" : "Bedtime Routine")
                        .font(DS.Typography.labelMedium)
                        .foregroundColor(DS.Colors.primary)
                        .padding(.horizontal, DS.Spacing.sm)
                        .padding(.vertical, DS.Spacing.xxs)
                        .background(DS.Colors.primary.opacity(0.1))
                        .cornerRadius(DS.Radius.sm)

                    Spacer()

                    Text(formatDate(artifact.createdAt))
                        .font(DS.Typography.labelMedium)
                        .foregroundColor(DS.Colors.textSecondary)
                }

                // Content
                if let planText = artifact.payload["plan_text"]?.value as? String {
                    Text(planText)
                        .font(DS.Typography.bodyLarge)
                        .foregroundColor(DS.Colors.textPrimary)
                        .padding(DS.Spacing.md)
                        .background(DS.Colors.surface)
                        .cornerRadius(DS.Radius.md)
                }

                // Show grocery list if meal plan
                if artifact.artifactType == .mealPlan,
                   let groceryData = artifact.payload["grocery"]?.value as? [String: Any],
                   let aisles = groceryData["aisles"] as? [String: [String]] {

                    Text("Grocery List")
                        .font(DS.Typography.titleMedium)
                        .foregroundColor(DS.Colors.textPrimary)
                        .padding(.top, DS.Spacing.md)

                    ForEach(aisles.keys.sorted(), id: \.self) { aisle in
                        if let items = aisles[aisle], !items.isEmpty {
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
                                }
                            }
                            .padding(DS.Spacing.md)
                            .background(DS.Colors.surface)
                            .cornerRadius(DS.Radius.md)
                        }
                    }
                }

                // Show routine steps if routine
                if artifact.artifactType == .bedtimeRoutine,
                   let stepsData = artifact.payload["steps"]?.value as? [[String: Any]] {

                    Text("Routine Steps")
                        .font(DS.Typography.titleMedium)
                        .foregroundColor(DS.Colors.textPrimary)
                        .padding(.top, DS.Spacing.md)

                    ForEach(Array(stepsData.enumerated()), id: \.offset) { _, step in
                        if let timeLabel = step["time_label"] as? String,
                           let title = step["title"] as? String,
                           let description = step["description"] as? String {

                            VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                                HStack {
                                    Text(timeLabel)
                                        .font(DS.Typography.labelMedium)
                                        .foregroundColor(DS.Colors.primary)
                                        .padding(.horizontal, DS.Spacing.sm)
                                        .padding(.vertical, DS.Spacing.xxs)
                                        .background(DS.Colors.primary.opacity(0.1))
                                        .cornerRadius(DS.Radius.sm)
                                    Spacer()
                                }

                                Text(title)
                                    .font(DS.Typography.titleSmall)
                                    .foregroundColor(DS.Colors.textPrimary)

                                Text(description)
                                    .font(DS.Typography.bodyMedium)
                                    .foregroundColor(DS.Colors.textSecondary)
                            }
                            .padding(DS.Spacing.md)
                            .background(DS.Colors.surface)
                            .cornerRadius(DS.Radius.md)
                        }
                    }
                }
            }
            .padding(DS.Spacing.md)
        }
        .background(DS.Colors.background)
        .navigationTitle(artifact.title)
        .navigationBarTitleDisplayMode(.inline)
    }

    private func formatDate(_ date: Date) -> String {
        let displayFormatter = DateFormatter()
        displayFormatter.dateStyle = .long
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
