import SwiftUI

// MARK: - Artifact Summary Model (uses ArtifactType from ArtifactsModels.swift)

struct ArtifactSummary: Identifiable {
    let id = UUID()
    let type: ArtifactType
    let title: String
    let subtitle: String
    let payload: [String: Any]

    var icon: String {
        switch type {
        case .mealPlan: return "fork.knife"
        case .bedtimeRoutine: return "moon.fill"
        case .choreSchedule: return "checklist"
        }
    }

    var iconColor: Color {
        switch type {
        case .mealPlan: return DS.Colors.badgeFresh
        case .bedtimeRoutine: return DS.Colors.badgeSleep
        case .choreSchedule: return DS.Colors.accent
        }
    }

    var actionLabel: String {
        switch type {
        case .mealPlan: return "View Meal Plan"
        case .bedtimeRoutine: return "View Routine"
        case .choreSchedule: return "View Chore Chart"
        }
    }
}

// MARK: - Chat Message Model

struct ChatMessage: Identifiable {
    let id: UUID
    var text: String
    let role: ChatBubbleRole
    let timestamp: Date
    var isStreaming: Bool
    var artifactSummary: ArtifactSummary?
    var meta: [String: Any]?
    var feedbackState: DSFeedbackState = .none
    var runId: Int?

    init(
        id: UUID = UUID(),
        text: String,
        role: ChatBubbleRole,
        timestamp: Date = Date(),
        isStreaming: Bool = false,
        artifactSummary: ArtifactSummary? = nil,
        meta: [String: Any]? = nil,
        feedbackState: DSFeedbackState = .none,
        runId: Int? = nil
    ) {
        self.id = id
        self.text = text
        self.role = role
        self.timestamp = timestamp
        self.isStreaming = isStreaming
        self.artifactSummary = artifactSummary
        self.meta = meta
        self.feedbackState = feedbackState
        self.runId = runId
    }
}

// MARK: - ChatView

struct ChatView: View {
    // Optional initial mission from Home navigation
    let initialMission: Mission?

    // Optional Siri question to process
    let siriQuestion: String?

    // Optional initial prompt from suggestions or agent config
    let initialPrompt: String?

    // Optional mode override (from agent config sheet)
    let initialMode: String?

    @State private var messageText = ""
    @State private var messages: [ChatMessage] = [
        ChatMessage(
            text: "Hi! I'm Zia, your family assistant. Ask me anything about meals, routines, or daily chaos.",
            role: .assistant,
            timestamp: Date()
        )
    ]
    @State private var isLoading = false
    @State private var streamingMessageId: UUID?
    @State private var errorMessage: String?
    @State private var showQuickActions = true
    @State private var hasProcessedInitialMission = false
    @State private var hasProcessedSiriQuestion = false
    @State private var hasProcessedInitialPrompt = false  // Step 3: Suggestion prompts
    @StateObject private var assistClient = AssistClient()
    @StateObject private var artifactsClient = ArtifactsClient()
    @StateObject private var feedbackClient = FeedbackClient()
    @StateObject private var conversationClient = ConversationClient()

    // Multi-turn conversation state
    @State private var currentConversationId: Int?
    @State private var isLoadingHistory = false

    // Save state for artifact cards
    @State private var isSaving = false
    @State private var savedArtifactIds: Set<String> = []

    // Feedback state
    @State private var showFeedbackSheet = false
    @State private var feedbackMessageId: UUID?
    @State private var pendingFeedbackType: DSFeedbackState = .none

    // Navigation state for artifact cards
    @State private var navigateToMeals = false
    @State private var navigateToRoutines = false
    @State private var navigateToChores = false
    @State private var selectedArtifactPayload: [String: Any]?
    @State private var showPaywall = false  // M-PAY.3: Paywall sheet
    @State private var quotaBannerText: String?  // M-PAY.3: Soft gate banner

    init(initialMission: Mission? = nil, siriQuestion: String? = nil, initialPrompt: String? = nil, initialMode: String? = nil) {
        self.initialMission = initialMission
        self.siriQuestion = siriQuestion
        self.initialPrompt = initialPrompt
        self.initialMode = initialMode
    }

    var body: some View {
        VStack(spacing: 0) {
            // Error banner at top
            if let error = errorMessage {
                DSErrorBannerView(message: error) {
                    errorMessage = nil
                }
                .padding(.horizontal, DS.Spacing.lg)
                .padding(.top, DS.Spacing.sm)
            }

            // Chat Messages
            ScrollViewReader { proxy in
                ScrollView {
                    LazyVStack(spacing: DS.Spacing.md) {
                        // Mission Chips (show only at start when no initial mission)
                        if showQuickActions && messages.count <= 1 && initialMission == nil {
                            missionChipsView
                        }

                        ForEach(messages) { message in
                            VStack(alignment: message.role == .user ? .trailing : .leading, spacing: DS.Spacing.sm) {
                                ChatBubble(
                                    text: message.text,
                                    role: message.role,
                                    timestamp: message.isStreaming ? nil : message.timestamp
                                )
                                .id(message.id)

                                // Show artifact card if present
                                if let artifact = message.artifactSummary {
                                    let artifactId = "\(message.id)-\(artifact.type)"
                                    ArtifactSummaryCard(
                                        artifact: artifact,
                                        isSaved: savedArtifactIds.contains(artifactId),
                                        isSaving: isSaving,
                                        onOpen: {
                                            handleArtifactOpen(artifact)
                                        },
                                        onSave: {
                                            handleArtifactSave(artifact, artifactId: artifactId)
                                        }
                                    )
                                    .padding(.horizontal, DS.Spacing.sm)
                                }

                                // Show feedback buttons for completed assistant messages
                                if message.role == .assistant && !message.isStreaming && message.text.count > 50 {
                                    DSFeedbackButtons(
                                        onThumbsUp: {
                                            handleFeedback(messageId: message.id, type: .thumbsUp)
                                        },
                                        onThumbsDown: {
                                            handleFeedback(messageId: message.id, type: .thumbsDown)
                                        },
                                        currentFeedback: message.feedbackState,
                                        isSubmitting: feedbackClient.isSubmitting && feedbackMessageId == message.id
                                    )
                                    .padding(.top, DS.Spacing.xs)
                                }
                            }
                        }

                        // Thinking indicator
                        if isLoading && streamingMessageId == nil {
                            thinkingIndicator
                        }
                    }
                    .padding(DS.Spacing.lg)
                }
                .background(DS.Colors.background)
                .onChange(of: messages.count) { _, _ in
                    scrollToBottom(proxy: proxy)
                }
                .onChange(of: messages.last?.text) { _, _ in
                    // Auto-scroll when streaming text updates
                    if streamingMessageId != nil {
                        scrollToBottom(proxy: proxy)
                    }
                }
            }

            // Input Bar
            inputBar
        }
        .navigationTitle("Chat")
        .navigationBarTitleDisplayMode(.inline)
        .sheet(isPresented: $navigateToMeals) {
            NavigationStack {
                MealPlannerView()
            }
        }
        .sheet(isPresented: $navigateToRoutines) {
            NavigationStack {
                BedtimeRoutineView()
            }
        }
        .sheet(isPresented: $navigateToChores) {
            NavigationStack {
                ChoresView()
            }
        }
        .sheet(isPresented: $showFeedbackSheet) {
            if let messageId = feedbackMessageId,
               messages.first(where: { $0.id == messageId }) != nil {
                DSFeedbackReasonSheet(
                    feedbackType: pendingFeedbackType,
                    reasonTags: pendingFeedbackType == .thumbsUp
                        ? (feedbackClient.reasonTags?.positive ?? [])
                        : (feedbackClient.reasonTags?.negative ?? []),
                    onSubmit: { reason, tags in
                        submitFeedbackWithReason(messageId: messageId, reason: reason, tags: tags)
                        showFeedbackSheet = false
                    },
                    onDismiss: {
                        showFeedbackSheet = false
                    }
                )
                .presentationDetents([.medium, .large])
            }
        }
        .task {
            // Fetch reason tags on view appear
            try? await feedbackClient.fetchReasonTags()

            // Load active conversation and history
            await loadActiveConversation()
        }
        .onAppear {
            Analytics.capture("screen_viewed", properties: ["screen": "chat"])
            // Process initial mission from Home if present
            if let mission = initialMission, !hasProcessedInitialMission {
                hasProcessedInitialMission = true
                // Small delay to ensure view is fully loaded
                DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) {
                    sendMission(mission)
                }
            }

            // Process Siri question if present
            if let question = siriQuestion, !hasProcessedSiriQuestion {
                hasProcessedSiriQuestion = true
                // Small delay to ensure view is fully loaded
                DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) {
                    sendSiriQuestion(question)
                }
            }

            // Process suggestion or agent-config prompt if present
            if let prompt = initialPrompt, !hasProcessedInitialPrompt {
                hasProcessedInitialPrompt = true
                DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) {
                    if let mode = initialMode {
                        // From agent config sheet — send with explicit mode
                        sendConfiguredPrompt(prompt, mode: mode)
                    } else {
                        // From suggestion — send without mode override
                        sendSuggestionPrompt(prompt)
                    }
                }
            }
        }
        .sheet(isPresented: $showPaywall) {
            PaywallView(triggerReason: "quota_exhausted")
        }
        .overlay(alignment: .top) {
            if let bannerText = quotaBannerText {
                PaywallBanner(text: bannerText)
                    .padding(.horizontal, DS.Spacing.md)
                    .padding(.top, DS.Spacing.sm)
            }
        }
    }

    // MARK: - Mission Chips View

    private var missionChipsView: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            Text("Quick actions")
                .font(DS.Typography.caption.font)
                .foregroundColor(DS.Colors.textTertiary)
                .padding(.horizontal, DS.Spacing.xs)

            ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: DS.Spacing.sm) {
                    ForEach(Missions.all) { mission in
                        DSMissionChip(
                            icon: mission.icon,
                            iconColor: mission.iconColor,
                            title: mission.title,
                            subtitle: mission.subtitle
                        ) {
                            sendMission(mission)
                        }
                        .disabled(isLoading)
                    }
                }
            }
        }
        .padding(.bottom, DS.Spacing.md)
    }

    // MARK: - Thinking Indicator

    private var thinkingIndicator: some View {
        HStack(spacing: DS.Spacing.sm) {
            ProgressView()
                .progressViewStyle(CircularProgressViewStyle(tint: DS.Colors.primary))

            Text("Thinking...")
                .font(DS.Typography.bodyMedium)
                .foregroundColor(DS.Colors.textSecondary)
                .italic()

            Spacer()
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.assistantBubble)
        .cornerRadius(DS.Radius.md)
    }

    // MARK: - Input Bar

    private var inputBar: some View {
        HStack(spacing: DS.Spacing.sm) {
            TextField("Type your message...", text: $messageText)
                .font(DS.Typography.bodyMedium)
                .padding(.horizontal, DS.Spacing.md)
                .padding(.vertical, DS.Spacing.sm)
                .background(DS.Colors.surface)
                .cornerRadius(DS.Radius.pill)
                .overlay(
                    RoundedRectangle(cornerRadius: DS.Radius.pill)
                        .stroke(DS.Colors.border, lineWidth: 1)
                )
                .opacity(isLoading ? 0.6 : 1.0)

            Button(action: sendMessage) {
                Image(systemName: "arrow.up.circle.fill")
                    .font(.system(size: 32))
                    .foregroundColor(canSend ? DS.Colors.primary : DS.Colors.textTertiary)
            }
            .disabled(!canSend)
        }
        .padding(DS.Spacing.lg)
        .background(DS.Colors.surface)
        .shadow(color: Color.black.opacity(0.05), radius: 8, x: 0, y: -2)
    }

    private var canSend: Bool {
        !messageText.isEmpty && !isLoading
    }

    // MARK: - Scroll Helper

    private func scrollToBottom(proxy: ScrollViewProxy) {
        if let lastMessage = messages.last {
            withAnimation(.easeOut(duration: 0.2)) {
                proxy.scrollTo(lastMessage.id, anchor: .bottom)
            }
        }
    }

    // MARK: - Load Active Conversation

    private func loadActiveConversation() async {
        guard !isLoadingHistory else { return }
        isLoadingHistory = true

        do {
            // Get or create active conversation
            let conversation = try await conversationClient.getActiveConversation()
            currentConversationId = conversation.id

            // Load message history if conversation has messages
            if conversation.messageCount > 0 {
                let historyMessages = try await conversationClient.getMessages(
                    conversationId: conversation.id,
                    limit: 20  // Load last 20 messages
                )

                // Convert to ChatMessage format (skip welcome message if we have history)
                if !historyMessages.isEmpty {
                    let chatMessages = historyMessages.map { msg in
                        ChatMessage(
                            text: msg.content,
                            role: msg.role == "user" ? .user : .assistant,
                            timestamp: msg.createdAt ?? Date(),
                            isStreaming: false
                        )
                    }
                    messages = chatMessages
                    showQuickActions = false
                }
            }
        } catch {
            // Silent failure - start fresh conversation
            print("Failed to load conversation: \(error)")
        }

        isLoadingHistory = false
    }

    // MARK: - Send Mission

    private func sendMission(_ mission: Mission) {
        guard !isLoading else { return }
        quotaBannerText = nil  // Clear stale banner before quota check

        // M-PAY.3: Check agent access
        if !GateService.shared.canAccessAgent(mission.modeHint) {
            showPaywall = true
            return
        }

        // M-PAY.3: Check message quota
        let gateAction = GateService.shared.quotaGateAction(for: "chat_messages")
        switch gateAction {
        case .hardGate:
            showPaywall = true
            return
        case .softGate(let text):
            quotaBannerText = text
        case .allow:
            quotaBannerText = nil
        }

        showQuickActions = false

        // Add user message with mission prompt
        let userMessage = ChatMessage(
            text: mission.prompt,
            role: .user,
            timestamp: Date()
        )
        messages.append(userMessage)

        // Start streaming with mode hint
        streamWithMode(goal: mission.prompt, mode: mission.modeHint)
    }

    // MARK: - Send Siri Question

    private func sendSiriQuestion(_ question: String) {
        guard !isLoading else { return }
        quotaBannerText = nil  // Clear stale banner

        showQuickActions = false

        // Add user message with Siri question
        let userMessage = ChatMessage(
            text: question,
            role: .user,
            timestamp: Date()
        )
        messages.append(userMessage)

        // Start streaming with generic mode (let intent classifier route)
        streamWithMode(goal: question, mode: nil)
    }

    // MARK: - Suggestion Prompt (Step 3)

    private func sendSuggestionPrompt(_ prompt: String) {
        guard !isLoading else { return }

        showQuickActions = false

        // Add user message with suggestion prompt
        let userMessage = ChatMessage(
            text: prompt,
            role: .user,
            timestamp: Date()
        )
        messages.append(userMessage)

        // Start streaming with generic mode (let intent classifier route based on prompt content)
        streamWithMode(goal: prompt, mode: nil)
    }

    /// Send a prompt from agent config sheet with explicit mode
    private func sendConfiguredPrompt(_ prompt: String, mode: String) {
        guard !isLoading else { return }

        showQuickActions = false

        let userMessage = ChatMessage(
            text: prompt,
            role: .user,
            timestamp: Date()
        )
        messages.append(userMessage)

        streamWithMode(goal: prompt, mode: mode)
    }

    // MARK: - Stream with Mode

    private func streamWithMode(goal: String, mode: String?) {
        isLoading = true
        streamingMessageId = nil
        errorMessage = nil

        assistClient.streamChatWithConversation(
            goal: goal,
            mode: mode,
            conversationId: currentConversationId,
            onToken: { token in
                if let streamId = streamingMessageId,
                   let index = messages.firstIndex(where: { $0.id == streamId }) {
                    messages[index].text += token
                } else {
                    let newMessageId = UUID()
                    let streamingMessage = ChatMessage(
                        id: newMessageId,
                        text: token,
                        role: .assistant,
                        timestamp: Date(),
                        isStreaming: true
                    )
                    messages.append(streamingMessage)
                    streamingMessageId = newMessageId
                }
            },
            onFinal: { responseText, meta, conversationId in
                // Update conversation ID if returned
                if let convId = conversationId {
                    currentConversationId = convId
                }

                // Extract run_id from meta if present
                let runId = meta?["run_id"] as? Int

                if let streamId = streamingMessageId,
                   let index = messages.firstIndex(where: { $0.id == streamId }) {
                    messages[index].text = responseText
                    messages[index].isStreaming = false
                    messages[index].meta = meta
                    messages[index].runId = runId

                    // Parse artifact from meta if present
                    if let artifact = parseArtifact(from: meta) {
                        messages[index].artifactSummary = artifact
                    }
                } else {
                    var assistantMessage = ChatMessage(
                        text: responseText,
                        role: .assistant,
                        timestamp: Date(),
                        meta: meta,
                        runId: runId
                    )
                    if let artifact = parseArtifact(from: meta) {
                        assistantMessage.artifactSummary = artifact
                    }
                    messages.append(assistantMessage)
                }
                isLoading = false
                streamingMessageId = nil
            },
            onError: { error in
                if let streamId = streamingMessageId {
                    messages.removeAll { $0.id == streamId }
                }
                let errorMsg = ChatMessage(
                    text: "I'm sorry, something went wrong. \(error)",
                    role: .assistant,
                    timestamp: Date()
                )
                messages.append(errorMsg)
                isLoading = false
                streamingMessageId = nil
            }
        )
    }

    // MARK: - Send Message

    private func sendMessage() {
        guard !messageText.isEmpty, !isLoading else { return }
        quotaBannerText = nil  // Clear stale banner before quota check

        // M-PAY.3: Check message quota
        let gateAction = GateService.shared.quotaGateAction(for: "chat_messages")
        switch gateAction {
        case .hardGate:
            showPaywall = true
            return
        case .softGate(let text):
            quotaBannerText = text
        case .allow:
            quotaBannerText = nil
        }

        Analytics.capture("chat_message_sent", properties: ["has_mission": initialMission != nil])

        let userGoal = messageText
        showQuickActions = false

        // Add user message
        let userMessage = ChatMessage(
            text: userGoal,
            role: .user,
            timestamp: Date()
        )
        messages.append(userMessage)
        messageText = ""

        // Use streamWithMode with nil mode for generic agent with conversation support
        streamWithMode(goal: userGoal, mode: nil)
    }

    // MARK: - Parse Artifact from Meta

    private func parseArtifact(from meta: [String: Any]?) -> ArtifactSummary? {
        guard let meta = meta else { return nil }

        // Check for explicit artifact object (chores agent)
        if let artifactDict = meta["artifact"] as? [String: Any],
           let typeString = artifactDict["type"] as? String,
           let type = ArtifactType(rawValue: typeString),
           let payload = artifactDict["payload"] as? [String: Any] {
            return buildArtifactSummary(type: type, payload: payload, meta: meta)
        }

        // Check for implicit artifacts based on intent
        if let intent = meta["intent"] as? String {
            switch intent {
            case "meal_planning":
                // Meal agent returns grocery in meta
                if let grocery = meta["grocery"] as? [String: Any] {
                    let payload: [String: Any] = [
                        "grocery": grocery,
                        "missing_grocery": meta["missing_grocery"] as Any
                    ]
                    return buildArtifactSummary(type: .mealPlan, payload: payload, meta: meta)
                }
            case "routines":
                // Routine agent - check for steps in response
                if meta["steps"] != nil || meta["routine_type"] != nil {
                    return buildArtifactSummary(type: .bedtimeRoutine, payload: [:], meta: meta)
                }
            default:
                break
            }
        }

        return nil
    }

    private func buildArtifactSummary(type: ArtifactType, payload: [String: Any], meta: [String: Any]) -> ArtifactSummary {
        let title: String
        let subtitle: String

        switch type {
        case .mealPlan:
            let recipeCount = (meta["recipes"] as? [String])?.count ?? 0
            let hasGrocery = meta["grocery"] != nil
            title = "Meal Plan Ready"
            subtitle = hasGrocery ? "\(recipeCount) recipes · grocery list included" : "\(recipeCount) recipes"

        case .bedtimeRoutine:
            let targetTime = meta["target_time"] as? String ?? "bedtime"
            title = "Bedtime Routine"
            subtitle = "Routine for \(targetTime)"

        case .choreSchedule:
            if let days = (payload["days"] as? [[String: Any]]) {
                let taskCount = days.reduce(0) { $0 + ((($1["tasks"] as? [[String: Any]])?.count) ?? 0) }
                title = "Chore Schedule"
                subtitle = "\(days.count) days · \(taskCount) tasks"
            } else {
                title = "Chore Schedule"
                subtitle = "Weekly chore chart"
            }
        }

        return ArtifactSummary(
            type: type,
            title: title,
            subtitle: subtitle,
            payload: payload
        )
    }

    // MARK: - Artifact Actions

    private func handleArtifactOpen(_ artifact: ArtifactSummary) {
        selectedArtifactPayload = artifact.payload
        switch artifact.type {
        case .mealPlan:
            navigateToMeals = true
        case .bedtimeRoutine:
            navigateToRoutines = true
        case .choreSchedule:
            navigateToChores = true
        }
    }

    private func handleArtifactSave(_ artifact: ArtifactSummary, artifactId: String) {
        guard !isSaving else { return }

        isSaving = true
        errorMessage = nil

        // Generate title with date
        let formatter = DateFormatter()
        formatter.dateStyle = .medium

        let title: String
        switch artifact.type {
        case .mealPlan:
            title = "Meal Plan - \(formatter.string(from: Date()))"
        case .bedtimeRoutine:
            title = "Bedtime Routine - \(formatter.string(from: Date()))"
        case .choreSchedule:
            title = "Chore Schedule - \(formatter.string(from: Date()))"
        }

        // Convert [String: Any] to [String: AnyCodable]
        let payload = convertToAnyCodable(artifact.payload)

        Task {
            do {
                _ = try await artifactsClient.saveArtifact(
                    type: artifact.type,
                    title: title,
                    payload: payload
                )
                isSaving = false
                savedArtifactIds.insert(artifactId)
            } catch {
                isSaving = false
                errorMessage = "Failed to save: \(error.localizedDescription)"
            }
        }
    }

    // MARK: - Helper: Convert [String: Any] to [String: AnyCodable]

    private func convertToAnyCodable(_ dict: [String: Any]) -> [String: AnyCodable] {
        var result: [String: AnyCodable] = [:]
        for (key, value) in dict {
            result[key] = AnyCodable(value)
        }
        return result
    }

    // MARK: - Feedback Handling

    private func handleFeedback(messageId: UUID, type: DSFeedbackState) {
        Analytics.capture("feedback_given", properties: ["signal": type == .thumbsUp ? "up" : "down"])
        guard let index = messages.firstIndex(where: { $0.id == messageId }) else { return }

        // If already submitted same feedback, ignore
        if messages[index].feedbackState == type {
            return
        }

        // Update UI immediately
        messages[index].feedbackState = type
        feedbackMessageId = messageId
        pendingFeedbackType = type

        // For thumbs down, show reason sheet
        // For thumbs up, submit immediately but optionally show sheet
        if type == .thumbsDown {
            showFeedbackSheet = true
        } else {
            // Submit thumbs up immediately
            submitFeedback(messageId: messageId, reason: nil, tags: nil)
        }
    }

    private func submitFeedback(messageId: UUID, reason: String?, tags: [String]?) {
        guard let index = messages.firstIndex(where: { $0.id == messageId }) else { return }
        let message = messages[index]

        // Extract intent from meta
        let intent = message.meta?["intent"] as? String

        Task {
            do {
                _ = try await feedbackClient.submitFeedback(
                    type: message.feedbackState == .thumbsUp ? .thumbsUp : .thumbsDown,
                    targetType: .assistResponse,
                    runId: message.runId,
                    intent: intent,
                    reason: reason,
                    reasonTags: tags,
                    responseSnippet: String(message.text.prefix(200))
                )
            } catch {
                // Silently fail - feedback is best-effort
                print("Failed to submit feedback: \(error)")
            }
        }
    }

    private func submitFeedbackWithReason(messageId: UUID, reason: String?, tags: [String]) {
        submitFeedback(messageId: messageId, reason: reason, tags: tags.isEmpty ? nil : tags)
    }
}

// MARK: - Artifact Summary Card

struct ArtifactSummaryCard: View {
    let artifact: ArtifactSummary
    let isSaved: Bool
    let isSaving: Bool
    let onOpen: () -> Void
    let onSave: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
            // Header with icon and title
            HStack(spacing: DS.Spacing.sm) {
                ZStack {
                    Circle()
                        .fill(artifact.iconColor.opacity(0.15))
                        .frame(width: 36, height: 36)

                    Image(systemName: artifact.icon)
                        .font(.system(size: 16))
                        .foregroundColor(artifact.iconColor)
                }

                VStack(alignment: .leading, spacing: 2) {
                    Text(artifact.title)
                        .font(DS.Typography.labelLarge)
                        .foregroundColor(DS.Colors.textPrimary)

                    Text(artifact.subtitle)
                        .font(DS.Typography.caption.font)
                        .foregroundColor(DS.Colors.textSecondary)
                }

                Spacer()
            }

            // Action buttons
            HStack(spacing: DS.Spacing.sm) {
                Button(action: onOpen) {
                    HStack(spacing: DS.Spacing.xs) {
                        Image(systemName: "arrow.right.circle")
                        Text(artifact.actionLabel)
                    }
                    .font(DS.Typography.labelMedium)
                    .foregroundColor(DS.Colors.primary)
                    .padding(.horizontal, DS.Spacing.md)
                    .padding(.vertical, DS.Spacing.xs)
                    .background(DS.Colors.primary.opacity(0.1))
                    .cornerRadius(DS.Radius.sm)
                }

                Button(action: onSave) {
                    HStack(spacing: DS.Spacing.xs) {
                        if isSaving {
                            ProgressView()
                                .scaleEffect(0.7)
                        } else if isSaved {
                            Image(systemName: "checkmark")
                            Text("Saved")
                        } else {
                            Image(systemName: "square.and.arrow.down")
                            Text("Save")
                        }
                    }
                    .font(DS.Typography.labelMedium)
                    .foregroundColor(isSaved ? DS.Colors.success : DS.Colors.textSecondary)
                    .padding(.horizontal, DS.Spacing.md)
                    .padding(.vertical, DS.Spacing.xs)
                    .background(isSaved ? DS.Colors.success.opacity(0.1) : DS.Colors.surface)
                    .cornerRadius(DS.Radius.sm)
                    .overlay(
                        RoundedRectangle(cornerRadius: DS.Radius.sm)
                            .stroke(isSaved ? DS.Colors.success.opacity(0.3) : DS.Colors.border, lineWidth: 1)
                    )
                }
                .disabled(isSaved || isSaving)
            }
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.surface)
        .cornerRadius(DS.Radius.md)
        .overlay(
            RoundedRectangle(cornerRadius: DS.Radius.md)
                .stroke(artifact.iconColor.opacity(0.3), lineWidth: 1)
        )
    }
}

#Preview {
    NavigationStack {
        ChatView()
    }
}

#Preview {
    NavigationStack {
        ChatView(initialMission: Missions.planDinners)
    }
}
