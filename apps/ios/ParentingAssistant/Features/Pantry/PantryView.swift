import SwiftUI

/// View for managing pantry items
struct PantryView: View {
    @StateObject private var vm = PantryVM()
    @State private var showAddItem = false
    @State private var newItemName = ""
    @State private var newItemQuantity = ""
    @State private var newItemUnit = ""
    @State private var editingItem: PantryItem?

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
                    if vm.pantryItems.isEmpty && vm.hasLoaded && vm.errorMessage == nil && !vm.isSaving {
                        emptyState
                    } else {
                        pantryList
                    }
                }
            }
            .navigationTitle("Pantry")
            .navigationBarTitleDisplayMode(.large)
            .toolbar {
                ToolbarItemGroup(placement: .navigationBarTrailing) {
                    Button {
                        Task { await vm.loadPantry() }
                    } label: {
                        Image(systemName: "arrow.clockwise")
                    }
                    .accessibilityLabel("Refresh pantry")
                    .disabled(vm.isLoading || vm.isSaving)
                    Button {
                        showAddItem = true
                    } label: {
                        Image(systemName: "plus")
                            .foregroundColor(DS.Colors.primary)
                    }
                    .buttonStyle(.plain)
                    .accessibilityLabel("Add pantry item")
                    .disabled(!vm.canEdit)
                }
            }
        }
        .sheet(isPresented: $showAddItem, onDismiss: { vm.errorMessage = nil }, content: {
            addItemSheet.interactiveDismissDisabled(vm.isSaving)
        })
        .sheet(item: $editingItem, onDismiss: { vm.errorMessage = nil }, content: { item in
            editItemSheet(item: item).interactiveDismissDisabled(vm.isSaving)
        })
        .onAppear {
            Analytics.capture("screen_viewed", properties: ["screen": "pantry"])
            Task {
                await vm.loadPantry()
            }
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
            if let error = vm.errorMessage, !showAddItem, editingItem == nil {
                Section {
                    DSErrorBannerView(message: error)
                    Button("Reload pantry") { Task { await vm.loadPantry() } }
                        .disabled(vm.isLoading || vm.isSaving)
                }
            }
            if vm.isLoading { ProgressView("Loading pantry…") }
            if vm.isSaving { ProgressView("Saving pantry…") }
            ForEach(vm.pantryItems) { item in
                HStack {
                    VStack(alignment: .leading, spacing: 4) {
                        Text(item.name)
                            .font(DS.Typography.subtitle.font)
                            .foregroundColor(DS.Colors.textPrimary)

                        if let quantity = item.quantity {
                            Text(item.unit.map { "\(quantity.formatted()) \($0)" } ?? quantity.formatted())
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
                    .accessibilityLabel("Edit \(item.name)")
                }
                .padding(.vertical, 4)
                .disabled(!vm.canEdit)
                .deleteDisabled(!vm.canEdit)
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
        .refreshable { await vm.loadPantry() }
    }

    // MARK: - Add Item Sheet

    private var addItemSheet: some View {
        NavigationView {
            VStack(spacing: DS.Spacing.lg) {
                Form {
                    if let error = vm.errorMessage { Section { DSErrorBannerView(message: error) } }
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
                    .disabled(vm.isSaving)
                }
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button(vm.isSaving ? "Adding…" : "Add") {
                        addNewItem()
                    }
                    .disabled(newItemName.isEmpty || !vm.canEdit)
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
                    isSaving: vm.isSaving,
                    errorMessage: vm.errorMessage,
                    onInvalidQuantity: { vm.errorMessage = "Enter 0 or a larger number, or leave quantity blank." },
                    onSave: { updatedItem in
                        Task {
                            if await vm.updateItem(updatedItem) { editingItem = nil }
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
        let quantity = PantryItem.parseQuantity(newItemQuantity)
        guard newItemQuantity.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty || quantity != nil else {
            vm.errorMessage = "Enter 0 or a larger number, or leave quantity blank."
            return
        }
        let item = PantryItem(
            name: newItemName,
            quantity: quantity,
            unit: newItemUnit.isEmpty ? nil : newItemUnit
        )

        Task {
            guard await vm.addItem(item) else { return }
            // Reset form only after the server accepts the item.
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
    let isSaving: Bool
    let errorMessage: String?
    let onInvalidQuantity: () -> Void
    var onSave: (PantryItem) -> Void
    var onCancel: () -> Void

    @State private var name: String = ""
    @State private var quantity: String = ""
    @State private var unit: String = ""

    var body: some View {
        Form {
            if let error = errorMessage { Section { DSErrorBannerView(message: error) } }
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
                Button("Cancel", action: onCancel).disabled(isSaving)
            }
            ToolbarItem(placement: .navigationBarTrailing) {
                Button(isSaving ? "Saving…" : "Save") {
                    let parsed = PantryItem.parseQuantity(quantity)
                    guard quantity.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty || parsed != nil else {
                        onInvalidQuantity()
                        return
                    }
                    var updatedItem = item
                    updatedItem.name = name
                    updatedItem.quantity = parsed
                    updatedItem.unit = unit.isEmpty ? nil : unit
                    onSave(updatedItem)
                }
                .disabled(name.isEmpty || isSaving)
            }
        }
        .onAppear {
            name = item.name
            quantity = item.quantity.map { String($0) } ?? ""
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