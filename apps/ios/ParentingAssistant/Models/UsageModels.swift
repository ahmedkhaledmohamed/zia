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
    let byIntent: [String: IntentUsage]
    let tier: String
    let tierInfo: TierInfo
    let remainingRequests: Int
    let remainingTokens: Int
    let requestUsagePercent: Double
    let tokenUsagePercent: Double
    let firstSeen: String?
    let lastSeen: String?

    enum CodingKeys: String, CodingKey {
        case userId = "user_id"
        case periodDays = "period_days"
        case periodStart = "period_start"
        case periodEnd = "period_end"
        case totalRequests = "total_requests"
        case totalTokens = "total_tokens"
        case byIntent = "by_intent"
        case tier
        case tierInfo = "tier_info"
        case remainingRequests = "remaining_requests"
        case remainingTokens = "remaining_tokens"
        case requestUsagePercent = "request_usage_percent"
        case tokenUsagePercent = "token_usage_percent"
        case firstSeen = "first_seen"
        case lastSeen = "last_seen"
    }

    /// Format tokens for display (e.g., "150K" or "1.2M")
    var formattedTotalTokens: String {
        formatTokenCount(totalTokens)
    }

    var formattedRemainingTokens: String {
        formatTokenCount(remainingTokens)
    }

    private func formatTokenCount(_ count: Int) -> String {
        if count >= 1_000_000 {
            return String(format: "%.1fM", Double(count) / 1_000_000.0)
        } else if count >= 1000 {
            return String(format: "%.0fK", Double(count) / 1000.0)
        } else {
            return "\(count)"
        }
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

    enum CodingKeys: String, CodingKey {
        case requests
        case tokens
    }

    /// Format tokens for display
    var formattedTokens: String {
        if tokens >= 1000 {
            return String(format: "%.0fK", Double(tokens) / 1000.0)
        } else {
            return "\(tokens)"
        }
    }
}

// MARK: - Tier Information

struct TierInfo: Codable {
    let name: String
    let displayName: String
    let maxRequests: Int
    let maxTokens: Int
    let description: String

    enum CodingKeys: String, CodingKey {
        case name
        case displayName = "display_name"
        case maxRequests = "max_requests"
        case maxTokens = "max_tokens"
        case description
    }

    /// Format max tokens for display (e.g., "200K")
    var formattedMaxTokens: String {
        if maxTokens >= 1_000_000 {
            return String(format: "%.0fM", Double(maxTokens) / 1_000_000.0)
        } else if maxTokens >= 1000 {
            return String(format: "%.0fK", Double(maxTokens) / 1000.0)
        } else {
            return "\(maxTokens)"
        }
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

    enum CodingKeys: String, CodingKey {
        case date
        case requests
        case tokens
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
        Total Tokens: \(formattedTotalTokens)
        Tier: \(tierInfo.displayName)
        Usage: \(Int(tokenUsagePercent))% of tokens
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
        tokenUsagePercent >= 80
    }

    var hasReachedLimits: Bool {
        tokenUsagePercent >= 100
    }
}

extension TierInfo {
    /// Get tier color for UI
    var tierColor: String {
        switch name {
        case "founder": return "#FFD700" // Gold
        case "pro", "premium": return "#9B59B6" // Purple
        case "plus": return "#2563EB" // Blue
        case "free": return "#3498DB" // Light Blue
        default: return "#95A5A6" // Gray
        }
    }

    /// Get tier icon
    var tierIcon: String {
        switch name {
        case "founder": return "star.fill"
        case "pro", "premium": return "crown.fill"
        case "plus": return "plus.circle.fill"
        case "free": return "person.fill"
        default: return "questionmark.circle"
        }
    }
}