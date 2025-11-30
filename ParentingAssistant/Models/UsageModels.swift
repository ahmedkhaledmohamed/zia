//
//  UsageModels.swift
//  ParentingAssistant
//
//  Created for Step 39: Usage Tracking & Pricing Model
//

import Foundation

// MARK: - Usage Summary

struct UsageSummary: Codable {
    let userId: Int
    let periodDays: Int
    let periodStart: String
    let periodEnd: String
    let totalRequests: Int
    let totalTokens: Int
    let totalCostCents: Int
    let byIntent: [String: IntentUsage]
    let tier: String
    let tierInfo: TierInfo
    let remainingRequests: Int
    let remainingCostCents: Int
    let requestUsagePercent: Double
    let costUsagePercent: Double
    let firstSeen: String?
    let lastSeen: String?

    enum CodingKeys: String, CodingKey {
        case userId = "user_id"
        case periodDays = "period_days"
        case periodStart = "period_start"
        case periodEnd = "period_end"
        case totalRequests = "total_requests"
        case totalTokens = "total_tokens"
        case totalCostCents = "total_cost_cents"
        case byIntent = "by_intent"
        case tier
        case tierInfo = "tier_info"
        case remainingRequests = "remaining_requests"
        case remainingCostCents = "remaining_cost_cents"
        case requestUsagePercent = "request_usage_percent"
        case costUsagePercent = "cost_usage_percent"
        case firstSeen = "first_seen"
        case lastSeen = "last_seen"
    }

    var totalCostDollars: Double {
        Double(totalCostCents) / 100.0
    }

    var remainingCostDollars: Double {
        Double(remainingCostCents) / 100.0
    }

    var firstSeenDate: Date? {
        guard let firstSeen = firstSeen else { return nil }
        return ISO8601DateFormatter().date(from: firstSeen)
    }

    var lastSeenDate: Date? {
        guard let lastSeen = lastSeen else { return nil }
        return ISO8601DateFormatter().date(from: lastSeen)
    }
}

struct IntentUsage: Codable {
    let requests: Int
    let tokens: Int
    let costCents: Int

    enum CodingKeys: String, CodingKey {
        case requests
        case tokens
        case costCents = "cost_cents"
    }

    var costDollars: Double {
        Double(costCents) / 100.0
    }
}

// MARK: - Tier Information

struct TierInfo: Codable {
    let name: String
    let displayName: String
    let maxRequests: Int
    let maxCostCents: Int
    let description: String

    enum CodingKeys: String, CodingKey {
        case name
        case displayName = "display_name"
        case maxRequests = "max_requests"
        case maxCostCents = "max_cost_cents"
        case description
    }

    var maxCostDollars: Double {
        Double(maxCostCents) / 100.0
    }
}

struct TierResponse: Codable {
    let currentTier: String
    let currentTierInfo: TierInfo
    let availableTiers: [String: TierInfo]
    let note: String

    enum CodingKeys: String, CodingKey {
        case currentTier = "current_tier"
        case currentTierInfo = "current_tier_info"
        case availableTiers = "available_tiers"
        case note
    }
}

// MARK: - Usage Trends

struct UsageTrends: Codable {
    let userId: Int
    let periodDays: Int
    let bucketSizeDays: Int
    let trends: [TrendDataPoint]

    enum CodingKeys: String, CodingKey {
        case userId = "user_id"
        case periodDays = "period_days"
        case bucketSizeDays = "bucket_size_days"
        case trends
    }
}

struct TrendDataPoint: Codable {
    let date: String
    let requests: Int
    let tokens: Int
    let costCents: Int

    enum CodingKeys: String, CodingKey {
        case date
        case requests
        case tokens
        case costCents = "cost_cents"
    }

    var costDollars: Double {
        Double(costCents) / 100.0
    }

    var dateValue: Date? {
        let formatter = ISO8601DateFormatter()
        formatter.formatOptions = [.withFullDate]
        return formatter.date(from: date)
    }
}

// MARK: - Helper Extensions

extension UsageSummary {
    /// Format the usage summary for display
    var formattedSummary: String {
        """
        Total Requests: \(totalRequests)
        Total Cost: $\(String(format: "%.2f", totalCostDollars))
        Tier: \(tierInfo.displayName)
        Usage: \(Int(requestUsagePercent))% of requests, \(Int(costUsagePercent))% of budget
        """
    }

    /// Get a user-friendly intent name
    static func intentDisplayName(_ intent: String) -> String {
        switch intent.lowercased() {
        case "meals": return "Meal Planning"
        case "routines": return "Routines"
        case "chores": return "Chores"
        case "generic": return "General Chat"
        default: return intent.capitalized
        }
    }

    /// Check if approaching limits
    var isApproachingLimits: Bool {
        requestUsagePercent >= 80 || costUsagePercent >= 80
    }

    var hasReachedLimits: Bool {
        requestUsagePercent >= 100 || costUsagePercent >= 100
    }
}

extension TierInfo {
    /// Get tier color for UI
    var tierColor: String {
        switch name {
        case "founder": return "#FFD700" // Gold
        case "premium": return "#9B59B6" // Purple
        case "free": return "#3498DB" // Blue
        default: return "#95A5A6" // Gray
        }
    }

    /// Get tier icon
    var tierIcon: String {
        switch name {
        case "founder": return "star.fill"
        case "premium": return "crown.fill"
        case "free": return "person.fill"
        default: return "questionmark.circle"
        }
    }
}