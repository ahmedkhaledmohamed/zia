import SwiftUI

struct MealPlanCard: View {
    let text: String
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("Weekly Plan")
                .font(.headline)
            Text(text.isEmpty ? "No plan yet." : text)
                .font(.body)
                .lineLimit(nil)
        }
        .padding()
        .background(.thinMaterial, in: RoundedRectangle(cornerRadius: 16))
        .shadow(radius: 1)
    }
}
