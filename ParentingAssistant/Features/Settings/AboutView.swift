import SwiftUI

struct AboutView: View {
    @State private var aiOn = FeatureFlags.aiAssistEnabled
    @State private var apiHost: String = AppConfig.baseURL.absoluteString
    @State private var showSaved = false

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
            Section(header: Text("Account")) {
                Button(role: .destructive) {
                    AppSession.shared.signOut()
                } label: {
                    Label("Sign Out", systemImage: "rectangle.portrait.and.arrow.right")
                }
            }
            #if DEBUG
            Section(header: Text("Debug API Host")) {
                TextField("https://api.example.com", text: $apiHost)
                    .textInputAutocapitalization(.never)
                    .autocorrectionDisabled(true)
                    .keyboardType(.URL)
                HStack {
                    Button("Save") {
                        AppConfig.setAPIHostOverride(apiHost)
                        showSaved = true
                    }
                    Button("Reset") {
                        AppConfig.resetAPIHost()
                        apiHost = AppConfig.baseURL.absoluteString
                    }
                }
                if showSaved {
                    Text("Saved. Restart app to ensure new host is used on all requests.")
                        .font(.caption).foregroundStyle(.secondary)
                }
                Text(AppConfig.baseURL.absoluteString)
                    .font(.footnote).foregroundStyle(.secondary)
            }
            #else
            Section(header: Text("API")) {
                Text(AppConfig.baseURL.absoluteString)
                    .font(.footnote).foregroundStyle(.secondary)
            }
            #endif
        }
        .navigationTitle("Settings")
    }
}
