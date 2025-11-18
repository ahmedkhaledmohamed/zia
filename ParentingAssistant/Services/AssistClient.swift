import Foundation

/// Request structure for /v1/assist/stream endpoint
struct AssistRequest: Codable {
    let user_id: Int
    let goal: String
    let mode: String?  // Optional: nil for generic agent, "meals"/"chores"/"routines" for specific agents
}

/// High-level client for interacting with the /v1/assist/stream endpoint
/// Wraps SSEClient and provides type-safe methods for chat, meal planning, and routines
@MainActor
final class AssistClient: ObservableObject {
    private let sseClient = SSEClient()
    private var jwt: String?
    private var userId: Int?

    init() {
        // Get auth info from AppSession
        let session = AppSession.shared
        self.jwt = session.jwt
        self.userId = session.userId
    }

    // MARK: - Chat Streaming

    /// Stream a chat conversation with the generic parenting agent
    /// - Parameters:
    ///   - goal: The user's question or request
    ///   - onToken: Called for each status token (e.g., "Planning your request...")
    ///   - onFinal: Called when the complete response is ready
    ///   - onError: Called if an error occurs
    func streamChat(
        goal: String,
        onToken: @escaping (String) -> Void,
        onFinal: @escaping (String) -> Void,
        onError: @escaping (String) -> Void
    ) {
        guard let userId = userId else {
            onError("Not authenticated")
            return
        }

        let request = AssistRequest(
            user_id: userId,
            goal: goal,
            mode: AssistMode.generic  // nil for generic parenting agent
        )

        sseClient.postStream(path: "/v1/assist/stream", body: request, jwt: jwt) { event in
            Task { @MainActor in
                switch event {
                case .token(let text):
                    onToken(text)
                case .final(let data):
                    // Parse plan_text from dictionary
                    if let planText = data["plan_text"] as? String {
                        onFinal(planText)
                    } else {
                        onError("Failed to parse final response")
                    }
                case .refusal(let message):
                    onFinal("I'm not able to help with that. \(message)")
                case .error(let message):
                    // Check for quota exceeded in error message
                    if message.contains("quota") || message.contains("Quota") {
                        onError("Monthly quota exceeded. Please try again later.")
                    } else {
                        onError(message)
                    }
                case .unauthorized:
                    onError("Authentication failed. Please sign in again.")
                default:
                    break
                }
            }
        }
    }

    /// Cancel any ongoing streaming request
    func cancel() {
        sseClient.cancel()
    }

    // MARK: - Meal Planning

    /// Generate a meal plan using the MealPlanner agent
    /// - Parameters:
    ///   - goal: User's meal planning goal (e.g., "3 easy dinners this week")
    ///   - onProgress: Called with progress updates
    ///   - completion: Called with the result (success with meal plan or failure with error)
    func generateMealPlan(
        goal: String,
        onProgress: @escaping (String) -> Void,
        completion: @escaping (Result<(planText: String, meals: [MealPlanDay], grocery: GroceryList?), Error>) -> Void
    ) {
        guard let userId = userId else {
            completion(.failure(NSError(domain: "AssistClient", code: 401, userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])))
            return
        }

        let request = AssistRequest(
            user_id: userId,
            goal: goal,
            mode: AssistMode.meals
        )

        let collectedMeals: [MealPlanDay] = []  // TODO: Parse from backend when available
        var collectedGrocery: GroceryList?
        var planText = ""

        sseClient.postStream(path: "/v1/assist/stream", body: request, jwt: jwt) { event in
            Task { @MainActor in
                switch event {
                case .token(let text):
                    onProgress(text)
                case .final(let data):
                    // Extract plan_text from dictionary
                    if let text = data["plan_text"] as? String {
                        planText = text

                        // Try to parse structured meal data from meta
                        if let meta = data["meta"] as? [String: Any],
                           let groceryData = meta["grocery"] as? [String: Any],
                           let aisles = groceryData["aisles"] as? [String: [String]] {
                            collectedGrocery = GroceryList(aisles: aisles)
                        }

                        // TODO: Parse meals from meta if backend provides structured meal data
                        // For now, we'll rely on planText only
                    }
                case .refusal(let message):
                    completion(.failure(NSError(domain: "AssistClient", code: 403, userInfo: [NSLocalizedDescriptionKey: message])))
                case .error(let message):
                    // Check for quota exceeded
                    if message.contains("quota") || message.contains("Quota") {
                        completion(.failure(NSError(domain: "AssistClient", code: 429, userInfo: [NSLocalizedDescriptionKey: "Monthly quota exceeded"])))
                    } else {
                        completion(.failure(NSError(domain: "AssistClient", code: 500, userInfo: [NSLocalizedDescriptionKey: message])))
                    }
                case .unauthorized:
                    completion(.failure(NSError(domain: "AssistClient", code: 401, userInfo: [NSLocalizedDescriptionKey: "Authentication failed"])))
                case .done(_):
                    // Stream complete, return results
                    completion(.success((planText: planText, meals: collectedMeals, grocery: collectedGrocery)))
                default:
                    break
                }
            }
        }
    }

    // MARK: - Bedtime Routine

    /// Generate a bedtime routine using the Routine agent
    /// - Parameters:
    ///   - goal: User's routine goal (e.g., "bedtime routine for 4 year old")
    ///   - onProgress: Called with progress updates
    ///   - completion: Called with the result (success with routine or failure with error)
    func generateBedtimeRoutine(
        goal: String,
        onProgress: @escaping (String) -> Void,
        completion: @escaping (Result<(planText: String, steps: [RoutineStep]), Error>) -> Void
    ) {
        guard let userId = userId else {
            completion(.failure(NSError(domain: "AssistClient", code: 401, userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])))
            return
        }

        let request = AssistRequest(
            user_id: userId,
            goal: goal,
            mode: AssistMode.routines
        )

        let collectedSteps: [RoutineStep] = []  // TODO: Parse from backend when available
        var planText = ""

        sseClient.postStream(path: "/v1/assist/stream", body: request, jwt: jwt) { event in
            Task { @MainActor in
                switch event {
                case .token(let text):
                    onProgress(text)
                case .final(let data):
                    // Extract plan_text from dictionary
                    if let text = data["plan_text"] as? String {
                        planText = text

                        // TODO: Parse structured routine steps from meta if backend provides them
                        // For now, we'll rely on planText only
                    }
                case .refusal(let message):
                    completion(.failure(NSError(domain: "AssistClient", code: 403, userInfo: [NSLocalizedDescriptionKey: message])))
                case .error(let message):
                    // Check for quota exceeded
                    if message.contains("quota") || message.contains("Quota") {
                        completion(.failure(NSError(domain: "AssistClient", code: 429, userInfo: [NSLocalizedDescriptionKey: "Monthly quota exceeded"])))
                    } else {
                        completion(.failure(NSError(domain: "AssistClient", code: 500, userInfo: [NSLocalizedDescriptionKey: message])))
                    }
                case .unauthorized:
                    completion(.failure(NSError(domain: "AssistClient", code: 401, userInfo: [NSLocalizedDescriptionKey: "Authentication failed"])))
                case .done(_):
                    // Stream complete, return results
                    completion(.success((planText: planText, steps: collectedSteps)))
                default:
                    break
                }
            }
        }
    }
}

// Note: ChatMessage is defined in ChatView.swift
// It uses ChatBubbleRole which has .user and .assistant cases
