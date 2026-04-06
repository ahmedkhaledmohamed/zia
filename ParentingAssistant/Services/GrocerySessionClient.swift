import Foundation

/// Client for managing grocery shopping sessions (Step 43).
/// Uses cache-first pattern for active session loading.
/// Tracks item checking and syncs to pantry on completion.
@MainActor
final class GrocerySessionClient: ObservableObject {
    @Published var activeSession: GrocerySession?
    @Published var isLoading = false
    @Published var stats: ShoppingStats?

    private var jwt: String? { AppSession.shared.jwt }

    // MARK: - Cache-First Loading

    /// Load active session from cache first, then refresh from network.
    func loadActiveSessionCached() async {
        // Step 1: Show cached session immediately
        if activeSession == nil {
            activeSession = CacheManager.shared.cachedGrocerySession()
        }

        // Step 2: Refresh from network
        do {
            try await fetchActiveSession()
            if let session = activeSession {
                CacheManager.shared.updateGrocerySession(session)
            }
        } catch {
            // Network failed — cached session remains
        }
    }

    // MARK: - Start Session

    /// Start a new grocery shopping session
    func startSession(
        items: [GrocerySessionItem],
        artifactId: Int? = nil,
        autoAddToPantry: Bool = true,
        storeName: String? = nil
    ) async throws -> GrocerySession {
        guard let jwt = jwt else {
            throw NSError(domain: "GrocerySessionClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        isLoading = true
        defer { isLoading = false }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/grocery-sessions/start")
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")

        // Build request body
        var body: [String: Any] = [
            "items": items.map { [
                "name": $0.name,
                "aisle": $0.aisle,
                "quantity": $0.quantity,
                "unit": $0.unit
            ]},
            "auto_add_to_pantry": autoAddToPantry
        ]
        if let artifactId = artifactId {
            body["artifact_id"] = artifactId
        }
        if let storeName = storeName {
            body["store_name"] = storeName
        }
        request.httpBody = try JSONSerialization.data(withJSONObject: body)

        #if DEBUG
        // Debug: Print request body
        print("[GrocerySessionClient] Sending \(items.count) items to backend")
        if let bodyString = String(data: request.httpBody!, encoding: .utf8) {
            print("[GrocerySessionClient] Request body: \(bodyString.prefix(800))")
        }
        #endif

        let (data, response) = try await URLSession.shared.data(for: request)

        #if DEBUG
        // Debug: Print raw response
        if let jsonString = String(data: data, encoding: .utf8) {
            print("[GrocerySessionClient] Raw response: \(jsonString.prefix(500))")
        }
        #endif

        // Check for "active session exists" error FIRST (backend returns 200 for this)
        if let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
           let error = json["error"] as? String,
           error == "active_session_exists",
           let activeSessionData = json["active_session"] as? [String: Any],
           let sessionId = activeSessionData["id"] as? Int {
            // Abandon the old session
            #if DEBUG
            print("[GrocerySessionClient] >>> Found existing session \(sessionId), abandoning it...")
            #endif
            do {
                try await abandonSession(sessionId: sessionId)
                #if DEBUG
                print("[GrocerySessionClient] >>> Abandon succeeded, retrying...")
                #endif
            } catch {
                #if DEBUG
                print("[GrocerySessionClient] >>> Abandon failed: \(error)")
                #endif
                throw error
            }
            // Retry starting a new session
            #if DEBUG
            print("[GrocerySessionClient] >>> Creating new session with \(items.count) items...")
            #endif
            return try await startSession(items: items, artifactId: artifactId, autoAddToPantry: autoAddToPantry, storeName: storeName)
        }

        guard let httpResponse = response as? HTTPURLResponse,
              httpResponse.statusCode == 200 else {
            let statusCode = (response as? HTTPURLResponse)?.statusCode ?? 0
            throw NSError(domain: "GrocerySessionClient", code: statusCode,
                         userInfo: [NSLocalizedDescriptionKey: "Failed to start session (HTTP \(statusCode))"])
        }

        do {
            let session = try JSONDecoder().decode(GrocerySession.self, from: data)
            #if DEBUG
            print("[GrocerySessionClient] Decoded session with \(session.items.count) items")
            #endif
            activeSession = session
            return session
        } catch {
            #if DEBUG
            print("[GrocerySessionClient] Decode error: \(error)")
            #endif
            throw error
        }
    }

    // MARK: - Get Active Session

    /// Fetch the user's currently active grocery session
    func fetchActiveSession() async throws {
        guard let jwt = jwt else {
            activeSession = nil
            return
        }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/grocery-sessions/active")
        var request = URLRequest(url: url)
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")

        let (data, _) = try await URLSession.shared.data(for: request)

        struct ActiveResponse: Codable {
            let hasActiveSession: Bool
            let session: GrocerySession?

            enum CodingKeys: String, CodingKey {
                case hasActiveSession = "has_active_session"
                case session
            }
        }

        let response = try JSONDecoder().decode(ActiveResponse.self, from: data)
        activeSession = response.session
    }

    // MARK: - Check Item

    /// Check or uncheck a grocery item
    func checkItem(sessionId: Int, itemName: String, checked: Bool = true) async throws {
        guard let jwt = jwt else { return }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/grocery-sessions/\(sessionId)/check")
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")

        let body: [String: Any] = ["item_name": itemName, "checked": checked]
        request.httpBody = try JSONSerialization.data(withJSONObject: body)

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse,
              httpResponse.statusCode == 200 else {
            throw NSError(domain: "GrocerySessionClient", code: 0,
                         userInfo: [NSLocalizedDescriptionKey: "Failed to check item"])
        }

        // Update local state from response
        if let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
           let itemsChecked = json["items_checked"] as? Int {
            activeSession?.itemsChecked = itemsChecked
        }

        // Update item in local list
        if let index = activeSession?.items.firstIndex(where: { $0.name.lowercased() == itemName.lowercased() }) {
            activeSession?.items[index].checked = checked
            activeSession?.items[index].skipped = false
        }
    }

    // MARK: - Skip Item

    /// Mark an item as skipped (not available / decided not to buy)
    func skipItem(sessionId: Int, itemName: String) async throws {
        guard let jwt = jwt else { return }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/grocery-sessions/\(sessionId)/skip")
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")

        let body: [String: Any] = ["item_name": itemName]
        request.httpBody = try JSONSerialization.data(withJSONObject: body)

        let (_, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse,
              httpResponse.statusCode == 200 else {
            throw NSError(domain: "GrocerySessionClient", code: 0,
                         userInfo: [NSLocalizedDescriptionKey: "Failed to skip item"])
        }

        // Update local state
        if let index = activeSession?.items.firstIndex(where: { $0.name.lowercased() == itemName.lowercased() }) {
            activeSession?.items[index].skipped = true
            activeSession?.items[index].checked = false
        }
    }

    // MARK: - Complete Session

    /// Complete a grocery session and sync checked items to pantry
    /// Returns list of items added to pantry
    func completeSession(sessionId: Int, notes: String? = nil) async throws -> [String] {
        guard let jwt = jwt else { return [] }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/grocery-sessions/\(sessionId)/complete")
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")

        var body: [String: Any] = [:]
        if let notes = notes { body["notes"] = notes }
        request.httpBody = try JSONSerialization.data(withJSONObject: body)

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse,
              httpResponse.statusCode == 200 else {
            throw NSError(domain: "GrocerySessionClient", code: 0,
                         userInfo: [NSLocalizedDescriptionKey: "Failed to complete session"])
        }

        // Parse response for pantry items
        if let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
           let itemsAdded = json["items_added_to_pantry"] as? [String] {
            activeSession = nil
            return itemsAdded
        }

        activeSession = nil
        return []
    }

    // MARK: - Abandon Session

    /// Abandon a grocery session without completing
    func abandonSession(sessionId: Int) async throws {
        guard let jwt = jwt else { return }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/grocery-sessions/\(sessionId)/abandon")
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")

        let (_, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse,
              httpResponse.statusCode == 200 else {
            throw NSError(domain: "GrocerySessionClient", code: 0,
                         userInfo: [NSLocalizedDescriptionKey: "Failed to abandon session"])
        }

        activeSession = nil
    }

    // MARK: - Stats

    /// Fetch shopping statistics
    func fetchStats(days: Int = 30) async throws {
        guard let jwt = jwt else { return }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/grocery-sessions/stats/summary")
        var components = URLComponents(url: url, resolvingAgainstBaseURL: false)!
        components.queryItems = [URLQueryItem(name: "days", value: "\(days)")]

        var request = URLRequest(url: components.url!)
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")

        let (data, _) = try await URLSession.shared.data(for: request)
        stats = try JSONDecoder().decode(ShoppingStats.self, from: data)
    }
}
