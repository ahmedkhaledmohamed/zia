import Foundation
import SwiftUI

// MARK: - Deep Link Destination

/// Represents navigation destinations from Siri or URL deep links
enum DeepLinkDestination: Equatable {
    case home
    case chat(question: String?)
    case mealPlanner
    case bedtimeRoutine
    case chores
    case groceryList
    case profile
    case briefing  // Morning/evening briefing
    case weeklyReview  // Weekly family review
    case savedArtifacts(filter: ArtifactType?)  // View saved content with optional filter

    static func == (lhs: DeepLinkDestination, rhs: DeepLinkDestination) -> Bool {
        switch (lhs, rhs) {
        case (.home, .home): return true
        case (.chat(let q1), .chat(let q2)): return q1 == q2
        case (.mealPlanner, .mealPlanner): return true
        case (.bedtimeRoutine, .bedtimeRoutine): return true
        case (.chores, .chores): return true
        case (.groceryList, .groceryList): return true
        case (.profile, .profile): return true
        case (.briefing, .briefing): return true
        case (.weeklyReview, .weeklyReview): return true
        case (.savedArtifacts(let f1), .savedArtifacts(let f2)): return f1 == f2
        default: return false
        }
    }
}

// MARK: - Deep Link Manager

/// Manages deep link navigation from Siri intents and URL schemes
@MainActor
final class DeepLinkManager: ObservableObject {
    static let shared = DeepLinkManager()

    /// Pending destination to navigate to when app is ready
    @Published var pendingDestination: DeepLinkDestination?

    /// Current active destination (observed by views for navigation)
    @Published var currentDestination: DeepLinkDestination?

    private init() {}

    // MARK: - URL Scheme Handling

    /// Handle incoming URL (zia://path)
    /// - Parameter url: The incoming URL
    /// - Returns: Whether the URL was handled
    func handleURL(_ url: URL) -> Bool {
        guard url.scheme == "zia" else { return false }

        let path = url.host ?? url.path
        let queryItems = URLComponents(url: url, resolvingAgainstBaseURL: false)?.queryItems

        switch path {
        case "home":
            pendingDestination = .home

        case "chat":
            let question = queryItems?.first(where: { $0.name == "question" })?.value
            pendingDestination = .chat(question: question)

        case "meals", "meal-planner":
            pendingDestination = .mealPlanner

        case "bedtime", "routine", "bedtime-routine":
            pendingDestination = .bedtimeRoutine

        case "chores":
            pendingDestination = .chores

        case "grocery", "grocery-list":
            pendingDestination = .groceryList

        case "profile":
            pendingDestination = .profile

        case "briefing", "morning-briefing":
            pendingDestination = .briefing

        case "review", "weekly-review":
            pendingDestination = .weeklyReview

        default:
            return false
        }

        return true
    }

    // MARK: - Navigation Processing

    /// Process pending destination and trigger navigation
    /// Call this from the root view when ready to navigate
    func processPendingDestination() {
        guard let destination = pendingDestination else { return }
        currentDestination = destination
        pendingDestination = nil
    }

    /// Clear the current destination after navigation is complete
    func clearCurrentDestination() {
        currentDestination = nil
    }

    /// Reset all navigation state
    func reset() {
        pendingDestination = nil
        currentDestination = nil
    }
}

// MARK: - URL Scheme Constants

extension DeepLinkManager {
    /// URL scheme for the app
    static let urlScheme = "zia"

    /// Generate a URL for a specific destination
    static func url(for destination: DeepLinkDestination) -> URL? {
        var components = URLComponents()
        components.scheme = urlScheme

        switch destination {
        case .home:
            components.host = "home"

        case .chat(let question):
            components.host = "chat"
            if let question = question {
                components.queryItems = [URLQueryItem(name: "question", value: question)]
            }

        case .mealPlanner:
            components.host = "meals"

        case .bedtimeRoutine:
            components.host = "bedtime"

        case .chores:
            components.host = "chores"

        case .groceryList:
            components.host = "grocery"

        case .profile:
            components.host = "profile"

        case .briefing:
            components.host = "briefing"

        case .weeklyReview:
            components.host = "review"

        case .savedArtifacts(let filter):
            components.host = "saved"
            if let filter = filter {
                components.queryItems = [URLQueryItem(name: "filter", value: filter.rawValue)]
            }
        }

        return components.url
    }
}
