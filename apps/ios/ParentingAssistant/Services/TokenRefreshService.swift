import Foundation
import Combine
import UIKit

/// Service to handle automatic JWT token refresh
@MainActor
final class TokenRefreshService: ObservableObject {
    static let shared = TokenRefreshService()

    private var refreshTimer: Timer?
    private var cancellables = Set<AnyCancellable>()

    // Refresh token when it has less than this many minutes remaining
    private let refreshThresholdMinutes = 60 // 1 hour before expiry

    private init() {
        // Start monitoring when app becomes active
        NotificationCenter.default.publisher(for: UIApplication.didBecomeActiveNotification)
            .sink { [weak self] _ in
                self?.checkAndRefreshIfNeeded()
            }
            .store(in: &cancellables)

        // Check every 15 minutes
        startPeriodicCheck()
    }

    private func startPeriodicCheck() {
        refreshTimer?.invalidate()
        refreshTimer = Timer.scheduledTimer(withTimeInterval: 15 * 60, repeats: true) { [weak self] _ in
            guard let self = self else { return }
            Task { @MainActor [weak self] in
                self?.checkAndRefreshIfNeeded()
            }
        }
    }

    func checkAndRefreshIfNeeded() {
        guard let token = AppSession.shared.jwt else { return }

        if shouldRefreshToken(token) {
            #if DEBUG
            print("🔄 Token expiring soon, refreshing...")
            #endif
            Task {
                await refreshToken()
            }
        }
    }

    private func shouldRefreshToken(_ token: String) -> Bool {
        guard let expiryDate = getTokenExpiry(token) else {
            #if DEBUG
            print("⚠️ Could not decode token expiry")
            #endif
            return true // If we can't decode, try to refresh
        }

        let now = Date()
        let timeUntilExpiry = expiryDate.timeIntervalSince(now)
        let thresholdSeconds = TimeInterval(refreshThresholdMinutes * 60)

        let shouldRefresh = timeUntilExpiry < thresholdSeconds

        #if DEBUG
        if shouldRefresh {
            let minutesLeft = Int(timeUntilExpiry / 60)
            print("⏰ Token expires in \(minutesLeft) minutes, refreshing...")
        }
        #endif

        return shouldRefresh
    }

    private func getTokenExpiry(_ token: String) -> Date? {
        // Decode JWT to get expiry (without verification)
        let parts = token.split(separator: ".")
        guard parts.count == 3 else { return nil }

        // Decode the payload (middle part)
        var base64 = String(parts[1])
        // Add padding if needed
        let remainder = base64.count % 4
        if remainder > 0 {
            base64 += String(repeating: "=", count: 4 - remainder)
        }

        guard let data = Data(base64Encoded: base64),
              let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let exp = json["exp"] as? TimeInterval else {
            return nil
        }

        return Date(timeIntervalSince1970: exp)
    }

    func refreshToken() async {
        guard let currentToken = AppSession.shared.jwt,
              AppSession.shared.userId != nil else {
            #if DEBUG
            print("❌ No current token to refresh")
            #endif
            return
        }

        do {
            let url = AppConfig.baseURL.appendingPathComponent("/v1/auth/refresh-v2")
            var request = URLRequest(url: url)
            request.httpMethod = "POST"
            request.addValue("application/json", forHTTPHeaderField: "Content-Type")

            let body = ["current_token": currentToken]
            request.httpBody = try JSONEncoder().encode(body)

            let (data, response) = try await URLSession.shared.data(for: request)

            guard let httpResponse = response as? HTTPURLResponse else {
                throw NSError(domain: "refresh", code: 0, userInfo: [NSLocalizedDescriptionKey: "No HTTP response"])
            }

            guard (200..<300).contains(httpResponse.statusCode) else {
                #if DEBUG
                let errorMsg = String(data: data, encoding: .utf8) ?? "Refresh failed"
                print("❌ Token refresh failed: \(errorMsg)")
                #endif

                // If refresh fails with 401, token is likely invalid - sign out
                if httpResponse.statusCode == 401 {
                    #if DEBUG
                    print("⚠️ Token refresh failed with 401, signing out...")
                    #endif
                    AppSession.shared.signOut()
                }
                return
            }

            struct RefreshResponse: Codable {
                let user_id: Int
                let jwt: String
            }

            let refreshResponse = try JSONDecoder().decode(RefreshResponse.self, from: data)

            // Update session with new token
            AppSession.shared.signIn(userId: refreshResponse.user_id, jwt: refreshResponse.jwt)

            #if DEBUG
            print("✅ Token refreshed successfully")
            if let newExpiry = getTokenExpiry(refreshResponse.jwt) {
                let hoursUntilExpiry = Int(newExpiry.timeIntervalSinceNow / 3600)
                print("🔐 New token expires in \(hoursUntilExpiry) hours")
            }
            #endif

        } catch {
            #if DEBUG
            print("❌ Token refresh error: \(error.localizedDescription)")
            #endif
        }
    }

    deinit {
        refreshTimer?.invalidate()
    }
}
