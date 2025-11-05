import SwiftUI

struct AboutView: View {
    @StateObject private var session = AppSession.shared
    @State private var aiOn = FeatureFlags.aiAssistEnabled

    var body: some View {
        Form {
            Section(header: Text("Why not just use a generic assistant?")) {
                Text("""
We win on context, continuity, actions, safety, UX, and a data flywheel — not just answers.
Applied AI = capability + context + continuity + consequences.
""")
            }
            Section(header: Text("Privacy")) {
                Text("Local-first where possible. You control if AI is used. Export anytime.")
            }
            Section(header: Text("Features")) {
                Toggle("AI Assist Enabled", isOn: Binding(
                    get: { aiOn },
                    set: { aiOn = $0; FeatureFlags.aiAssistEnabled = $0 }
                ))
            }
<<<<<<< HEAD
            Section(header: Text("API")) {
                Text(AppConfig.baseURL.absoluteString)
                    .font(.footnote).foregroundStyle(.secondary)
            }
=======
>>>>>>> origin/feature/chores-routines-notifications
            Section {
                Button(action: {
                    session.signOut()
                }) {
                    HStack {
                        Spacer()
                        Text("Sign Out")
                            .foregroundColor(.red)
                        Spacer()
                    }
                }
            }
        }
        .navigationTitle("About")
    }
}
