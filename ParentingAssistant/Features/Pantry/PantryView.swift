import SwiftUI

/// View for managing pantry items
struct PantryView: View {
    @StateObject private var vm = PantryVM()
    @State private var showAddItem = false
    @State private var newItemName = ""
    @State private var newItemQuantity = ""
    @State private var newItemUnit = ""
    @State private var editingItem: PantryItem?
    @State private var errorMessage: String?
    @State private var successMessage: String?

    // Common units for quick selection
    private let commonUnits = PantryItem.commonUnits

    var body: some View {
        NavigationStack {
            VStack(spacing: 0) {
                if vm.isLoading && vm.pantryItems.isEmpty {
                    // Initial loading state
                    VStack(spacing: DS.Spacing.lg) {
                        ProgressView()
                        Text("Loading pantry...")
                            .foregroundColor(DS.Colors.textSecondary)
                    }
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
                } else {
                    // Main content
                    if vm.pantryItems.isEmpty {
                        emptyState
                    } else {
                        pantryList
                    }
                }
            }
            .navigationTitle("Pantry")
            .navigationBarTitleDisplayMode(.large)
            .toolbar {
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button {
                        showAddItem = true
                    } label: {
                        Image(systemName: "plus")
                            .foregroundColor(DS.Colors.primary)
                    }
                    .buttonStyle(.plain)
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
            Analytics.capture("screen_viewed", properties: ["screen": "pantry"])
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

    // MARK: - Empty State

    private var emptyState: some View {
        VStack(spacing: DS.Spacing.xl) {
            Image(systemName: "basket")
                .font(.system(size: 60))
                .foregroundColor(DS.Colors.textTertiary)

            VStack(spacing: DS.Spacing.sm) {
                Text("Your pantry is empty")
                    .font(DS.Typography.title.font)
                    .foregroundColor(DS.Colors.textPrimary)

                Text("Add items to track what you have on hand")
                    .font(DS.Typography.body.font)
                    .foregroundColor(DS.Colors.textSecondary)
                    .multilineTextAlignment(.center)
            }

            DSButton(
                "Add First Item",
                style: .primary,
                action: { showAddItem = true }
            )
        }
        .padding(DS.Spacing.xxl)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
    }

    // MARK: - Pantry List

    private var pantryList: some View {
        List {
            ForEach(vm.pantryItems) { item in
                HStack {
                    VStack(alignment: .leading, spacing: 4) {
                        Text(item.name)
                            .font(DS.Typography.subtitle.font)
                            .foregroundColor(DS.Colors.textPrimary)

                        if let quantity = item.quantity, let unit = item.unit {
                            Text("\(Int(quantity)) \(unit)")
                                .font(DS.Typography.caption.font)
                                .foregroundColor(DS.Colors.textSecondary)
                        } else if let unit = item.unit {
                            Text(unit)
                                .font(DS.Typography.caption.font)
                                .foregroundColor(DS.Colors.textSecondary)
                        }
                    }

                    Spacer()

                    Button(action: { editingItem = item }) {
                        Image(systemName: "pencil")
                            .foregroundColor(DS.Colors.accent)
                    }
                }
                .padding(.vertical, 4)
            }
            .onDelete(perform: deleteItems)

            if vm.lastUpdated != nil {
                HStack {
                    Text("Last updated: \(vm.lastUpdated!, formatter: DateFormatter.shortDateTime)")
                        .font(DS.Typography.caption.font)
                        .foregroundColor(DS.Colors.textTertiary)
                    Spacer()
                }
                .listRowBackground(Color.clear)
            }
        }
        .listStyle(PlainListStyle())
    }

    // MARK: - Add Item Sheet

    private var addItemSheet: some View {
        NavigationView {
            VStack(spacing: DS.Spacing.lg) {
                Form {
                    Section("Item Details") {
                        TextField("Item name", text: $newItemName)
                            .textFieldStyle(.automatic)

                        HStack {
                            TextField("Quantity", text: $newItemQuantity)
                                .keyboardType(.decimalPad)
                                .frame(width: 80)

                            Picker("Unit", selection: $newItemUnit) {
                                Text("None").tag("")
                                ForEach(commonUnits, id: \.self) { unit in
                                    Text(unit).tag(unit)
                                }
                            }
                            .pickerStyle(MenuPickerStyle())
                        }
                    }
                }

                Spacer()
            }
            .navigationTitle("Add Item")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .navigationBarLeading) {
                    Button("Cancel") {
                        newItemName = ""
                        newItemQuantity = ""
                        newItemUnit = ""
                        showAddItem = false
                    }
                }
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button("Add") {
                        addNewItem()
                    }
                    .disabled(newItemName.isEmpty)
                }
            }
        }
    }

    // MARK: - Edit Item Sheet

    private func editItemSheet(item: PantryItem) -> some View {
        NavigationView {
            VStack {
                let binding = Binding<PantryItem>(
                    get: { item },
                    set: { _ in }
                )

                EditItemForm(
                    item: binding,
                    onSave: { updatedItem in
                        Task {
                            await vm.updateItem(updatedItem)
                            editingItem = nil
                        }
                    },
                    onCancel: {
                        editingItem = nil
                    }
                )
            }
        }
    }

    // MARK: - Actions

    private func addNewItem() {
        let quantity = Double(newItemQuantity)
        let item = PantryItem(
            name: newItemName,
            quantity: quantity,
            unit: newItemUnit.isEmpty ? nil : newItemUnit
        )

        Task {
            await vm.addItem(item)
            // Reset form and close sheet after item is added
            await MainActor.run {
                newItemName = ""
                newItemQuantity = ""
                newItemUnit = ""
                showAddItem = false
            }
        }
    }

    private func deleteItems(at offsets: IndexSet) {
        Task {
            await vm.deleteItems(at: offsets)
        }
    }
}

// MARK: - Edit Item Form

private struct EditItemForm: View {
    @Binding var item: PantryItem
    var onSave: (PantryItem) -> Void
    var onCancel: () -> Void

    @State private var name: String = ""
    @State private var quantity: String = ""
    @State private var unit: String = ""

    var body: some View {
        Form {
            Section("Item Details") {
                TextField("Item name", text: $name)

                HStack {
                    TextField("Quantity", text: $quantity)
                        .keyboardType(.decimalPad)
                        .frame(width: 80)

                    Picker("Unit", selection: $unit) {
                        Text("None").tag("")
                        ForEach(PantryItem.commonUnits, id: \.self) { u in
                            Text(u).tag(u)
                        }
                    }
                    .pickerStyle(MenuPickerStyle())
                }
            }
        }
        .navigationTitle("Edit Item")
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItem(placement: .navigationBarLeading) {
                Button("Cancel", action: onCancel)
            }
            ToolbarItem(placement: .navigationBarTrailing) {
                Button("Save") {
                    var updatedItem = item
                    updatedItem.name = name
                    updatedItem.quantity = Double(quantity)
                    updatedItem.unit = unit.isEmpty ? nil : unit
                    onSave(updatedItem)
                }
                .disabled(name.isEmpty)
            }
        }
        .onAppear {
            name = item.name
            quantity = item.quantity != nil ? String(Int(item.quantity!)) : ""
            unit = item.unit ?? ""
        }
    }
}

// MARK: - Date Formatter Extension

extension DateFormatter {
    static let shortDateTime: DateFormatter = {
        let formatter = DateFormatter()
        formatter.dateStyle = .short
        formatter.timeStyle = .short
        return formatter
    }()
}

// MARK: - Preview

struct PantryView_Previews: PreviewProvider {
    static var previews: some View {
        PantryView()
    }
}