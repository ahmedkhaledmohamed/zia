import SwiftUI

struct GroceryListView: View {
    let groups: [GroceryAisleGroup]

    var body: some View {
        List {
            ForEach(groups) { g in
                Section(header: Text(g.aisle.capitalized)) {
                    ForEach(g.items) { it in
                        Text(it.name.capitalized)
                    }
                }
            }
        }
        .navigationTitle("Grocery List")
    }
}
