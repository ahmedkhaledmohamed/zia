//
//  UsageClient.swift
//  ParentingAssistant
//
//  Created for Step 39: Usage Tracking & Pricing Model
//

import Foundation

/// Client for fetching usage statistics and tier information
@MainActor
class UsageClient: ObservableObject {
    private let apiClient = APIClient()

    /// Get usage summary for the authenticated user
    func getUsageSummary(periodDays: Int = 30) async throws -> UsageSummary {
        let userId = AppSession.shared.userId
        let jwt = AppSession.shared.jwt

        guard let userId = userId else {
            throw NSError(domain: "UsageClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "User not authenticated"])
        }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/usage/summary")
        var components = URLComponents(url: url, resolvingAgainstBaseURL: false)
        components?.queryItems = [
            URLQueryItem(name: "period_days", value: String(periodDays))
        ]

        guard let finalURL = components?.url else {
            throw NSError(domain: "UsageClient", code: 400,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid URL"])
        }

        var request = URLRequest(url: finalURL)
        request.httpMethod = "GET"
        request.addValue("application/json", forHTTPHeaderField: "Accept")
        if let jwt = jwt {
            request.addValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")
        }

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "UsageClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        if httpResponse.statusCode == 401 {
            throw NSError(domain: "UsageClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Authentication required"])
        }

        if httpResponse.statusCode >= 400 {
            if let errorData = try? JSONDecoder().decode(ErrorResponse.self, from: data) {
                throw NSError(domain: "UsageClient", code: httpResponse.statusCode,
                             userInfo: [NSLocalizedDescriptionKey: errorData.detail])
            }
            throw NSError(domain: "UsageClient", code: httpResponse.statusCode,
                         userInfo: [NSLocalizedDescriptionKey: "HTTP \(httpResponse.statusCode)"])
        }

        do {
            let summary = try JSONDecoder().decode(UsageSummary.self, from: data)
            return summary
        } catch {
            print("Failed to decode usage summary: \(error)")
            throw NSError(domain: "UsageClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Failed to decode response"])
        }
    }

    /// Get usage trends over time
    func getUsageTrends(periodDays: Int = 30, bucketSizeDays: Int = 1) async throws -> UsageTrends {
        let userId = AppSession.shared.userId
        let jwt = AppSession.shared.jwt

        guard let userId = userId else {
            throw NSError(domain: "UsageClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "User not authenticated"])
        }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/usage/trends")
        var components = URLComponents(url: url, resolvingAgainstBaseURL: false)
        components?.queryItems = [
            URLQueryItem(name: "period_days", value: String(periodDays)),
            URLQueryItem(name: "bucket_size_days", value: String(bucketSizeDays))
        ]

        guard let finalURL = components?.url else {
            throw NSError(domain: "UsageClient", code: 400,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid URL"])
        }

        var request = URLRequest(url: finalURL)
        request.httpMethod = "GET"
        request.addValue("application/json", forHTTPHeaderField: "Accept")
        if let jwt = jwt {
            request.addValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")
        }

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "UsageClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        if httpResponse.statusCode == 401 {
            throw NSError(domain: "UsageClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Authentication required"])
        }

        if httpResponse.statusCode >= 400 {
            if let errorData = try? JSONDecoder().decode(ErrorResponse.self, from: data) {
                throw NSError(domain: "UsageClient", code: httpResponse.statusCode,
                             userInfo: [NSLocalizedDescriptionKey: errorData.detail])
            }
            throw NSError(domain: "UsageClient", code: httpResponse.statusCode,
                         userInfo: [NSLocalizedDescriptionKey: "HTTP \(httpResponse.statusCode)"])
        }

        do {
            let trends = try JSONDecoder().decode(UsageTrends.self, from: data)
            return trends
        } catch {
            print("Failed to decode usage trends: \(error)")
            throw NSError(domain: "UsageClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Failed to decode response"])
        }
    }

    /// Get tier information
    func getTierInfo() async throws -> TierResponse {
        let userId = AppSession.shared.userId
        let jwt = AppSession.shared.jwt

        guard let userId = userId else {
            throw NSError(domain: "UsageClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "User not authenticated"])
        }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/usage/tier")

        var request = URLRequest(url: url)
        request.httpMethod = "GET"
        request.addValue("application/json", forHTTPHeaderField: "Accept")
        if let jwt = jwt {
            request.addValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")
        }

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "UsageClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        if httpResponse.statusCode == 401 {
            throw NSError(domain: "UsageClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Authentication required"])
        }

        if httpResponse.statusCode >= 400 {
            if let errorData = try? JSONDecoder().decode(ErrorResponse.self, from: data) {
                throw NSError(domain: "UsageClient", code: httpResponse.statusCode,
                             userInfo: [NSLocalizedDescriptionKey: errorData.detail])
            }
            throw NSError(domain: "UsageClient", code: httpResponse.statusCode,
                         userInfo: [NSLocalizedDescriptionKey: "HTTP \(httpResponse.statusCode)"])
        }

        do {
            let tierResponse = try JSONDecoder().decode(TierResponse.self, from: data)
            return tierResponse
        } catch {
            print("Failed to decode tier response: \(error)")
            throw NSError(domain: "UsageClient", code: 500,
                         userInfo: [NSLocalizedDescriptionKey: "Failed to decode response"])
        }
    }
}

// MARK: - Error Response

private struct ErrorResponse: Codable {
    let detail: String
}

// MARK: - Convenience Methods

extension UsageClient {
    /// Check if user has reached their usage limits
    func checkUsageLimits() async -> (hasReachedLimits: Bool, message: String?) {
        do {
            let summary = try await getUsageSummary(periodDays: 30)

            if summary.hasReachedLimits {
                return (true, "You've reached your monthly usage limit. Please wait until next month or consider upgrading.")
            }

            if summary.isApproachingLimits {
                let percentUsed = max(summary.requestUsagePercent, summary.costUsagePercent)
                return (false, "You've used \(Int(percentUsed))% of your monthly allowance.")
            }

            return (false, nil)
        } catch {
            // If we can't check limits, assume they haven't been reached
            print("Failed to check usage limits: \(error)")
            return (false, nil)
        }
    }

    /// Get a simple usage message for display
    func getUsageMessage() async -> String {
        do {
            let summary = try await getUsageSummary(periodDays: 30)
            let requestsUsed = summary.totalRequests
            let requestsLimit = summary.tierInfo.maxRequests
            let costUsed = summary.totalCostDollars
            let costLimit = summary.tierInfo.maxCostDollars

            return """
            \(requestsUsed)/\(requestsLimit) requests • $\(String(format: "%.2f", costUsed))/$\(String(format: "%.2f", costLimit)) used
            """
        } catch {
            return "Unable to load usage data"
        }
    }
}