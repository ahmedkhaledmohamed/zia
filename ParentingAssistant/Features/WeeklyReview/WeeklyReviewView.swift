import SwiftUI

/// Weekly family review view showing AI-generated summary and stats
struct WeeklyReviewView: View {
    @StateObject private var client = WeeklyReviewClient()
    @Environment(\.dismiss) private var dismiss
    @State private var showPaywall = false  // M-PAY.3: Paywall sheet

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: DS.Spacing.xl) {
                    if client.isLoading && client.review == nil {
                        loadingView
                    } else if let review = client.review {
                        reviewContent(review)
                    } else if let error = client.error {
                        errorView(error)
                    } else {
                        emptyView
                    }
                }
                .padding(DS.Spacing.lg)
            }
            .background(DS.Colors.background)
            .navigationTitle("Weekly Review")
            .navigationBarTitleDisplayMode(.large)
            .toolbar {
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button {
                        dismiss()
                    } label: {
                        Image(systemName: "xmark.circle.fill")
                            .foregroundColor(DS.Colors.textTertiary)
                    }
                }
            }
            .task {
                await loadReview()
            }
            .refreshable {
                await loadReview()
            }
            .sheet(isPresented: $showPaywall) {
                PaywallView(triggerReason: "feature_gate")
            }
        }
    }

    // MARK: - Review Content

    @ViewBuilder
    private func reviewContent(_ review: WeeklyReviewResponse) -> some View {
        // Header with date range
        VStack(alignment: .leading, spacing: DS.Spacing.xs) {
            HStack(spacing: DS.Spacing.sm) {
                Image(systemName: "chart.bar.doc.horizontal")
                    .font(.system(size: 24))
                    .foregroundColor(DS.Colors.primary)

                Text("Your Week in Review")
                    .font(DS.Typography.title.font)
                    .foregroundColor(DS.Colors.textPrimary)
            }

            Text(review.dateRangeFormatted)
                .font(DS.Typography.body.font)
                .foregroundColor(DS.Colors.textSecondary)
        }

        // Stats cards
        statsCards(review.stats)

        // AI-generated review text
        reviewTextSection(review.text)

        // Regenerate button
        regenerateButton
    }

    // MARK: - Stats Cards

    @ViewBuilder
    private func statsCards(_ stats: WeeklyStats) -> some View {
        LazyVGrid(columns: [
            GridItem(.flexible()),
            GridItem(.flexible()),
        ], spacing: DS.Spacing.md) {
            StatCard(
                icon: "moon.fill",
                iconColor: DS.Colors.featureRoutines,
                value: "\(stats.routinesCompleted)/\(max(stats.routinesTotal, 7))",
                label: "Routines",
                progress: stats.routineCompletionPercent / 100
            )

            StatCard(
                icon: "flame.fill",
                iconColor: .orange,
                value: "\(stats.streakDays)",
                label: "Day Streak",
                progress: min(Double(stats.streakDays) / 7, 1)
            )

            StatCard(
                icon: "fork.knife",
                iconColor: DS.Colors.featureMeals,
                value: "\(stats.mealsPlanned)",
                label: "Meal Plans",
                progress: min(Double(stats.mealsPlanned) / 3, 1)
            )

            StatCard(
                icon: "cart.fill",
                iconColor: DS.Colors.primary,
                value: "\(stats.groceryTrips)",
                label: "Grocery Trips",
                progress: min(Double(stats.groceryTrips) / 2, 1)
            )
        }
    }

    // MARK: - Review Text Section

    @ViewBuilder
    private func reviewTextSection(_ text: String) -> some View {
        VStack(alignment: .leading, spacing: DS.Spacing.md) {
            // Parse and display the review sections
            ForEach(parseReviewSections(text), id: \.title) { section in
                ReviewSectionView(section: section)
            }
        }
    }

    // MARK: - Regenerate Button

    private var regenerateButton: some View {
        Button {
            guard GateService.shared.canAccess(feature: .weeklyReview) else {
                showPaywall = true
                return
            }
            Task {
                try? await client.generateReview()
            }
        } label: {
            HStack {
                Image(systemName: "arrow.clockwise")
                Text("Generate New Review")
            }
            .font(DS.Typography.labelMedium)
            .foregroundColor(DS.Colors.primary)
            .padding(.vertical, DS.Spacing.sm)
        }
        .disabled(client.isLoading)
        .opacity(client.isLoading ? 0.5 : 1)
    }

    // MARK: - Loading View

    private var loadingView: some View {
        VStack(spacing: DS.Spacing.lg) {
            ProgressView()
                .scaleEffect(1.5)

            Text("Analyzing your week...")
                .font(DS.Typography.body.font)
                .foregroundColor(DS.Colors.textSecondary)
        }
        .frame(maxWidth: .infinity, minHeight: 300)
    }

    // MARK: - Error View

    private func errorView(_ error: String) -> some View {
        VStack(spacing: DS.Spacing.md) {
            Image(systemName: "exclamationmark.triangle")
                .font(.system(size: 40))
                .foregroundColor(.orange)

            Text("Unable to load review")
                .font(DS.Typography.titleSmall)

            Text(error)
                .font(DS.Typography.caption.font)
                .foregroundColor(DS.Colors.textSecondary)
                .multilineTextAlignment(.center)

            Button("Try Again") {
                Task { await loadReview() }
            }
            .buttonStyle(.borderedProminent)
        }
        .frame(maxWidth: .infinity, minHeight: 300)
    }

    // MARK: - Empty View

    private var emptyView: some View {
        VStack(spacing: DS.Spacing.md) {
            Image(systemName: "chart.bar.doc.horizontal")
                .font(.system(size: 40))
                .foregroundColor(DS.Colors.textTertiary)

            Text("No review available yet")
                .font(DS.Typography.titleSmall)

            Text("Use Zia throughout the week to see your personalized review!")
                .font(DS.Typography.body.font)
                .foregroundColor(DS.Colors.textSecondary)
                .multilineTextAlignment(.center)
        }
        .frame(maxWidth: .infinity, minHeight: 300)
    }

    // MARK: - Helpers

    private func loadReview() async {
        do {
            try await client.fetchWeeklyReview()
        } catch {
            print("Failed to load weekly review: \(error)")
        }
    }

    /// Parse the review text into sections
    private func parseReviewSections(_ text: String) -> [ReviewSection] {
        var sections: [ReviewSection] = []

        let sectionPatterns: [(String, String, String, Color)] = [
            ("🎉", "This Week's Wins", "checkmark.circle.fill", Color.green),
            ("📈", "Patterns & Insights", "chart.line.uptrend.xyaxis", Color.blue),
            ("💡", "Suggestions", "lightbulb.fill", Color.yellow),
            ("🔥", "Streak Status", "flame.fill", Color.orange),
        ]

        for (emoji, title, icon, color) in sectionPatterns {
            if let range = text.range(of: emoji) ?? text.range(of: title, options: .caseInsensitive) {
                let startIndex = range.upperBound

                // Find end of section (next emoji or end)
                var endIndex = text.endIndex
                for (nextEmoji, _, _, _) in sectionPatterns {
                    if nextEmoji != emoji,
                       let nextRange = text.range(of: nextEmoji, range: startIndex..<text.endIndex) {
                        if nextRange.lowerBound < endIndex {
                            endIndex = nextRange.lowerBound
                        }
                    }
                }

                let content = String(text[startIndex..<endIndex])
                    .trimmingCharacters(in: .whitespacesAndNewlines)
                    .replacingOccurrences(of: "**", with: "")
                    .replacingOccurrences(of: "##", with: "")
                    .replacingOccurrences(of: title, with: "")
                    .trimmingCharacters(in: .whitespacesAndNewlines)

                if !content.isEmpty {
                    sections.append(ReviewSection(
                        emoji: emoji,
                        title: title,
                        content: content,
                        icon: icon,
                        color: color
                    ))
                }
            }
        }

        // If no sections parsed, show full text
        if sections.isEmpty && !text.isEmpty {
            sections.append(ReviewSection(
                emoji: "📋",
                title: "Your Review",
                content: text,
                icon: "doc.text",
                color: DS.Colors.primary
            ))
        }

        return sections
    }
}

// MARK: - Supporting Views

struct ReviewSection: Hashable {
    let emoji: String
    let title: String
    let content: String
    let icon: String
    let color: Color

    func hash(into hasher: inout Hasher) {
        hasher.combine(title)
    }

    static func == (lhs: ReviewSection, rhs: ReviewSection) -> Bool {
        lhs.title == rhs.title
    }
}

struct ReviewSectionView: View {
    let section: ReviewSection

    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            // Section header
            HStack(spacing: DS.Spacing.xs) {
                Text(section.emoji)
                    .font(.title2)

                Text(section.title)
                    .font(DS.Typography.titleSmall)
                    .foregroundColor(DS.Colors.textPrimary)
            }

            // Section content
            Text(section.content)
                .font(DS.Typography.body.font)
                .foregroundColor(DS.Colors.textSecondary)
                .fixedSize(horizontal: false, vertical: true)
        }
        .padding(DS.Spacing.md)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
    }
}

struct StatCard: View {
    let icon: String
    let iconColor: Color
    let value: String
    let label: String
    let progress: Double

    var body: some View {
        VStack(spacing: DS.Spacing.sm) {
            // Icon and value
            HStack {
                Image(systemName: icon)
                    .font(.title3)
                    .foregroundColor(iconColor)

                Spacer()

                Text(value)
                    .font(DS.Typography.title.font)
                    .foregroundColor(DS.Colors.textPrimary)
            }

            // Progress bar
            GeometryReader { geometry in
                ZStack(alignment: .leading) {
                    RoundedRectangle(cornerRadius: 2)
                        .fill(DS.Colors.border)
                        .frame(height: 4)

                    RoundedRectangle(cornerRadius: 2)
                        .fill(iconColor)
                        .frame(width: geometry.size.width * progress, height: 4)
                }
            }
            .frame(height: 4)

            // Label
            Text(label)
                .font(DS.Typography.caption.font)
                .foregroundColor(DS.Colors.textSecondary)
                .frame(maxWidth: .infinity, alignment: .leading)
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
    }
}

// MARK: - Preview

#Preview {
    WeeklyReviewView()
}
