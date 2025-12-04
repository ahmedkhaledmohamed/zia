import Foundation

/// Request structure for /v1/assist/stream endpoint
struct AssistRequest: Codable {
    let user_id: Int
    let goal: String
    let mode: String?  // Optional: nil for generic agent, "meals"/"chores"/"routines" for specific agents
    let conversation_id: Int?  // Optional: for multi-turn conversation support
}

/// High-level client for interacting with the /v1/assist/stream endpoint
/// Wraps SSEClient and provides type-safe methods for chat, meal planning, and routines
@MainActor
final class AssistClient: ObservableObject {
    private let sseClient = SSEClient()

    // Always read from AppSession dynamically to get current auth state
    private var jwt: String? {
        AppSession.shared.jwt
    }

    private var userId: Int? {
        AppSession.shared.userId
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
        conversationId: Int? = nil,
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
            mode: AssistMode.generic,  // nil for generic parenting agent
            conversation_id: conversationId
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
                case .quotaExceeded(let message):
                    onError(message)
                case .error(let message):
                    onError(message)
                case .unauthorized:
                    onError("Authentication failed. Please sign in again.")
                default:
                    break
                }
            }
        }
    }

    /// Stream a chat conversation with TRUE token-by-token streaming
    /// Each token from the LLM is emitted individually for real-time display
    /// - Parameters:
    ///   - goal: The user's question or request
    ///   - onToken: Called for each text token as it's generated (accumulate these for growing text)
    ///   - onFinal: Called when the complete response is ready (final text after any post-processing)
    ///   - onError: Called if an error occurs
    func streamChatWithTokens(
        goal: String,
        conversationId: Int? = nil,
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
            mode: AssistMode.generic,  // nil for generic parenting agent (enables true streaming)
            conversation_id: conversationId
        )

        sseClient.postStream(path: "/v1/assist/stream", body: request, jwt: jwt) { event in
            Task { @MainActor in
                switch event {
                case .token(let text):
                    // Each token is a chunk of the response - emit for real-time display
                    onToken(text)
                case .final(let data):
                    // Parse plan_text from dictionary - this is the complete, post-processed response
                    if let planText = data["plan_text"] as? String {
                        onFinal(planText)
                    } else {
                        onError("Failed to parse final response")
                    }
                case .refusal(let message):
                    onFinal("I'm not able to help with that. \(message)")
                case .quotaExceeded(let message):
                    onError(message)
                case .error(let message):
                    onError(message)
                case .unauthorized:
                    onError("Authentication failed. Please sign in again.")
                default:
                    break
                }
            }
        }
    }

    /// Stream a chat conversation with full meta support for artifact extraction
    /// - Parameters:
    ///   - goal: The user's question or request
    ///   - onToken: Called for each text token as it's generated
    ///   - onFinal: Called when complete with response text and full meta dictionary
    ///   - onError: Called if an error occurs
    func streamChatWithMeta(
        goal: String,
        conversationId: Int? = nil,
        onToken: @escaping (String) -> Void,
        onFinal: @escaping (String, [String: Any]?) -> Void,
        onError: @escaping (String) -> Void
    ) {
        guard let userId = userId else {
            onError("Not authenticated")
            return
        }

        let request = AssistRequest(
            user_id: userId,
            goal: goal,
            mode: AssistMode.generic,  // nil for generic parenting agent
            conversation_id: conversationId
        )

        sseClient.postStream(path: "/v1/assist/stream", body: request, jwt: jwt) { event in
            Task { @MainActor in
                switch event {
                case .token(let text):
                    onToken(text)
                case .final(let data):
                    // Extract plan_text and meta from dictionary
                    let planText = data["plan_text"] as? String ?? ""
                    let meta = data["meta"] as? [String: Any]
                    onFinal(planText, meta)
                case .refusal(let message):
                    onFinal("I'm not able to help with that. \(message)", nil)
                case .quotaExceeded(let message):
                    onError(message)
                case .error(let message):
                    onError(message)
                case .unauthorized:
                    onError("Authentication failed. Please sign in again.")
                default:
                    break
                }
            }
        }
    }

    /// Stream a chat conversation with mode hint for agent routing
    /// - Parameters:
    ///   - goal: The user's question or request
    ///   - mode: Optional mode hint to force specific agent routing (meals, chores, routines, or nil for auto)
    ///   - onToken: Called for each text token as it's generated
    ///   - onFinal: Called when complete with response text and full meta dictionary
    ///   - onError: Called if an error occurs
    func streamChatWithMode(
        goal: String,
        mode: String?,
        conversationId: Int? = nil,
        onToken: @escaping (String) -> Void,
        onFinal: @escaping (String, [String: Any]?) -> Void,
        onError: @escaping (String) -> Void
    ) {
        guard let userId = userId else {
            onError("Not authenticated")
            return
        }

        let request = AssistRequest(
            user_id: userId,
            goal: goal,
            mode: mode,
            conversation_id: conversationId
        )

        sseClient.postStream(path: "/v1/assist/stream", body: request, jwt: jwt) { event in
            Task { @MainActor in
                switch event {
                case .token(let text):
                    onToken(text)
                case .final(let data):
                    // Extract plan_text and meta from dictionary
                    let planText = data["plan_text"] as? String ?? ""
                    let meta = data["meta"] as? [String: Any]
                    onFinal(planText, meta)
                case .refusal(let message):
                    onFinal("I'm not able to help with that. \(message)", nil)
                case .quotaExceeded(let message):
                    onError(message)
                case .error(let message):
                    onError(message)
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
        conversationId: Int? = nil,
        onProgress: @escaping (String) -> Void,
        completion: @escaping (Result<(planText: String, meals: [MealPlanDay], grocery: GroceryList?, missingGrocery: GroceryList?), Error>) -> Void
    ) {
        guard let userId = userId else {
            completion(.failure(NSError(domain: "AssistClient", code: 401, userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])))
            return
        }

        let request = AssistRequest(
            user_id: userId,
            goal: goal,
            mode: AssistMode.meals,
            conversation_id: conversationId
        )

        let collectedMeals: [MealPlanDay] = []  // TODO: Parse from backend when available
        var collectedGrocery: GroceryList?
        var collectedMissingGrocery: GroceryList?
        var planText = ""
        var hasCompleted = false  // Prevent double-completion

        sseClient.postStream(path: "/v1/assist/stream", body: request, jwt: jwt) { event in
            Task { @MainActor in
                // Guard against calling completion multiple times
                guard !hasCompleted else { return }

                switch event {
                case .token(let text):
                    onProgress(text)
                case .final(let data):
                    // Extract plan_text from dictionary
                    if let text = data["plan_text"] as? String {
                        planText = text

                        // Try to parse structured meal data from meta
                        if let meta = data["meta"] as? [String: Any] {
                            // Parse regular grocery list - handle both [String] and [Any] arrays
                            if let groceryData = meta["grocery"] as? [String: Any],
                               let aislesRaw = groceryData["aisles"] as? [String: Any] {
                                var aisles: [String: [String]] = [:]
                                for (aisle, items) in aislesRaw {
                                    if let stringItems = items as? [String] {
                                        aisles[aisle] = stringItems
                                    } else if let anyItems = items as? [Any] {
                                        aisles[aisle] = anyItems.compactMap { $0 as? String }
                                    }
                                }
                                if !aisles.isEmpty {
                                    collectedGrocery = GroceryList(aisles: aisles)
                                }
                            }

                            // Parse pantry-filtered grocery list
                            if let missingGroceryData = meta["missing_grocery"] as? [String: Any],
                               let aislesRaw = missingGroceryData["aisles"] as? [String: Any] {
                                var aisles: [String: [String]] = [:]
                                for (aisle, items) in aislesRaw {
                                    if let stringItems = items as? [String] {
                                        aisles[aisle] = stringItems
                                    } else if let anyItems = items as? [Any] {
                                        aisles[aisle] = anyItems.compactMap { $0 as? String }
                                    }
                                }
                                if !aisles.isEmpty {
                                    collectedMissingGrocery = GroceryList(aisles: aisles)
                                }
                            }
                        }

                        // TODO: Parse meals from meta if backend provides structured meal data
                        // For now, we'll rely on planText only
                    }
                case .refusal(let message):
                    hasCompleted = true
                    completion(.failure(NSError(domain: "AssistClient", code: 403, userInfo: [NSLocalizedDescriptionKey: message])))
                case .quotaExceeded(let message):
                    hasCompleted = true
                    completion(.failure(NSError(domain: "AssistClient", code: 429, userInfo: [NSLocalizedDescriptionKey: message])))
                case .error(let message):
                    hasCompleted = true
                    completion(.failure(NSError(domain: "AssistClient", code: 500, userInfo: [NSLocalizedDescriptionKey: message])))
                case .unauthorized:
                    hasCompleted = true
                    completion(.failure(NSError(domain: "AssistClient", code: 401, userInfo: [NSLocalizedDescriptionKey: "Authentication failed"])))
                case .done(_):
                    hasCompleted = true
                    // Stream complete, return results
                    completion(.success((planText: planText, meals: collectedMeals, grocery: collectedGrocery, missingGrocery: collectedMissingGrocery)))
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
        conversationId: Int? = nil,
        onProgress: @escaping (String) -> Void,
        completion: @escaping (Result<(planText: String, steps: [RoutineStep], runModeSteps: [RoutineRunStep]), Error>) -> Void
    ) {
        guard let userId = userId else {
            completion(.failure(NSError(domain: "AssistClient", code: 401, userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])))
            return
        }

        let request = AssistRequest(
            user_id: userId,
            goal: goal,
            mode: AssistMode.routines,
            conversation_id: conversationId
        )

        var collectedSteps: [RoutineStep] = []
        var runModeSteps: [RoutineRunStep] = []
        var planText = ""
        var hasCompleted = false  // Prevent double-completion

        sseClient.postStream(path: "/v1/assist/stream", body: request, jwt: jwt) { event in
            Task { @MainActor in
                // Guard against calling completion multiple times
                guard !hasCompleted else { return }

                switch event {
                case .token(let text):
                    onProgress(text)
                case .final(let data):
                    // Extract plan_text from dictionary
                    if let text = data["plan_text"] as? String {
                        planText = text
                    }

                    // Parse run mode steps (Step 42)
                    if let stepsData = data["steps"] as? [[String: Any]] {
                        runModeSteps = stepsData.compactMap { stepDict -> RoutineRunStep? in
                            guard let order = stepDict["order"] as? Int,
                                  let title = stepDict["title"] as? String else {
                                return nil
                            }
                            return RoutineRunStep(
                                order: order,
                                title: title,
                                description: stepDict["description"] as? String ?? "",
                                icon: stepDict["icon"] as? String ?? "circle.fill",
                                durationMinutes: stepDict["duration_minutes"] as? Int ?? 5
                            )
                        }
                    }
                case .refusal(let message):
                    hasCompleted = true
                    completion(.failure(NSError(domain: "AssistClient", code: 403, userInfo: [NSLocalizedDescriptionKey: message])))
                case .quotaExceeded(let message):
                    hasCompleted = true
                    completion(.failure(NSError(domain: "AssistClient", code: 429, userInfo: [NSLocalizedDescriptionKey: message])))
                case .error(let message):
                    hasCompleted = true
                    completion(.failure(NSError(domain: "AssistClient", code: 500, userInfo: [NSLocalizedDescriptionKey: message])))
                case .unauthorized:
                    hasCompleted = true
                    completion(.failure(NSError(domain: "AssistClient", code: 401, userInfo: [NSLocalizedDescriptionKey: "Authentication failed"])))
                case .done(_):
                    hasCompleted = true
                    // Stream complete, return results
                    completion(.success((planText: planText, steps: collectedSteps, runModeSteps: runModeSteps)))
                default:
                    break
                }
            }
        }
    }

    // MARK: - Chore Schedule

    /// Generate a weekly chore schedule using the Chores agent
    /// - Parameters:
    ///   - goal: User's chore planning goal (e.g., "weekly chore schedule for family")
    ///   - onProgress: Called with progress updates
    ///   - completion: Called with the result (success with schedule or failure with error)
    func generateChoreSchedule(
        goal: String,
        conversationId: Int? = nil,
        onProgress: @escaping (String) -> Void,
        completion: @escaping (Result<(planText: String, days: [ChoreScheduleDay], summary: String?), Error>) -> Void
    ) {
        guard let userId = userId else {
            completion(.failure(NSError(domain: "AssistClient", code: 401, userInfo: [NSLocalizedDescriptionKey: "Not authenticated"])))
            return
        }

        let request = AssistRequest(
            user_id: userId,
            goal: goal,
            mode: AssistMode.chores,
            conversation_id: conversationId
        )

        var collectedDays: [ChoreScheduleDay] = []
        var planText = ""
        var summary: String?
        var hasCompleted = false  // Prevent double-completion

        sseClient.postStream(path: "/v1/assist/stream", body: request, jwt: jwt) { event in
            Task { @MainActor in
                // Guard against calling completion multiple times
                guard !hasCompleted else { return }

                switch event {
                case .token(let text):
                    onProgress(text)
                case .final(let data):
                    // Extract plan_text from dictionary
                    if let text = data["plan_text"] as? String {
                        planText = text
                    }

                    // Try to parse structured chore schedule from meta
                    if let meta = data["meta"] as? [String: Any] {
                        summary = meta["summary"] as? String

                        // Parse days array if provided
                        if let daysData = meta["days"] as? [[String: Any]] {
                            collectedDays = daysData.compactMap { dayDict -> ChoreScheduleDay? in
                                guard let label = dayDict["label"] as? String,
                                      let tasksData = dayDict["tasks"] as? [[String: Any]] else {
                                    return nil
                                }

                                let tasks = tasksData.compactMap { taskDict -> ChoreTask? in
                                    guard let title = taskDict["title"] as? String else { return nil }
                                    let assignee = taskDict["assignee"] as? String
                                    let duration = taskDict["duration_minutes"] as? Int
                                    return ChoreTask(title: title, assignee: assignee, durationMinutes: duration)
                                }

                                let date: Date?
                                if let dateString = dayDict["date"] as? String {
                                    date = ISO8601DateFormatter().date(from: dateString)
                                } else {
                                    date = nil
                                }

                                return ChoreScheduleDay(label: label, date: date, tasks: tasks)
                            }
                        }
                    }
                case .refusal(let message):
                    hasCompleted = true
                    completion(.failure(NSError(domain: "AssistClient", code: 403, userInfo: [NSLocalizedDescriptionKey: message])))
                case .quotaExceeded(let message):
                    hasCompleted = true
                    completion(.failure(NSError(domain: "AssistClient", code: 429, userInfo: [NSLocalizedDescriptionKey: message])))
                case .error(let message):
                    hasCompleted = true
                    completion(.failure(NSError(domain: "AssistClient", code: 500, userInfo: [NSLocalizedDescriptionKey: message])))
                case .unauthorized:
                    hasCompleted = true
                    completion(.failure(NSError(domain: "AssistClient", code: 401, userInfo: [NSLocalizedDescriptionKey: "Authentication failed"])))
                case .done(_):
                    hasCompleted = true
                    // Stream complete, return results
                    completion(.success((planText: planText, days: collectedDays, summary: summary)))
                default:
                    break
                }
            }
        }
    }
    // MARK: - Conversation-Aware Streaming

    /// Stream a chat conversation with full conversation support
    /// Returns conversation_id for tracking multi-turn conversations
    /// - Parameters:
    ///   - goal: The user's question or request
    ///   - mode: Optional mode hint to force specific agent routing
    ///   - conversationId: Optional conversation ID to continue existing conversation
    ///   - onToken: Called for each text token as it's generated
    ///   - onFinal: Called when complete with response text, meta, and conversation_id
    ///   - onError: Called if an error occurs
    func streamChatWithConversation(
        goal: String,
        mode: String? = nil,
        conversationId: Int? = nil,
        onToken: @escaping (String) -> Void,
        onFinal: @escaping (String, [String: Any]?, Int?) -> Void,
        onError: @escaping (String) -> Void
    ) {
        guard let userId = userId else {
            onError("Not authenticated")
            return
        }

        let request = AssistRequest(
            user_id: userId,
            goal: goal,
            mode: mode,
            conversation_id: conversationId
        )

        var returnedConversationId: Int? = conversationId

        sseClient.postStream(path: "/v1/assist/stream", body: request, jwt: jwt) { event in
            Task { @MainActor in
                switch event {
                case .token(let text):
                    onToken(text)
                case .final(let data):
                    // Extract plan_text, meta, and conversation_id from dictionary
                    let planText = data["plan_text"] as? String ?? ""
                    let meta = data["meta"] as? [String: Any]
                    if let convId = data["conversation_id"] as? Int {
                        returnedConversationId = convId
                    }
                    onFinal(planText, meta, returnedConversationId)
                case .refusal(let message):
                    onFinal("I'm not able to help with that. \(message)", nil, returnedConversationId)
                case .quotaExceeded(let message):
                    onError(message)
                case .error(let message):
                    onError(message)
                case .unauthorized:
                    onError("Authentication failed. Please sign in again.")
                case .done(_):
                    // Stream complete - conversation_id was already extracted from final event
                    break
                default:
                    break
                }
            }
        }
    }
}

// Note: ChatMessage is defined in ChatView.swift
// It uses ChatBubbleRole which has .user and .assistant cases
