import SwiftUI

struct HouseholdProfileView: View {
    @Environment(\.dismiss) private var dismiss
    var body: some View {
        HouseholdContextEditor(task: .all) { dismiss() }
    }
}
