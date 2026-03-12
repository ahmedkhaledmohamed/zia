//
//  UsageView.swift
//  ParentingAssistant
//
//  Created for Step 39: Usage Tracking & Pricing Model
//

import SwiftUI
import Charts

struct UsageView: View {
    @StateObject private var usageClient = UsageClient()
    @State private var usageSummary: UsageSummary?
    @State private var usageTrends: UsageTrends?
    @State private var tierInfo: TierResponse?
    @State private var isLoading = true
    @State private var errorMessage: String?
    @State private var selectedPeriod = 30 // Default to 30 days
    @State private var showingTierDetails = false
    @State private var showPaywall = false  // M-PAY.5: Upgrade prompt

    private let periodOptions = [
        (7, "Last 7 Days"),
        (30, "Last 30 Days"),
        (90, "Last 90 Days")
    ]

    var body: some View {
        ScrollView {
            VStack(spacing: DS.Spacing.lg) {
                if isLoading {
                    ProgressView("Loading usage data...")
                        .padding(.vertical, DS.Spacing.xxl)
                } else if let error = errorMessage {
                    errorView(error)
                } else if let summary = usageSummary {
                    // Period Selector
                    periodSelector

                    // Usage Overview Card
                    usageOverviewCard(summary)

                    // Progress Indicators
                    progressSection(summary)

                    // Usage by Feature
                    usageByFeatureSection(summary)

                    // Trends Chart (if available)
                    if let trends = usageTrends, !trends.trends.isEmpty {
                        trendsChartSection(trends)
                    }

                    // Weekly Quota (M-PAY.5)
                    weeklyQuotaSection

                    // Tier Information
                    tierSection(summary)
                }
            }
            .padding()
        }
        .navigationTitle("Usage & Account")
        .navigationBarTitleDisplayMode(.large)
        .sheet(isPresented: $showPaywall) {
            PaywallView(triggerReason: "manual_upgrade")
        }
        .task {
            await loadUsageData()
        }
        .refreshable {
            await loadUsageData()
        }
        .sheet(isPresented: $showingTierDetails) {
            if let tierInfo = tierInfo {
                TierDetailsView(tierInfo: tierInfo)
            }
        }
    }

    // MARK: - View Components

    private var periodSelector: some View {
        Picker("Period", selection: $selectedPeriod) {
            ForEach(periodOptions, id: \.0) { days, label in
                Text(label).tag(days)
            }
        }
        .pickerStyle(.segmented)
        .onChange(of: selectedPeriod) {
            Task {
                await loadUsageData()
            }
        }
    }

    private func usageOverviewCard(_ summary: UsageSummary) -> some View {
        DSCard {
            VStack(alignment: .leading, spacing: DS.Spacing.md) {
                HStack {
                    Label(summary.tierInfo.displayName, systemImage: summary.tierInfo.tierIcon)
                        .font(.headline)
                        .foregroundColor(Color(hex: summary.tierInfo.tierColor))

                    Spacer()

                    if summary.hasReachedLimits {
                        Label("Limit Reached", systemImage: "exclamationmark.triangle.fill")
                            .font(.caption)
                            .foregroundColor(.red)
                    } else if summary.isApproachingLimits {
                        Label("Approaching Limit", systemImage: "exclamationmark.triangle")
                            .font(.caption)
                            .foregroundColor(.orange)
                    }
                }

                Divider()

                HStack(spacing: DS.Spacing.xl) {
                    VStack(alignment: .leading, spacing: DS.Spacing.xs) {
                        Text("Tokens Used")
                            .font(.caption)
                            .foregroundColor(.secondary)
                        Text(summary.formattedTotalTokens)
                            .font(.title2)
                            .fontWeight(.semibold)
                        Text("of \(summary.tierInfo.formattedMaxTokens)")
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }

                    VStack(alignment: .leading, spacing: DS.Spacing.xs) {
                        Text("Requests")
                            .font(.caption)
                            .foregroundColor(.secondary)
                        Text("\(summary.totalRequests)")
                            .font(.title2)
                            .fontWeight(.semibold)
                        Text("this period")
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }

                    Spacer()
                }

                if let lastSeen = summary.lastSeenDate {
                    Text("Last activity: \(lastSeen, style: .relative) ago")
                        .font(.caption)
                        .foregroundColor(.secondary)
                }
            }
            .padding(DS.Spacing.md)
        }
    }

    private func progressSection(_ summary: UsageSummary) -> some View {
        VStack(alignment: .leading, spacing: DS.Spacing.md) {
            Text("Usage Progress")
                .font(.headline)

            DSCard {
                VStack(spacing: DS.Spacing.md) {
                    // Token Progress
                    VStack(alignment: .leading, spacing: DS.Spacing.xs) {
                        HStack {
                            Text("Tokens")
                                .font(.subheadline)
                            Spacer()
                            Text("\(Int(summary.tokenUsagePercent))%")
                                .font(.caption)
                                .foregroundColor(.secondary)
                        }
                        ProgressView(value: summary.tokenUsagePercent, total: 100)
                            .tint(progressColor(for: summary.tokenUsagePercent))

                        Text("\(summary.formattedRemainingTokens) remaining")
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }
                }
                .padding(DS.Spacing.md)
            }
        }
    }

    private func usageByFeatureSection(_ summary: UsageSummary) -> some View {
        VStack(alignment: .leading, spacing: DS.Spacing.md) {
            Text("Usage by Feature")
                .font(.headline)

            DSCard {
                VStack(spacing: 0) {
                    ForEach(Array(summary.byIntent.sorted(by: { $0.value.tokens > $1.value.tokens })), id: \.key) { intent, usage in
                        HStack {
                            Image(systemName: iconForIntent(intent))
                                .foregroundColor(colorForIntent(intent))
                                .frame(width: 30)

                            Text(UsageSummary.intentDisplayName(intent))
                                .font(.subheadline)

                            Spacer()

                            VStack(alignment: .trailing, spacing: 2) {
                                Text("\(usage.formattedTokens) tokens")
                                    .font(.caption)
                                Text("\(usage.requests) requests")
                                    .font(.caption2)
                                    .foregroundColor(.secondary)
                            }
                        }
                        .padding(.vertical, DS.Spacing.sm)

                        if intent != summary.byIntent.sorted(by: { $0.value.tokens > $1.value.tokens }).last?.key {
                            Divider()
                        }
                    }
                }
                .padding(DS.Spacing.md)
            }
        }
    }

    private func trendsChartSection(_ trends: UsageTrends) -> some View {
        VStack(alignment: .leading, spacing: DS.Spacing.md) {
            Text("Usage Trends")
                .font(.headline)

            DSCard {
                Chart(trends.trends, id: \.date) { dataPoint in
                    if let date = dataPoint.dateValue {
                        BarMark(
                            x: .value("Date", date),
                            y: .value("Requests", dataPoint.requests)
                        )
                        .foregroundStyle(Color.blue.gradient)
                    }
                }
                .frame(height: 200)
                .padding(DS.Spacing.md)
            }
        }
    }

    // MARK: - Weekly Quota Section (M-PAY.5)

    private var weeklyQuotaSection: some View {
        let preflight = SubscriptionService.shared.preflightCache

        return VStack(alignment: .leading, spacing: DS.Spacing.md) {
            Text("Weekly Quota")
                .font(.headline)

            DSCard {
                VStack(spacing: DS.Spacing.md) {
                    if let quotas = preflight?.quotas {
                        ForEach(Array(quotas.sorted(by: { $0.key < $1.key })), id: \.key) { key, quota in
                            VStack(alignment: .leading, spacing: DS.Spacing.xs) {
                                HStack {
                                    Text(quotaDisplayName(key))
                                        .font(.subheadline)
                                    Spacer()
                                    Text("\(quota.used)/\(quota.limit)")
                                        .font(.caption)
                                        .foregroundColor(.secondary)
                                }
                                let percent = quota.limit > 0 ? Double(quota.used) / Double(quota.limit) * 100 : 0
                                ProgressView(value: min(percent, 100), total: 100)
                                    .tint(progressColor(for: percent))
                                Text("\(quota.remaining) remaining")
                                    .font(.caption)
                                    .foregroundColor(.secondary)
                            }
                        }
                    } else {
                        Text("Quota data loading...")
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }

                    if let resetsAt = preflight?.resetsAt {
                        HStack {
                            Image(systemName: "clock")
                                .font(.caption)
                                .foregroundColor(.secondary)
                            Text("Resets \(resetsAt, style: .relative)")
                                .font(.caption)
                                .foregroundColor(.secondary)
                        }
                    }
                }
                .padding(DS.Spacing.md)
            }
        }
    }

    private func quotaDisplayName(_ key: String) -> String {
        switch key {
        case "ai_plans": return "AI Plans"
        case "chat_messages": return "Chat Messages"
        case "saved_artifacts": return "Saved Items"
        default: return key.replacingOccurrences(of: "_", with: " ").capitalized
        }
    }

    private func tierSection(_ summary: UsageSummary) -> some View {
        VStack(alignment: .leading, spacing: DS.Spacing.md) {
            HStack {
                Text("Current Plan")
                    .font(.headline)
                Spacer()
                Button("View All Plans") {
                    showingTierDetails = true
                }
                .font(.caption)
            }

            DSCard {
                VStack(alignment: .leading, spacing: DS.Spacing.md) {
                    HStack {
                        VStack(alignment: .leading, spacing: DS.Spacing.xs) {
                            Label(summary.tierInfo.displayName, systemImage: summary.tierInfo.tierIcon)
                                .font(.subheadline)
                                .fontWeight(.medium)
                            Text(summary.tierInfo.description)
                                .font(.caption)
                                .foregroundColor(.secondary)
                                .fixedSize(horizontal: false, vertical: true)
                        }

                        Spacer()

                        Image(systemName: "chevron.right")
                            .foregroundColor(.secondary)
                            .font(.caption)
                    }

                    // Upgrade button for free/plus users (M-PAY.5)
                    if SubscriptionService.shared.tier < .pro {
                        Divider()
                        Button {
                            showPaywall = true
                        } label: {
                            HStack {
                                Image(systemName: "arrow.up.circle.fill")
                                Text("Upgrade Plan")
                                    .fontWeight(.medium)
                            }
                            .font(.subheadline)
                            .foregroundColor(.white)
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, DS.Spacing.sm)
                            .background(DS.Colors.primary)
                            .cornerRadius(DS.Radius.md)
                        }
                    }
                }
                .padding(DS.Spacing.md)
            }
            .onTapGesture {
                showingTierDetails = true
            }
        }
    }

    private func errorView(_ message: String) -> some View {
        VStack(spacing: DS.Spacing.md) {
            Image(systemName: "exclamationmark.triangle")
                .font(.largeTitle)
                .foregroundColor(.secondary)
            Text("Unable to load usage data")
                .font(.headline)
            Text(message)
                .font(.caption)
                .foregroundColor(.secondary)
                .multilineTextAlignment(.center)
            Button("Retry") {
                Task {
                    await loadUsageData()
                }
            }
            .buttonStyle(.borderedProminent)
        }
        .padding()
    }

    // MARK: - Helper Methods

    private func loadUsageData() async {
        isLoading = true
        errorMessage = nil

        do {
            // Load all data in parallel
            async let summaryTask = usageClient.getUsageSummary(periodDays: selectedPeriod)
            async let trendsTask = usageClient.getUsageTrends(periodDays: selectedPeriod, bucketSizeDays: selectedPeriod <= 7 ? 1 : 7)
            async let tierTask = usageClient.getTierInfo()

            let (summary, trends, tier) = try await (summaryTask, trendsTask, tierTask)

            await MainActor.run {
                self.usageSummary = summary
                self.usageTrends = trends
                self.tierInfo = tier
                self.isLoading = false
            }
        } catch {
            await MainActor.run {
                self.errorMessage = error.localizedDescription
                self.isLoading = false
            }
        }
    }

    private func progressColor(for percentage: Double) -> Color {
        if percentage >= 90 {
            return .red
        } else if percentage >= 75 {
            return .orange
        } else {
            return .blue
        }
    }

    private func iconForIntent(_ intent: String) -> String {
        switch intent.lowercased() {
        case "meals": return "fork.knife"
        case "routines": return "moon.stars"
        case "chores": return "checklist"
        case "generic": return "bubble.left.and.bubble.right"
        default: return "questionmark.circle"
        }
    }

    private func colorForIntent(_ intent: String) -> Color {
        switch intent.lowercased() {
        case "meals": return .orange
        case "routines": return .purple
        case "chores": return .green
        case "generic": return .blue
        default: return .gray
        }
    }
}

// MARK: - Tier Details Sheet

struct TierDetailsView: View {
    let tierInfo: TierResponse
    @Environment(\.dismiss) var dismiss

    var body: some View {
        NavigationView {
            ScrollView {
                VStack(spacing: DS.Spacing.lg) {
                    // Current Tier
                    currentTierCard

                    // Available Tiers
                    Text("Available Plans")
                        .font(.headline)
                        .frame(maxWidth: .infinity, alignment: .leading)

                    ForEach(Array(tierInfo.availableTiers.sorted(by: { tierSortOrder($0.key) < tierSortOrder($1.key) })), id: \.key) { tierName, tier in
                        tierCard(tier, isCurrent: tierName == tierInfo.currentTier)
                    }

                    // Note (only shown if not empty)
                    if !tierInfo.note.isEmpty {
                        Text(tierInfo.note)
                            .font(.caption)
                            .foregroundColor(.secondary)
                            .padding()
                            .background(Color.gray.opacity(0.1))
                            .cornerRadius(DS.Radius.md)
                    }
                }
                .padding()
            }
            .navigationTitle("Plans & Pricing")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button("Done") {
                        dismiss()
                    }
                }
            }
        }
    }

    private var currentTierCard: some View {
        DSCard {
            VStack(alignment: .leading, spacing: DS.Spacing.md) {
                HStack {
                    Label("Current Plan", systemImage: "checkmark.seal.fill")
                        .font(.caption)
                        .foregroundColor(.green)
                    Spacer()
                }

                HStack {
                    Image(systemName: tierInfo.currentTierInfo.tierIcon)
                        .font(.title)
                        .foregroundColor(Color(hex: tierInfo.currentTierInfo.tierColor))
                    VStack(alignment: .leading) {
                        Text(tierInfo.currentTierInfo.displayName)
                            .font(.title2)
                            .fontWeight(.bold)
                        Text(tierInfo.currentTierInfo.description)
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }
                    Spacer()
                }
            }
            .padding(DS.Spacing.md)
        }
    }

    private func tierCard(_ tier: TierInfo, isCurrent: Bool) -> some View {
        DSCard {
            VStack(alignment: .leading, spacing: DS.Spacing.md) {
                HStack {
                    Image(systemName: tier.tierIcon)
                        .font(.title2)
                        .foregroundColor(Color(hex: tier.tierColor))

                    VStack(alignment: .leading, spacing: 2) {
                        Text(tier.displayName)
                            .font(.headline)
                        if tier.name == "founder" {
                            Text("Early Supporter")
                                .font(.caption)
                                .padding(.horizontal, 6)
                                .padding(.vertical, 2)
                                .background(Color.yellow.opacity(0.2))
                                .cornerRadius(4)
                        }
                    }

                    Spacer()

                    if isCurrent {
                        Text("CURRENT")
                            .font(.caption)
                            .fontWeight(.bold)
                            .foregroundColor(.green)
                    }
                }

                Text(tier.description)
                    .font(.subheadline)
                    .foregroundColor(.secondary)

                Divider()

                HStack(spacing: DS.Spacing.xl) {
                    VStack(alignment: .leading) {
                        Text(tier.formattedMaxTokens)
                            .font(.title3)
                            .fontWeight(.semibold)
                        Text("tokens/mo")
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }

                    VStack(alignment: .leading) {
                        Text("\(tier.maxRequests)")
                            .font(.title3)
                            .fontWeight(.semibold)
                        Text("requests/mo")
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }

                    Spacer()
                }
            }
            .padding(DS.Spacing.md)
        }
    }

    private func tierSortOrder(_ tierName: String) -> Int {
        switch tierName {
        case "free": return 0
        case "plus": return 1
        case "pro", "premium": return 2
        case "founder": return 3
        default: return 99
        }
    }
}

// MARK: - Preview

struct UsageView_Previews: PreviewProvider {
    static var previews: some View {
        NavigationView {
            UsageView()
        }
    }
}