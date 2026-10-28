import SwiftUI

// Alternative implementation with explicit navigation bar button
// Use this if toolbar continues to have issues

struct PantryViewAlternative: View {
    @StateObject private var vm = PantryVM()
    @State private var showAddItem = false
    @State private var newItemName = ""
    @State private var newItemQuantity = ""
    @State private var newItemUnit = ""
    @State private var editingItem: PantryItem?
    @State private var errorMessage: String?
    @State private var successMessage: String?

    var body: some View {
        ZStack {
            VStack(spacing: 0) {
                // Custom Navigation Bar
                HStack {
                    Text("Pantry")
                        .font(DS.Typography.largeTitle)
                        .fontWeight(.bold)

                    Spacer()

                    Button(action: { showAddItem = true }) {
                        Image(systemName: "plus")
                            .font(.system(size: 22))
                            .foregroundColor(DS.Colors.primary)
                    }
                }
                .padding(.horizontal)
                .padding(.top, 8)
                .padding(.bottom, 16)

                // Main content
                if vm.isLoading && vm.pantryItems.isEmpty {
                    // Loading state
                    VStack(spacing: DS.Spacing.lg) {
                        ProgressView()
                        Text("Loading pantry...")
                            .foregroundColor(DS.Colors.textSecondary)
                    }
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
                } else {
                    if vm.pantryItems.isEmpty {
                        emptyState
                    } else {
                        pantryList
                    }
                }
            }
        }
        .sheet(isPresented: $showAddItem) {
            addItemSheet
        }
        .sheet(item: $editingItem) { item in
            editItemSheet(item: item)
        }
        .onAppear {
            Task {
                await vm.loadPantry()
            }
        }
        .refreshable {
            await vm.loadPantry()
        }
        .alert("Error", isPresented: .constant(errorMessage != nil)) {
            Button("OK") { errorMessage = nil }
        } message: {
            Text(errorMessage ?? "")
        }
    }

    // Copy the rest of the methods from PantryView...
    // (emptyState, pantryList, addItemSheet, editItemSheet, etc.)
}

// To use this alternative in RootView:
/*
PantryViewAlternative()
    .tabItem {
        Label("Pantry", systemImage: "basket.fill")
    }
    .tag(2)
*/