import SwiftUI

struct AboutView: View {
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
        }
        .navigationTitle("About")
    }
}
