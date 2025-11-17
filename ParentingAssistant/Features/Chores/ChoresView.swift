import SwiftUI

struct AssistChoresRequest: Codable { let user_id: Int; let goal: String; let mode: String }

@MainActor
final class ChoresVM: ObservableObject {
    @Published var planText: String = ""
    @Published var streaming = false
    @Published var status = ""
    private let sse = SSEClient()

    func plan(userId: Int, jwt: String?) {
        guard !streaming else { return }
        streaming = true; status = "Planning…"; planText = ""

        if FeatureFlags.aiAssistEnabled == false {
            planText = "2-week tidy rotation (Offline Mode).\n\nSample chores:\n" +
                FeatureFlags.sampleChores.enumerated().map { "\($0.offset + 1). \($0.element)" }.joined(separator: "\n")
            streaming = false
            status = "AI Assist disabled — local plan."
            return
        }

        let body = AssistChoresRequest(user_id: userId, goal: "Set a 2-week tidy routine at 6pm weekdays", mode: "chores")
        sse.postStream(path: AppConfig.sseAssistPath, body: body, jwt: jwt) { [weak self] ev in
            Task { @MainActor in
                guard let self = self else { return }
                switch ev {
                case .token(let t): self.status = t
                case .final(let data):
                    print("[ChoresVM] Received final data: \(data)")
                    if let json = try? JSONSerialization.data(withJSONObject: data) {
                        print("[ChoresVM] JSON string: \(String(data: json, encoding: .utf8) ?? "")")
                        do {
                            let payload = try JSONDecoder().decode(ChoresFinalPayload.self, from: json)
                            print("[ChoresVM] Decoded successfully: plan_text length = \(payload.plan_text.count)")
                            self.planText = payload.plan_text
                        } catch {
                            print("[ChoresVM] Failed to decode ChoresFinalPayload: \(error)")
                            // Fallback: try to extract plan_text directly
                            if let dict = data as? [String: Any],
                               let text = dict["plan_text"] as? String {
                                self.planText = text
                            }
                        }
                    }
                    self.streaming = false; self.status = "Done"
                case .refusal(let msg):
                    self.planText = "Refusal: \(msg)"
                    self.streaming = false; self.status = "Refused"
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

struct ChoresView: View {
    @StateObject private var vm = ChoresVM()
    @ObservedObject private var session = AppSession.shared

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    HStack {
                        Text("Chores").font(.largeTitle.bold())
                        Spacer()
                        Button {
                            if let id = session.userId { vm.plan(userId: id, jwt: session.jwt) }
                        } label: {
                            HStack {
                                Image(systemName: vm.streaming ? "bolt.fill" : "calendar.badge.plus")
                                Text(vm.streaming ? "Planning…" : "Plan Chores")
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
