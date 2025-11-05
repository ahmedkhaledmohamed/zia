import SwiftUI

struct AssistChoresRequest: Codable { let user_id: Int; let goal: String; let mode: String }

@MainActor
final class ChoresVM: ObservableObject {
    @Published var summary: String = ""
    @Published var items: [ChoreOccurrence] = []
    @Published var streaming = false
    @Published var status = ""
    private let sse = SSEClient()

    func plan(userId: Int, jwt: String?) {
        guard !streaming else { return }
        streaming = true; status = "Planning…"; summary = ""; items = []

        if FeatureFlags.aiAssistEnabled == false {
            items = FeatureFlags.sampleChores.map {
                ChoreOccurrence(name: $0, at: Calendar.current.date(byAdding: .day, value: Int.random(in: 0...6), to: Date())!)
            }
            summary = "2-week tidy rotation (Offline Mode)."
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
                        let decoder = JSONDecoder()
                        // Custom date decoder to handle "2025-11-04T18:00:00" format
                        decoder.dateDecodingStrategy = .custom { decoder in
                            let container = try decoder.singleValueContainer()
                            let dateStr = try container.decode(String.self)

                            // ISO8601 formatter for "2025-11-04T18:00:00"
                            let formatter = DateFormatter()
                            formatter.dateFormat = "yyyy-MM-dd'T'HH:mm:ss"
                            formatter.timeZone = TimeZone(secondsFromGMT: 0)

                            if let date = formatter.date(from: dateStr) {
                                return date
                            }
                            throw DecodingError.dataCorruptedError(in: container, debugDescription: "Cannot decode date string \(dateStr)")
                        }
                        do {
                            let payload = try decoder.decode(ChoresFinalPayload.self, from: json)
                            print("[ChoresVM] Decoded successfully: \(payload.occurrences.count) occurrences")
                            self.summary = payload.summary
                            self.items = payload.occurrences
                        } catch {
                            print("[ChoresVM] Failed to decode ChoresFinalPayload: \(error)")
                        }
                    }
                    self.streaming = false; self.status = "Done"
                case .refusal(let msg):
                    self.summary = "Refusal: \(msg)"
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

    func scheduleAll() {
        for oc in items { Notifier.schedule(title: oc.name, at: oc.at) }
    }
}

struct ChoresView: View {
    @StateObject private var vm = ChoresVM()
    @ObservedObject private var session = AppSession.shared

    var body: some View {
        NavigationStack {
            List {
                if !vm.summary.isEmpty {
                    Section("Plan") { Text(vm.summary) }
                }
                Section("Occurrences") {
                    ForEach(vm.items) { it in
                        HStack {
                            Text(it.name)
                            Spacer()
                            Text(it.at.formatted(date: .abbreviated, time: .shortened))
                                .foregroundStyle(.secondary)
                        }
                    }
                }
            }
            .navigationTitle("Chores")
            .toolbar {
                ToolbarItemGroup(placement: .navigationBarTrailing) {
                    Button {
                        if let id = session.userId { vm.plan(userId: id, jwt: session.jwt) }
                    } label: { Label("Plan", systemImage: vm.streaming ? "bolt.fill" : "calendar.badge.plus") }
                    .disabled(vm.streaming || session.userId == nil)

                    Button {
                        Task { _ = await Notifier.requestPermission(); vm.scheduleAll() }
                    } label: { Label("Notify", systemImage: "bell.badge") }
                    .disabled(vm.items.isEmpty)
                }
            }
        }
    }
}
