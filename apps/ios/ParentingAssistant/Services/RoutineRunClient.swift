import Foundation

/// Client for managing routine run tracking (Step 42)
/// Tracks step-by-step execution of routines with timers and progress
@MainActor
final class RoutineRunClient: ObservableObject {
    @Published var isLoading = false
    @Published var activeRun: RoutineRun?
    @Published var stats: RoutineStats?
    @Published var currentRunId: Int?

    private var jwt: String? { AppSession.shared.jwt }

    // Custom decoder for dates
    private var decoder: JSONDecoder {
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = APIDateCoding.decodingStrategy
        return decoder
    }

    // MARK: - Start Run

    /// Start a new routine run
    func startRun(
        artifactId: Int?,
        routineType: String,
        totalSteps: Int
    ) async throws -> Int {
        guard let jwt = jwt else {
            throw NSError(domain: "RoutineRunClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        isLoading = true
        defer { isLoading = false }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/routine-runs/start")
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")

        struct StartRequest: Codable {
            let artifactId: Int?
            let routineType: String
            let totalSteps: Int

            enum CodingKeys: String, CodingKey {
                case artifactId = "artifact_id"
                case routineType = "routine_type"
                case totalSteps = "total_steps"
            }
        }

        let body = StartRequest(
            artifactId: artifactId,
            routineType: routineType,
            totalSteps: totalSteps
        )
        request.httpBody = try JSONEncoder().encode(body)

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse,
              httpResponse.statusCode == 200 else {
            let statusCode = (response as? HTTPURLResponse)?.statusCode ?? 0
            throw NSError(domain: "RoutineRunClient", code: statusCode,
                         userInfo: [NSLocalizedDescriptionKey: "Failed to start run"])
        }

        let result = try decoder.decode(StartRunResponse.self, from: data)
        currentRunId = result.runId
        return result.runId
    }

    // MARK: - Update Step Progress

    /// Update progress on a specific step
    /// - Parameters:
    ///   - runId: The current run ID
    ///   - stepOrder: Zero-indexed step number
    ///   - action: "start", "complete", or "skip"
    func updateStep(
        runId: Int,
        stepOrder: Int,
        action: String
    ) async throws -> StepProgressResponse {
        guard let jwt = jwt else {
            throw NSError(domain: "RoutineRunClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/routine-runs/\(runId)/step")
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")

        struct StepRequest: Codable {
            let stepOrder: Int
            let action: String

            enum CodingKeys: String, CodingKey {
                case stepOrder = "step_order"
                case action
            }
        }

        let body = StepRequest(stepOrder: stepOrder, action: action)
        request.httpBody = try JSONEncoder().encode(body)

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse,
              httpResponse.statusCode == 200 else {
            let statusCode = (response as? HTTPURLResponse)?.statusCode ?? 0
            throw NSError(domain: "RoutineRunClient", code: statusCode,
                         userInfo: [NSLocalizedDescriptionKey: "Failed to update step"])
        }

        return try decoder.decode(StepProgressResponse.self, from: data)
    }

    // MARK: - Complete Run

    /// Mark a routine run as completed
    func completeRun(
        runId: Int,
        rating: Int? = nil,
        notes: String? = nil
    ) async throws -> CompleteRunResponse {
        guard let jwt = jwt else {
            throw NSError(domain: "RoutineRunClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        isLoading = true
        defer { isLoading = false }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/routine-runs/\(runId)/complete")
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")

        struct CompleteRequest: Codable {
            let rating: Int?
            let notes: String?
        }

        let body = CompleteRequest(rating: rating, notes: notes)
        request.httpBody = try JSONEncoder().encode(body)

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse,
              httpResponse.statusCode == 200 else {
            let statusCode = (response as? HTTPURLResponse)?.statusCode ?? 0
            throw NSError(domain: "RoutineRunClient", code: statusCode,
                         userInfo: [NSLocalizedDescriptionKey: "Failed to complete run"])
        }

        currentRunId = nil
        activeRun = nil
        return try decoder.decode(CompleteRunResponse.self, from: data)
    }

    // MARK: - Abandon Run

    /// Mark a routine run as abandoned
    func abandonRun(runId: Int) async throws {
        guard let jwt = jwt else {
            throw NSError(domain: "RoutineRunClient", code: 401,
                         userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])
        }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/routine-runs/\(runId)/abandon")
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = "{}".data(using: .utf8)

        let (_, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse,
              httpResponse.statusCode == 200 else {
            let statusCode = (response as? HTTPURLResponse)?.statusCode ?? 0
            throw NSError(domain: "RoutineRunClient", code: statusCode,
                         userInfo: [NSLocalizedDescriptionKey: "Failed to abandon run"])
        }

        currentRunId = nil
        activeRun = nil
    }

    // MARK: - Get Active Run

    /// Check for any in-progress routine run
    func fetchActiveRun() async throws {
        guard let jwt = jwt else { return }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/routine-runs/active")
        var request = URLRequest(url: url)
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse,
              httpResponse.statusCode == 200 else {
            return
        }

        let result = try decoder.decode(ActiveRunResponse.self, from: data)
        activeRun = result.activeRun
        currentRunId = activeRun?.resolvedId
    }

    // MARK: - Get Stats

    /// Fetch routine completion statistics and streak info
    func fetchStats(days: Int = 30) async throws {
        guard let jwt = jwt else { return }

        isLoading = true
        defer { isLoading = false }

        let url = AppConfig.baseURL.appendingPathComponent("/v1/routine-runs/stats")
        var components = URLComponents(url: url, resolvingAgainstBaseURL: false)!
        components.queryItems = [URLQueryItem(name: "days", value: String(days))]

        var request = URLRequest(url: components.url!)
        request.setValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse,
              httpResponse.statusCode == 200 else {
            return
        }

        stats = try decoder.decode(RoutineStats.self, from: data)
    }

    // MARK: - Fire and Forget Helpers

    /// Start a step (non-blocking, fire-and-forget)
    func startStepAsync(runId: Int, stepOrder: Int) {
        Task {
            do {
                _ = try await updateStep(runId: runId, stepOrder: stepOrder, action: "start")
            } catch {
                print("Failed to start step: \(error)")
            }
        }
    }

    /// Complete a step (non-blocking, fire-and-forget)
    func completeStepAsync(runId: Int, stepOrder: Int) {
        Task {
            do {
                _ = try await updateStep(runId: runId, stepOrder: stepOrder, action: "complete")
            } catch {
                print("Failed to complete step: \(error)")
            }
        }
    }

    /// Skip a step (non-blocking, fire-and-forget)
    func skipStepAsync(runId: Int, stepOrder: Int) {
        Task {
            do {
                _ = try await updateStep(runId: runId, stepOrder: stepOrder, action: "skip")
            } catch {
                print("Failed to skip step: \(error)")
            }
        }
    }
}
