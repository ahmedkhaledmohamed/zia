import SwiftUI

struct AssistRequest: Codable {
    let user_id: Int
    let goal: String
    let mode: String?  // Optional: nil for generic agent, "meals"/"chores"/"routines" for specific agents
}

@MainActor
final class MealsVM: ObservableObject {
    @Published var planText: String = ""
    @Published var groups: [GroceryAisleGroup] = []
    @Published var streaming: Bool = false
    @Published var status: String = ""

    private let sse = SSEClient()

    func startPlanning(userId: Int, jwt: String?) {
        guard !streaming else { return }
        streaming = true
        planText = ""
        groups = []
        status = "Starting…"

        if FeatureFlags.aiAssistEnabled == false {
            // local fallback: deterministic weekly rotation
            planText = "Weekly Plan (Offline Mode):\n" +
                FeatureFlags.sampleMeals.enumerated().map { "Day \($0.offset + 1): \($0.element)" }.joined(separator: "\n")
            groups = [GroceryAisleGroup(aisle: "Pantry",
                                        items: FeatureFlags.sampleMeals.map { GroceryItem(name: $0, aisle: "Pantry") })]
            streaming = false
            status = "AI Assist disabled — using local plan."
            return
        }

        let body = AssistRequest(user_id: userId, goal: "Plan dinners next week kid-friendly, avoid nuts", mode: "meals")
        sse.postStream(path: AppConfig.sseAssistPath, body: body, jwt: jwt) { [weak self] ev in
            Task { @MainActor in
                guard let self = self else { return }
                switch ev {
                case .token(let t):
                    self.status = t
                case .final(let data):
                    // decode into MealsFinalPayload
                    print("[MealsVM] Received final data: \(data)")
                    if let json = try? JSONSerialization.data(withJSONObject: data) {
                        print("[MealsVM] JSON string: \(String(data: json, encoding: .utf8) ?? "")")
                        if let payload = try? JSONDecoder().decode(MealsFinalPayload.self, from: json) {
                            print("[MealsVM] Decoded successfully: plan_text length = \(payload.plan_text.count)")
                            self.planText = payload.plan_text
                            // Convert dict aisles -> groups (if grocery data exists)
                            if let grocery = payload.grocery {
                                var out: [GroceryAisleGroup] = []
                                for (aisle, items) in grocery.aisles {
                                    out.append(GroceryAisleGroup(aisle: aisle, items: items))
                                }
                                self.groups = out.sorted { $0.aisle < $1.aisle }
                            } else {
                                // No grocery data provided
                                self.groups = []
                            }
                        } else {
                            print("[MealsVM] Failed to decode MealsFinalPayload")
                        }
                    }
                    self.streaming = false
                    self.status = "Done"
                case .refusal(let msg):
                    self.planText = "Refusal: \(msg)"
                    self.streaming = false
                    self.status = "Refused"
                case .error(let e):
                    self.status = "Error: \(e)"
                    self.streaming = false
                case .unauthorized:
                    self.status = "Session expired. Please sign in again."
                    self.streaming = false
                    AppSession.shared.signOut()
                case .done:
                    self.streaming = false
                case .context, .toolCall, .toolResult, .unknown:
                    break
                }
            }
        }
    }
}

struct MealsView: View {
    @StateObject private var vm = MealsVM()
    @ObservedObject private var session = AppSession.shared
    @State private var showList = false

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    HStack {
                        Text("Meals").font(.largeTitle.bold())
                        Spacer()
                        Button {
                            if let uid = session.userId {
                                vm.startPlanning(userId: uid, jwt: session.jwt)
                            }
                        } label: {
                            HStack {
                                Image(systemName: vm.streaming ? "bolt.fill" : "wand.and.stars")
                                Text(vm.streaming ? "Planning…" : "Plan Week")
                            }
                        }.buttonStyle(.borderedProminent)
                        .disabled(vm.streaming || session.userId == nil)
                    }

                    if !vm.status.isEmpty {
                        Text(vm.status).font(.subheadline).foregroundStyle(.secondary)
                    }

                    MealPlanCard(text: vm.planText)

                    if !vm.groups.isEmpty {
                        Button {
                            showList = true
                        } label: {
                            Label("Open Grocery List", systemImage: "cart")
                        }
                        .buttonStyle(.bordered)
                    }
                }
                .padding()
            }
            .navigationDestination(isPresented: $showList) {
                GroceryListView(groups: vm.groups)
            }
        }
    }
}
