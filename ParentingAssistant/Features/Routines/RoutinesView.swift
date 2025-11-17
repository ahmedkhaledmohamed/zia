import SwiftUI

struct AssistRoutineRequest: Codable { let user_id: Int; let goal: String; let mode: String }

@MainActor
final class RoutinesVM: ObservableObject {
    @Published var planText: String = ""
    @Published var status = ""
    @Published var streaming = false
    private let sse = SSEClient()

    func design(userId: Int, jwt: String?) {
        guard !streaming else { return }
        streaming = true; status = "Designing…"; planText = ""

        if FeatureFlags.aiAssistEnabled == false {
            planText = "Bedtime Routine (Offline Mode)\n\n" +
                FeatureFlags.sampleRoutine.enumerated().map { "\($0.offset + 1). \($0.element)" }.joined(separator: "\n")
            status = "AI Assist disabled — local routine."
            streaming = false
            return
        }

        let body = AssistRoutineRequest(user_id: userId, goal: "Bedtime in 20 minutes, calm and screen-free", mode: "routines")
        sse.postStream(path: AppConfig.sseAssistPath, body: body, jwt: jwt) { [weak self] ev in
            Task { @MainActor in
                guard let self = self else { return }
                switch ev {
                case .token(let t): self.status = t
                case .final(let data):
                    print("[RoutinesVM] Received final data: \(data)")
                    if let json = try? JSONSerialization.data(withJSONObject: data) {
                        print("[RoutinesVM] JSON string: \(String(data: json, encoding: .utf8) ?? "")")
                        do {
                            let payload = try JSONDecoder().decode(RoutineFinalPayload.self, from: json)
                            print("[RoutinesVM] Decoded successfully: plan_text length = \(payload.plan_text.count)")
                            self.planText = payload.plan_text
                        } catch {
                            print("[RoutinesVM] Failed to decode RoutineFinalPayload: \(error)")
                            // Fallback: try to extract plan_text directly
                            if let dict = data as? [String: Any],
                               let text = dict["plan_text"] as? String {
                                self.planText = text
                            }
                        }
                    }
                    self.streaming = false; self.status = "Done"
                case .refusal(let msg):
                    self.planText = "Refusal: \(msg)"; self.status = "Refused"; self.streaming = false
                case .error(let e):
                    self.status = "Error: \(e)"; self.streaming = false
                case .unauthorized:
                    self.status = "Session expired. Please sign in again."
                    self.streaming = false
                    AppSession.shared.signOut()
                case .done: self.streaming = false
                default: break
                }
            }
        }
    }
}

struct RoutinesView: View {
    @StateObject private var vm = RoutinesVM()
    @ObservedObject private var session = AppSession.shared

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    HStack {
                        Text("Routines").font(.largeTitle.bold())
                        Spacer()
                        Button {
                            if let id = session.userId { vm.design(userId: id, jwt: session.jwt) }
                        } label: {
                            HStack {
                                Image(systemName: vm.streaming ? "bolt.fill" : "sparkles")
                                Text(vm.streaming ? "Designing…" : "Design Routine")
                            }
                        }
                        .buttonStyle(.borderedProminent)
                        .disabled(vm.streaming || session.userId == nil)
                    }

                    if !vm.status.isEmpty {
                        Text(vm.status).font(.subheadline).foregroundStyle(.secondary)
                    }

                    if !vm.planText.isEmpty {
                        VStack(alignment: .leading, spacing: 8) {
                            Text(vm.planText)
                                .font(.body)
                                .fixedSize(horizontal: false, vertical: true)
                        }
                        .padding()
                        .background(Color(.systemGray6))
                        .cornerRadius(12)
                    }
                }
                .padding()
            }
        }
    }
}
