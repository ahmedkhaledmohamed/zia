import SwiftUI

struct AssistRoutineRequest: Codable { let user_id: Int; let goal: String; let mode: String }

@MainActor
final class RoutinesVM: ObservableObject {
    @Published var steps: [RoutineStep] = []
    @Published var status = ""
    @Published var streaming = false
    private let sse = SSEClient()

    func design(userId: Int, jwt: String?) {
        guard !streaming else { return }
        streaming = true; status = "Designing…"; steps = []

        if FeatureFlags.aiAssistEnabled == false {
            steps = FeatureFlags.sampleRoutine.map { RoutineStep(title: $0, duration_min: 5, note: nil) }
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
                    if let json = try? JSONSerialization.data(withJSONObject: data),
                       let payload = try? JSONDecoder().decode(RoutineFinalPayload.self, from: json) {
                        self.steps = payload.steps
                    }
                    self.streaming = false; self.status = "Done"
                case .refusal(let msg):
                    self.steps = []; self.status = "Refused: \(msg)"; self.streaming = false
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
            List {
                Section("Steps") {
                    ForEach(vm.steps) { s in
                        VStack(alignment: .leading, spacing: 4) {
                            Text(s.title).font(.body)
                            if let d = s.duration_min {
                                Text("\(d) min").font(.caption).foregroundStyle(.secondary)
                            }
                            if let note = s.note, !note.isEmpty {
                                Text(note).font(.caption2).foregroundStyle(.secondary)
                            }
                        }.padding(.vertical, 2)
                    }
                }
            }
            .navigationTitle("Routines")
            .toolbar {
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button {
                        if let id = session.userId { vm.design(userId: id, jwt: session.jwt) }
                    } label: { Label("Design", systemImage: vm.streaming ? "bolt.fill" : "sparkles") }
                    .disabled(vm.streaming || session.userId == nil)
                }
            }
        }
    }
}
