import SwiftUI

enum OnboardingChoice { case mealPlan, bedtimeRoutine, chores }

struct OnboardingFlowView: View {
    @Binding var isPresented: Bool
    var onComplete: ((OnboardingChoice) -> Void)?
    var body: some View {
        NavigationStack {
            List {
                Section {
                    Text("Start with one task").font(.title2.bold())
                    Text("Add the details this task needs. You can use the other tools later.").foregroundStyle(.secondary)
                }
                NavigationLink("Plan dinners") { editor(.meals) }
                NavigationLink("Create a bedtime routine") { editor(.routines) }
                NavigationLink("Plan chores") { editor(.chores) }
            }
            .navigationTitle("Set up your household")
            .toolbar { ToolbarItem(placement: .cancellationAction) { Button("Skip") { isPresented = false } } }
        }
    }
    private func editor(_ task: HouseholdContextTask) -> some View {
        HouseholdContextEditor(task: task, onboarding: true) {
            isPresented = false
            switch task {
            case .meals, .all: onComplete?(.mealPlan)
            case .routines: onComplete?(.bedtimeRoutine)
            case .chores: onComplete?(.chores)
            }
        }
    }
}

struct HouseholdContextEditor: View {
    @StateObject private var model: HouseholdContextViewModel
    let onSaved: () -> Void
    init(task: HouseholdContextTask, onboarding: Bool = false, onSaved: @escaping () -> Void = {}) {
        _model = StateObject(wrappedValue: HouseholdContextViewModel(task: task, onboarding: onboarding))
        self.onSaved = onSaved
    }
    var body: some View {
        List {
            if model.loading { ProgressView("Loading saved details…") }
            if let notice = model.notice { Text(notice).foregroundStyle(.secondary) }
            if model.pending != nil {
                Text("These are the details in your pending save. Recover its result before making another change.")
                    .foregroundStyle(.secondary)
            }
            if let retained = model.retainedDraft {
                DisclosureGroup("Your previous unsaved entries") { HouseholdContextSummary(draft: retained) }
            }
            if let binding = Binding($model.draft) {
                HouseholdContextFields(draft: binding, task: model.task).disabled(!model.canEdit)
            }
        }
        .scrollDismissesKeyboard(.interactively)
        .toolbar {
            ToolbarItem(placement: .topBarTrailing) {
                Button("Hide keyboard", systemImage: "keyboard.chevron.compact.down", action: dismissHouseholdKeyboard)
                    .labelStyle(.iconOnly)
            }
            ToolbarItemGroup(placement: .keyboard) {
                Spacer()
                Button("Done", action: dismissHouseholdKeyboard)
            }
        }
        .navigationTitle(model.task.title)
        .navigationBarTitleDisplayMode(.inline)
        .safeAreaInset(edge: .bottom) {
            VStack(alignment: .leading, spacing: 12) {
                if let error = model.error { Text(error).font(.callout).foregroundStyle(.red) }
                if model.conflict {
                    Button("Reload latest details") { Task { await model.load(preserveDraft: true) } }
                        .buttonStyle(.borderedProminent).disabled(model.loading || model.saving)
                } else if model.draft == nil || model.needsRecoveryReset {
                    Button(model.needsRecoveryReset ? "Reload saved details and discard local retry" : "Retry loading details") {
                        Task { await model.load(discardRecovery: model.needsRecoveryReset) }
                    }.buttonStyle(.borderedProminent).disabled(model.loading || model.saving)
                } else {
                    Button(model.pending == nil ? "Save and continue" : "Retry same save") { Task { await model.save() } }
                        .buttonStyle(.borderedProminent)
                        .disabled(model.loading || model.saving
                            || (model.pending == nil && model.task.needsFood && model.draft?.exclusionsConfirmed != true))
                }
            }.padding().frame(maxWidth: .infinity).background(.regularMaterial)
        }
        .interactiveDismissDisabled(model.saving || model.pending?.attempted == true)
        .navigationBarBackButtonHidden(model.saving || model.pending?.attempted == true)
        .task { await model.load() }
        .onChange(of: model.saved) { _, saved in if saved { onSaved() } }
    }
}

private struct HouseholdContextFields: View {
    @Binding var draft: HouseholdContextDraft
    let task: HouseholdContextTask
    @State private var allergy = ""
    @State private var ingredient = ""
    @FocusState private var focusedField: String?

    var body: some View {
        Group {
        Section("Household members") {
            Stepper("Adults: \(draft.adultCount)", value: $draft.adultCount, in: 0...24)
            if !draft.keptAdultNames.isEmpty { Text("Adults kept: \(draft.keptAdultNames.joined(separator: ", "))").font(.caption).foregroundStyle(.secondary) }
            if !draft.removedAdultNames.isEmpty { Text("Adults removed on save: \(draft.removedAdultNames.joined(separator: ", "))").font(.caption).foregroundStyle(.red) }
            Text("Children and names are optional. Ages are in years; use a decimal for an infant.")
                .font(.caption).foregroundStyle(.secondary)
            ForEach($draft.children) { $child in
                VStack(alignment: .leading) {
                    TextField("Child name (optional)", text: $child.name).focused($focusedField, equals: "name-\(child.id)")
                    TextField("Age in years", text: $child.age).keyboardType(.decimalPad).focused($focusedField, equals: "age-\(child.id)")
                    Button("Remove child", role: .destructive) { let id = child.id; draft.children.removeAll { $0.id == id } }.buttonStyle(.borderless)
                }
            }
            Button("Add child") { draft.children.append(HouseholdContextChild(name: "", age: "", original: [:])) }
            VStack(alignment: .leading, spacing: 4) {
                Text("Household notes").font(.caption).foregroundStyle(.secondary)
                TextField("Optional notes", text: $draft.notes, axis: .vertical)
                    .accessibilityLabel("Household notes")
                    .accessibilityIdentifier("household-notes")
                    .focused($focusedField, equals: "notes")
            }
        }
        if task.needsFood {
            Section("Food allergies") {
                Text("Review all saved allergies, including any that were added on another device.").font(.caption).foregroundStyle(.secondary)
                ForEach(draft.allergies, id: \.self) { name in
                    HStack { Text(name); Spacer(); Button("Remove", role: .destructive) { draft.allergies.removeAll { $0 == name } }.buttonStyle(.borderless) }
                }
                TextField("Add a food allergy", text: $allergy).focused($focusedField, equals: "allergy")
                Button("Add allergy") {
                    add(allergy, to: &draft.allergies); allergy = ""; focusedField = nil; dismissHouseholdKeyboard()
                }.disabled(allergy.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            }
            Section("Other ingredients to avoid") {
                ForEach(draft.avoidIngredients, id: \.self) { name in
                    HStack { Text(name); Spacer(); Button("Remove", role: .destructive) { draft.avoidIngredients.removeAll { $0 == name } }.buttonStyle(.borderless) }
                }
                TextField("Add an ingredient to avoid", text: $ingredient).focused($focusedField, equals: "ingredient")
                Button("Add ingredient") {
                    add(ingredient, to: &draft.avoidIngredients); ingredient = ""; focusedField = nil; dismissHouseholdKeyboard()
                }.disabled(ingredient.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                if !allergy.isEmpty || !ingredient.isEmpty {
                    Text("Add or clear the new entries before confirming.").font(.caption).foregroundStyle(.secondary)
                }
                Toggle("I reviewed all allergies and ingredients to avoid, including if there are none", isOn: $draft.exclusionsConfirmed)
                    .disabled(!allergy.isEmpty || !ingredient.isEmpty)
                Text("Check recipe ingredients and product labels before preparing food.").font(.caption).foregroundStyle(.secondary)
            }
            .onChange(of: allergy) { _, _ in draft.exclusionsConfirmed = false }
            .onChange(of: ingredient) { _, _ in draft.exclusionsConfirmed = false }
        }
        if task == .all {
            Section { Toggle("Review bedtime preferences", isOn: $draft.setBedtime)
                Text("Leave this off to keep bedtime details unchanged.").font(.caption).foregroundStyle(.secondary) }
        }
        if task.needsBedtime || (task == .all && draft.setBedtime) {
            Section("Bedtime") {
                TextField("Weekday bedtime (20:00)", text: $draft.weekdayBedtime).focused($focusedField, equals: "weekday")
                TextField("Weekend bedtime (20:30)", text: $draft.weekendBedtime).focused($focusedField, equals: "weekend")
                Text("Use 24-hour times, such as 20:00. Existing wind-down and other schedule details are kept.")
                    .font(.caption).foregroundStyle(.secondary)
            }
        }
        }
    }

    private func add(_ value: String, to values: inout [String]) {
        let trimmed = value.trimmingCharacters(in: .whitespacesAndNewlines)
        if !trimmed.isEmpty && !values.contains(where: { $0.caseInsensitiveCompare(trimmed) == .orderedSame }) { values.append(trimmed) }
    }
}

private struct HouseholdContextSummary: View {
    let draft: HouseholdContextDraft
    var body: some View {
        Text("Adults: \(draft.adultCount)")
        ForEach(draft.children) { child in Text("\(child.name.isEmpty ? "Child" : child.name): \(child.age) years") }
        if draft.contextTask.needsFood {
            Text("Allergies: \(draft.allergies.isEmpty ? "None listed" : draft.allergies.joined(separator: ", "))")
            Text("Other exclusions: \(draft.avoidIngredients.isEmpty ? "None listed" : draft.avoidIngredients.joined(separator: ", "))")
        }
        if draft.contextTask.needsBedtime || (draft.contextTask == .all && draft.setBedtime) {
            Text("Weekday: \(draft.weekdayBedtime); weekend: \(draft.weekendBedtime)")
        }
        if !draft.notes.isEmpty { Text(draft.notes) }
    }
}

struct FlowLayout: Layout {
    var spacing: CGFloat = 8

    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) -> CGSize {
        let result = FlowResult(in: proposal.width ?? 0, subviews: subviews, spacing: spacing)
        return CGSize(width: proposal.width ?? 0, height: result.height)
    }

    func placeSubviews(in bounds: CGRect, proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) {
        let result = FlowResult(in: bounds.width, subviews: subviews, spacing: spacing)
        for (index, subview) in subviews.enumerated() {
            subview.place(at: CGPoint(x: bounds.minX + result.positions[index].x,
                                       y: bounds.minY + result.positions[index].y),
                          proposal: .unspecified)
        }
    }

    struct FlowResult {
        var positions: [CGPoint] = []
        var height: CGFloat = 0

        init(in width: CGFloat, subviews: Subviews, spacing: CGFloat) {
            var x: CGFloat = 0
            var y: CGFloat = 0
            var rowHeight: CGFloat = 0

            for subview in subviews {
                let size = subview.sizeThatFits(.unspecified)
                if x + size.width > width && x > 0 {
                    x = 0
                    y += rowHeight + spacing
                    rowHeight = 0
                }
                positions.append(CGPoint(x: x, y: y))
                rowHeight = max(rowHeight, size.height)
                x += size.width + spacing
            }
            height = y + rowHeight
        }
    }
}

/// Keep the feature alive while reviewing context so an existing draft is not lost.
struct HouseholdContextGate<Content: View>: View {
    let task: HouseholdContextTask
    @ViewBuilder let content: () -> Content
    @State private var ready = false
    @State private var checking = true
    @State private var review = false
    @State private var inFlight = false
    @State private var error: String?

    var body: some View {
        ZStack {
            content().disabled(!ready || checking)
            if !ready {
                VStack(spacing: 16) {
                    if checking { ProgressView("Checking household details…") } else {
                        Text(error ?? "Review your household details before starting this task.")
                        Button(error == nil ? "Review household details" : "Retry household check") {
                            if error == nil { review = true } else { Task { await check() } }
                        }.buttonStyle(.borderedProminent)
                    }
                }.padding(24).frame(maxWidth: .infinity).background(.regularMaterial)
            }
        }
        .task { await check() }
        .onReceive(NotificationCenter.default.publisher(for: UIApplication.willEnterForegroundNotification)) { _ in Task { await check() } }
        .onReceive(NotificationCenter.default.publisher(for: Notification.Name("HouseholdContextChanged"))) { _ in Task { await check() } }
        .sheet(isPresented: $review) {
            NavigationStack {
                HouseholdContextEditor(task: task) { review = false; Task { await check() } }
                    .toolbar { ToolbarItem(placement: .cancellationAction) { Button("Close") { review = false } } }
            }
        }
    }
    private func check() async {
        guard !inFlight else { return }
        inFlight = true; checking = true; error = nil
        defer { checking = false; inFlight = false }
        do {
            let profile = try await ProfileClient().fetchProfile()
            ready = profile.contextReviews?[task.rawValue] == true
            if !ready { review = true }
        } catch { ready = false; self.error = "Couldn't verify your household details. Check your connection and retry." }
    }
}

@MainActor private func dismissHouseholdKeyboard() {
    UIApplication.shared.sendAction(#selector(UIResponder.resignFirstResponder), to: nil, from: nil, for: nil)
}
