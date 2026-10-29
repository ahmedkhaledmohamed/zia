import SwiftUI

/// Interactive grocery checklist view for shopping (Step 43)
struct GroceryChecklistView: View {
    @StateObject private var sessionClient = GrocerySessionClient()
    @State private var updatingItems: Set<String> = []
    @State private var session: GrocerySession?
    @State private var showCompletionSheet = false
    @State private var showAbandonAlert = false
    @State private var pantryItemsAdded: [String] = []
    @State private var errorMessage: String?
    @Environment(\.dismiss) private var dismiss

    let initialItems: [GrocerySessionItem]
    let artifactId: Int?
    let usePantry: Bool
    let onComplete: () -> Void

    init(items: [GrocerySessionItem], artifactId: Int? = nil, usePantry: Bool = false, onComplete: @escaping () -> Void = {}) {
        self.initialItems = items
        self.artifactId = artifactId
        self.usePantry = usePantry
        self.onComplete = onComplete
    }

    var body: some View {
        VStack(spacing: 0) {
            // Progress header
            if let session = session {
                progressHeader(session)
            }

            // Error banner
            if let error = errorMessage {
                HStack {
                    Image(systemName: "exclamationmark.triangle.fill")
                        .foregroundColor(DS.Colors.error)
                    Text(error)
                        .font(DS.Typography.caption.font)
                        .foregroundColor(DS.Colors.error)
                    Spacer()
                    Button {
                        errorMessage = nil
                    } label: {
                        Image(systemName: "xmark")
                            .foregroundColor(DS.Colors.textSecondary)
                    }
                }
                .padding(DS.Spacing.md)
                .background(DS.Colors.error.opacity(0.1))
            }

            // Items list grouped by aisle
            if let session = session {
                ScrollView {
                    LazyVStack(spacing: DS.Spacing.md, pinnedViews: .sectionHeaders) {
                        ForEach(sortedAisles, id: \.self) { aisle in
                            Section {
                                ForEach(session.items.filter { $0.aisle == aisle }, id: \.id) { item in
                                    GroceryItemRow(
                                        item: item,
                                        onCheck: { checked in
                                            checkItem(item, checked: checked)
                                        },
                                        onSkip: {
                                            skipItem(item)
                                        }
                                    )
                                    .disabled(updatingItems.contains(item.id))
                                }
                            } header: {
                                aisleHeader(aisle)
                            }
                        }
                    }
                    .padding(DS.Spacing.lg)
                }
            } else {
                // Loading state
                VStack(spacing: DS.Spacing.md) {
                    ProgressView()
                    Text("Starting shopping session...")
                        .font(DS.Typography.body.font)
                        .foregroundColor(DS.Colors.textSecondary)
                }
                .frame(maxHeight: .infinity)
            }

            // Bottom bar
            if session != nil {
                bottomBar
            }
        }
        .background(DS.Colors.background)
        .navigationTitle("Grocery List")
        .navigationBarTitleDisplayMode(.inline)
        .navigationBarBackButtonHidden(session != nil)
        .toolbar {
            ToolbarItem(placement: .topBarTrailing) {
                Button("Save for later") { dismiss() }
            }
            if session != nil {
                ToolbarItem(placement: .navigationBarLeading) {
                    Button("Cancel") {
                        showAbandonAlert = true
                    }
                    .foregroundColor(DS.Colors.error)
                }
            }
        }
        .alert("Cancel Shopping?", isPresented: $showAbandonAlert) {
            Button("Keep Shopping", role: .cancel) { }
            Button("Cancel Trip", role: .destructive) {
                abandonAndExit()
            }
        } message: {
            Text("Your progress won't be saved and items won't be added to your pantry.")
        }
        .sheet(isPresented: $showCompletionSheet) {
            GroceryCompletionSheet(
                itemsChecked: session?.itemsChecked ?? 0,
                itemsTotal: session?.itemsTotal ?? 0,
                pantryItemsAdded: pantryItemsAdded,
                onDone: {
                    dismiss()
                    onComplete()
                }
            )
        }
        .task {
            Analytics.capture("grocery_session_started", properties: ["items_total": initialItems.count])
            await startSession()
        }
    }

    // MARK: - Progress Header

    private func progressHeader(_ session: GrocerySession) -> some View {
        VStack(spacing: DS.Spacing.sm) {
            // Progress bar
            GeometryReader { geometry in
                ZStack(alignment: .leading) {
                    Rectangle()
                        .fill(DS.Colors.border)
                        .frame(height: 6)
                        .cornerRadius(3)

                    Rectangle()
                        .fill(DS.Colors.success)
                        .frame(width: geometry.size.width * CGFloat(session.progressPercent / 100), height: 6)
                        .cornerRadius(3)
                        .animation(.easeInOut(duration: 0.3), value: session.progressPercent)
                }
            }
            .frame(height: 6)

            // Stats row
            HStack {
                Label("\(session.itemsChecked)/\(session.itemsTotal) items", systemImage: "checkmark.circle")
                    .font(DS.Typography.caption.font)
                    .foregroundColor(DS.Colors.textSecondary)

                Spacer()

                Text("\(Int(session.progressPercent))% complete")
                    .font(DS.Typography.caption.font)
                    .foregroundColor(session.progressPercent >= 100 ? DS.Colors.success : DS.Colors.textSecondary)
            }
        }
        .padding(DS.Spacing.lg)
        .background(DS.Colors.surface)
    }

    // MARK: - Aisle Header

    private func aisleHeader(_ aisle: String) -> some View {
        HStack {
            Image(systemName: aisleIcon(aisle))
                .foregroundColor(DS.Colors.featureMeals)
            Text(aisle)
                .font(DS.Typography.labelLarge)
                .foregroundColor(DS.Colors.textPrimary)
            Spacer()
        }
        .padding(.vertical, DS.Spacing.sm)
        .padding(.horizontal, DS.Spacing.md)
        .background(DS.Colors.background)
    }

    private var sortedAisles: [String] {
        guard let session = session else { return [] }
        let aisles = Set(session.items.map { $0.aisle })
        return aisles.sorted { aisleSortOrder($0) < aisleSortOrder($1) }
    }

    private func aisleSortOrder(_ aisle: String) -> Int {
        let order = ["Produce", "Dairy", "Meat", "Protein", "Bakery", "Frozen", "Pantry", "Dry Goods", "Beverages", "Snacks", "Other"]
        return order.firstIndex(where: { aisle.lowercased().contains($0.lowercased()) }) ?? 999
    }

    private func aisleIcon(_ aisle: String) -> String {
        switch aisle.lowercased() {
        case let a where a.contains("produce"): return "leaf.fill"
        case let a where a.contains("dairy"): return "cup.and.saucer.fill"
        case let a where a.contains("meat") || a.contains("protein"): return "fork.knife"
        case let a where a.contains("bakery"): return "birthday.cake.fill"
        case let a where a.contains("frozen"): return "snowflake"
        case let a where a.contains("pantry") || a.contains("dry"): return "shippingbox.fill"
        case let a where a.contains("beverage"): return "waterbottle.fill"
        case let a where a.contains("snack"): return "popcorn.fill"
        default: return "cart.fill"
        }
    }

    // MARK: - Bottom Bar

    private var bottomBar: some View {
        VStack(spacing: 0) {
            Divider()

            HStack(spacing: DS.Spacing.md) {
                if let session = session {
                    if session.itemsChecked == session.itemsTotal && session.itemsTotal > 0 {
                        // All done!
                        DSButton("All Done!", icon: "checkmark.circle.fill", style: .primary) {
                            completeSession()
                        }
                    } else {
                        // Show remaining count
                        VStack(alignment: .leading, spacing: 2) {
                            Text("\(session.itemsTotal - session.itemsChecked) items left")
                                .font(DS.Typography.labelLarge)
                                .foregroundColor(DS.Colors.textPrimary)
                            Text("Tap items to check them off")
                                .font(DS.Typography.caption.font)
                                .foregroundColor(DS.Colors.textSecondary)
                        }

                        Spacer()

                        DSButton("Finish Early", style: .secondary) {
                            completeSession()
                        }
                    }
                }
            }
            .padding(DS.Spacing.lg)
        }
        .background(DS.Colors.surface)
    }

    // MARK: - Actions

    private func startSession() async {
        do {
            session = try await sessionClient.startSession(
                items: initialItems,
                artifactId: artifactId,
                autoAddToPantry: true,
                usePantry: usePantry
            )
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    private func checkItem(_ item: GrocerySessionItem, checked: Bool) {
        updateItem(item, checked: checked)
    }

    private func skipItem(_ item: GrocerySessionItem) {
        updateItem(item, checked: nil)
    }

    private func updateItem(_ item: GrocerySessionItem, checked: Bool?) {
        guard let sessionId = session?.id, !updatingItems.contains(item.id),
              let index = session?.items.firstIndex(where: { $0.id == item.id }) else { return }
        let previous = session?.items[index]
        updatingItems.insert(item.id)
        session?.items[index].checked = checked ?? false
        session?.items[index].skipped = checked == nil
        recountItems()
        Task {
            defer { updatingItems.remove(item.id) }
            do {
                if let checked {
                    try await sessionClient.checkItem(sessionId: sessionId, itemName: item.name,
                                                      unit: item.unit, checked: checked)
                } else {
                    try await sessionClient.skipItem(sessionId: sessionId, itemName: item.name, unit: item.unit)
                }
            } catch {
                if let previous,
                   let current = session?.items.firstIndex(where: { $0.id == item.id }) {
                    session?.items[current] = previous
                    recountItems()
                }
                errorMessage = "Failed to update item. Please try again."
            }
        }
    }

    private func recountItems() {
        let count = session?.items.filter { $0.checked }.count ?? 0
        session?.itemsChecked = count
    }

    private func completeSession() {
        guard let sessionId = session?.id else { return }

        Task {
            do {
                pantryItemsAdded = try await sessionClient.completeSession(sessionId: sessionId)
                let checked = session?.items.filter { $0.checked }.count ?? 0
                Analytics.capture("grocery_session_completed", properties: ["items_checked": checked])
                showCompletionSheet = true

                // Track for App Store review prompt
                ReviewManager.shared.recordGroceryTripCompleted()
            } catch {
                errorMessage = "Failed to complete session"
            }
        }
    }

    private func abandonAndExit() {
        guard let sessionId = session?.id else {
            dismiss()
            return
        }

        Task {
            try? await sessionClient.abandonSession(sessionId: sessionId)
            dismiss()
        }
    }
}

// MARK: - Grocery Item Row

struct GroceryItemRow: View {
    let item: GrocerySessionItem
    let onCheck: (Bool) -> Void
    let onSkip: () -> Void

    var body: some View {
        HStack(spacing: DS.Spacing.md) {
            // Checkbox
            Button {
                onCheck(!item.checked)
            } label: {
                Image(systemName: item.checked ? "checkmark.circle.fill" : "circle")
                    .font(.system(size: 24))
                    .foregroundColor(item.checked ? DS.Colors.success : DS.Colors.border)
            }
            .disabled(item.skipped)

            // Item info
            VStack(alignment: .leading, spacing: 2) {
                Text(item.name)
                    .font(DS.Typography.bodyMedium)
                    .foregroundColor(itemTextColor)
                    .strikethrough(item.checked || item.skipped)

                if item.quantity != 1 || !item.unit.isEmpty {
                    Text(quantityText)
                        .font(DS.Typography.caption.font)
                        .foregroundColor(DS.Colors.textTertiary)
                }
            }

            Spacer()

            // Skip button (if not checked)
            if !item.checked && !item.skipped {
                Button {
                    onSkip()
                } label: {
                    Text("Skip")
                        .font(DS.Typography.labelSmall)
                        .foregroundColor(DS.Colors.textTertiary)
                }
            }

            // Skipped indicator
            if item.skipped {
                Text("Skipped")
                    .font(DS.Typography.labelSmall)
                    .foregroundColor(DS.Colors.textTertiary)
                    .italic()
            }
        }
        .padding(DS.Spacing.md)
        .background(rowBackground)
        .cornerRadius(DS.Radius.md)
        .contentShape(Rectangle())
        .onTapGesture {
            if !item.skipped {
                onCheck(!item.checked)
            }
        }
    }

    private var itemTextColor: Color {
        if item.skipped { return DS.Colors.textTertiary }
        if item.checked { return DS.Colors.success }
        return DS.Colors.textPrimary
    }

    private var rowBackground: Color {
        if item.checked { return DS.Colors.success.opacity(0.05) }
        if item.skipped { return DS.Colors.background }
        return DS.Colors.surface
    }

    private var quantityText: String {
        guard let quantity = item.quantity else { return "Check quantity" }
        let number = quantity.formatted(.number.precision(.fractionLength(0...3)))
        return item.unit.isEmpty ? "x\(number)" : "\(number) \(item.unit)"
    }
}

// MARK: - Completion Sheet

struct GroceryCompletionSheet: View {
    let itemsChecked: Int
    let itemsTotal: Int
    let pantryItemsAdded: [String]
    let onDone: () -> Void

    var body: some View {
        VStack(spacing: DS.Spacing.xl) {
            // Header
            VStack(spacing: DS.Spacing.md) {
                Image(systemName: "cart.circle.fill")
                    .font(.system(size: 60))
                    .foregroundColor(DS.Colors.success)

                Text("Shopping Complete!")
                    .font(DS.Typography.title.font)

                Text("\(itemsChecked) of \(itemsTotal) items checked off")
                    .font(DS.Typography.body.font)
                    .foregroundColor(DS.Colors.textSecondary)
            }
            .padding(.top, DS.Spacing.xl)

            // Pantry sync info
            if !pantryItemsAdded.isEmpty {
                VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                    HStack {
                        Image(systemName: "checkmark.seal.fill")
                            .foregroundColor(DS.Colors.success)
                        Text("Added to your pantry:")
                            .font(DS.Typography.labelLarge)
                    }

                    Text(pantryItemsAdded.prefix(5).joined(separator: ", "))
                        .font(DS.Typography.body.font)
                        .foregroundColor(DS.Colors.textSecondary)

                    if pantryItemsAdded.count > 5 {
                        Text("+ \(pantryItemsAdded.count - 5) more items")
                            .font(DS.Typography.caption.font)
                            .foregroundColor(DS.Colors.textTertiary)
                    }
                }
                .padding(DS.Spacing.md)
                .frame(maxWidth: .infinity, alignment: .leading)
                .background(DS.Colors.success.opacity(0.1))
                .cornerRadius(DS.Radius.md)
                .padding(.horizontal, DS.Spacing.lg)
            }

            Spacer()

            // Done button
            DSButton("Done", icon: "checkmark", style: .primary) {
                onDone()
            }
            .padding(.horizontal, DS.Spacing.lg)
            .padding(.bottom, DS.Spacing.xl)
        }
        .presentationDetents([.medium])
    }
}

// MARK: - Previews

#Preview {
    NavigationStack {
        GroceryChecklistView(
            items: [
                GrocerySessionItem(name: "Apples", aisle: "Produce", quantity: 6),
                GrocerySessionItem(name: "Bananas", aisle: "Produce", quantity: 1, unit: "bunch"),
                GrocerySessionItem(name: "Milk", aisle: "Dairy", quantity: 1, unit: "gallon"),
                GrocerySessionItem(name: "Eggs", aisle: "Dairy", quantity: 1, unit: "dozen"),
                GrocerySessionItem(name: "Bread", aisle: "Bakery", quantity: 1, unit: "loaf"),
                GrocerySessionItem(name: "Chicken", aisle: "Meat", quantity: 2, unit: "lbs"),
            ],
            artifactId: nil
        )
    }
}
