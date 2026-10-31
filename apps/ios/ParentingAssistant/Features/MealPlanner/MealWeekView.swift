import SwiftUI

struct MealWeekPage: View {
    enum Page { case today, week, shop }
    let page: Page
    let openWeek: () -> Void
    let openShop: () -> Void
    let createPlan: () -> Void
    let openBedtime: () -> Void
    let openChores: () -> Void
    @EnvironmentObject private var model: MealWeekClient
    @State private var usePantry = false
    @State private var shopping = false

    var body: some View {
        NavigationStack {
            List {
                if model.loading { ProgressView("Loading saved dinners…") }
                if let error = model.error {
                    Section {
                        Text(error).foregroundStyle(.red)
                        Button("Reload") { Task { await model.refresh() } }.disabled(model.working)
                        if model.conflict, model.source != nil {
                            Button("Review selected dates") { model.panel = "assign"; model.error = nil }
                        }
                    }
                }
                if !model.loading {
                    switch page {
                    case .today: todayContent
                    case .week: weekContent
                    case .shop: shopContent
                    }
                }
            }
            .navigationTitle(page == .today ? "Today" : page == .week ? "Week" : "Shop")
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button("Refresh", systemImage: "arrow.clockwise") { Task { await model.refresh() } }
                        .disabled(model.loading || model.working)
                }
            }
            .refreshable { await model.refresh() }
            .onChange(of: shopping) { _, showing in if !showing { Task { await model.refresh() } } }
            .navigationDestination(isPresented: $shopping) {
                if let trip = model.activeTrip {
                    GroceryChecklistView(items: trip.items, artifactId: trip.artifactId) { Task { await model.refresh() } }
                } else if let week = model.week, let plan = week.artifact.structuredMealPlan {
                    GroceryChecklistView(items: plan.groceryList.sessionItems, artifactId: week.artifact.id,
                        usePantry: usePantry) { Task { await model.refresh() } }
                }
            }
        }
    }

    @ViewBuilder private var todayContent: some View {
        Section("Family tools") {
            Button(action: createPlan) {
                Label("Create a meal plan", systemImage: "fork.knife")
            }
            Button(action: openBedtime) {
                Label("Plan a bedtime routine", systemImage: "moon.stars")
            }
            Button(action: openChores) {
                Label("Plan chores", systemImage: "checklist")
            }
        }
        Section(MealWeekCalendar.label(model.today)) {
            if let snapshot = model.current, let dinner = snapshot.meal(on: model.today) {
                Text(model.error == nil ? "Tonight’s dinner" : "Last loaded dinner").foregroundStyle(.secondary)
                Text(dinner.title).font(.title2.bold())
                Text("\(dinner.servings) servings").foregroundStyle(.secondary)
                NavigationLink("View recipe") { WeekRecipeView(meal: dinner) }
                Button("Change dinner") { Task { await model.changeDinner(model.today, in: snapshot) } }
                    .disabled(model.error != nil || model.pending != nil)
                Button("Open week", action: openWeek)
            } else if model.error == nil {
                Text("No dinner assigned to today")
                Text("Choose a saved plan, then review its dates.").foregroundStyle(.secondary)
                Button("Choose a saved plan") { Task { await model.chooseSource() } }
            }
        }
    }

    @ViewBuilder private var weekContent: some View {
        let start = model.week?.startsOn ?? model.selectedStart ?? model.today
        Section {
            HStack {
                Button("Previous period", systemImage: "chevron.left") {
                    Task { await model.showPeriod(MealWeekCalendar.adding(-7, to: start)) }
                }.labelStyle(.iconOnly)
                Spacer()
                Text("\(MealWeekCalendar.label(start)) – \(MealWeekCalendar.label((MealWeekCalendar.adding(6, to: start) ?? start)))")
                    .font(.headline).multilineTextAlignment(.center)
                Spacer()
                Button("Next period", systemImage: "chevron.right") {
                    Task { await model.showPeriod(MealWeekCalendar.adding(7, to: start)) }
                }.labelStyle(.iconOnly)
            }
            DatePicker("View dates", selection: Binding(get: { MealWeekCalendar.date(start) ?? Date() }, set: { date in
                Task { await model.showPeriod(MealWeekCalendar.string(date)) }
            }), displayedComponents: .date)
            .environment(\.timeZone, TimeZone.gmt)
            Button("Back to current period") { Task { await model.showPeriod(nil) } }
            Text("Dates use \(model.week?.timezone ?? model.timezone)").font(.caption).foregroundStyle(.secondary)
        }.disabled(model.working || model.pending != nil || model.error != nil)
        if let snapshot = model.week {
            Section("Dinners") {
                ForEach(snapshot.mealDates.sorted { $0.date < $1.date }, id: \.date) { mapping in
                    if let meal = snapshot.meal(on: mapping.date) {
                        HStack(alignment: .top) {
                            VStack(alignment: .leading, spacing: 5) {
                                Text(MealWeekCalendar.label(mapping.date)).font(.caption).foregroundStyle(.secondary)
                                NavigationLink { WeekRecipeView(meal: meal) } label: { Text(meal.title).font(.headline) }
                                Text("\(meal.servings) servings").font(.subheadline).foregroundStyle(.secondary)
                            }
                            Spacer()
                            Menu {
                                Button("Change dinner") { Task { await model.changeDinner(mapping.date, in: snapshot) } }
                                Button("Move dinner") {
                                    model.editDate = mapping.date; model.editingWeek = snapshot; model.panel = "move"
                                }
                            } label: { Image(systemName: "ellipsis").padding(10) }
                            .accessibilityLabel("Actions for \(meal.title) on \(MealWeekCalendar.label(mapping.date))")
                            .disabled(model.working || model.error != nil || model.pending != nil)
                        }.padding(.vertical, 5)
                    }
                }
            }
            Section {
                Button("Review shopping", action: openShop)
                Button("Repeat for the next seven days") { model.beginAssignment(snapshot.artifact, repeating: true) }
                if let previous = snapshot.previousArtifactId {
                    Button("Undo last change") { Task {
                        await model.previewEdit(["operation": AnyCodable("restore"),
                            "restore_artifact_id": AnyCodable(previous)], in: snapshot)
                    } }
                }
            }.disabled(model.working || model.pending != nil || model.error != nil)
        } else if model.error == nil {
            Section { Text("No dinners saved for these dates") }
        }
        Section {
            if model.source != nil {
                Button("Continue choosing dates") { model.panel = "assign" }
            }
            Button("Choose a saved plan") { Task { await model.chooseSource() } }
            Button("Create a meal plan", action: createPlan)
        }.disabled(model.working || model.pending != nil || model.error != nil)
        Section { DinnerReminderSettings() }
    }

    @ViewBuilder private var shopContent: some View {
        if let trip = model.activeTrip {
            Section("Shopping in progress") {
                Text("\(trip.itemsChecked) of \(trip.itemsTotal) items checked")
                if trip.artifactId != model.week?.artifact.id {
                    Text("This trip keeps its original saved list. New dinner changes have not replaced its items or checks.")
                        .foregroundStyle(.secondary)
                }
                Button("Resume shopping") { shopping = true }.disabled(model.error != nil)
            }
        } else if let snapshot = model.week, let plan = snapshot.artifact.structuredMealPlan {
            Section("Shopping for \(MealWeekCalendar.label(snapshot.startsOn))") {
                Text("Review quantities before shopping. Unknown quantities remain marked for checking.")
                    .foregroundStyle(.secondary)
                ForEach(Array(plan.groceries.enumerated()), id: \.offset) { _, item in
                    Text(amount(item.quantity, unit: item.unit) + " " + item.name)
                }
                Toggle("Subtract pantry items when starting", isOn: $usePantry)
                Button("Start shopping") { shopping = true }.disabled(model.error != nil)
            }
        } else if model.error == nil {
            Section {
                Text("Assign dinner dates before starting a shopping list.")
                Button("Open week", action: openWeek)
            }
        }
    }
}

private func amount(_ value: Double?, unit: String) -> String {
    [value.map { $0.formatted(.number.precision(.fractionLength(0...3))) } ?? "Check quantity:", unit]
        .filter { !$0.isEmpty }.joined(separator: " ")
}

struct WeekRecipeView: View {
    let meal: StructuredMeal
    var body: some View {
        List {
            Section {
                Text(meal.title).font(.title2.bold())
                Text("\(meal.servings) servings")
            }
            Section("Ingredients") {
                ForEach(Array(meal.ingredients.enumerated()), id: \.offset) { _, ingredient in
                    Text(amount(ingredient.quantity, unit: ingredient.unit) + " " + ingredient.name)
                }
            }
            Section("Method") {
                ForEach(Array(meal.instructions.enumerated()), id: \.offset) { index, step in
                    Text("\(index + 1). \(step)")
                }
            }
            Section {
                Text("Source and kitchen review status unavailable. Check household ingredients and product labels.")
                    .font(.caption).foregroundStyle(.secondary)
            }
        }.navigationTitle("Recipe").navigationBarTitleDisplayMode(.inline)
    }
}

struct MealWeekChangeView: View {
    @EnvironmentObject private var model: MealWeekClient
    var body: some View {
        NavigationStack {
            List {
                if let error = model.error, model.pending == nil { Text(error).foregroundStyle(.red) }
                if model.working { ProgressView("Working…") }
                if let pending = model.pending { preview(pending) } else {
                    switch model.panel {
                    case "sources": sources
                    case "assign": assignments
                    case "replace": replacements
                    case "move": move
                    default: EmptyView()
                    }
                }
            }
            .safeAreaInset(edge: .bottom) {
                if let change = model.pending {
                    VStack(alignment: .leading, spacing: 12) {
                        if let error = model.error {
                            Text(error).font(.callout).foregroundStyle(.red)
                        } else if change.attempted {
                            Text("Save isn't confirmed yet. Retry this same change to recover its result.")
                                .font(.callout).foregroundStyle(.secondary)
                        }
                        Button(change.attempted ? "Retry same save" : "Save reviewed changes") { Task { await model.save() } }
                            .buttonStyle(.borderedProminent)
                            .frame(maxWidth: .infinity)
                            .disabled(model.loading || model.working || (change.overlappingWeek != nil && !model.overlapAcknowledged && !change.attempted))
                    }
                    .padding()
                    .frame(maxWidth: .infinity)
                    .background(.regularMaterial)
                }
            }
            .navigationTitle(model.pending == nil ? "Plan dinners" : "Review dinner changes")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                if model.pending?.attempted != true {
                    ToolbarItem(placement: .cancellationAction) {
                        Button("Cancel") { model.dismissPanel() }.disabled(model.working)
                    }
                }
            }
            .interactiveDismissDisabled(model.working || model.pending?.attempted == true)
        }
    }

    @ViewBuilder private var sources: some View {
        Section("Recent complete meal plans") {
            if model.sources.isEmpty && !model.working { Text("No complete saved plans found. Create one from Week.") }
            ForEach(model.sources) { source in
                Button(source.title) { model.beginAssignment(source) }
            }
            Button("Reload saved plans") { Task { await model.chooseSource() } }
        }.disabled(model.working)
    }

    @ViewBuilder private var assignments: some View {
        if let source = model.source, let plan = source.structuredMealPlan {
            Section(source.title) {
                DatePicker("Period starts", selection: Binding(get: { (MealWeekCalendar.date(model.assignmentStart) ?? Date()) },
                    set: { model.changeStart(MealWeekCalendar.string($0)) }), displayedComponents: .date)
                    .environment(\.timeZone, TimeZone.gmt)
                TextField("Household timezone", text: $model.assignmentTimezone).textInputAutocapitalization(.never).autocorrectionDisabled()
                Text("Choose up to seven dinners. Each date can have one dinner.").font(.caption).foregroundStyle(.secondary)
                ForEach(plan.meals, id: \.day) { meal in
                    Picker(meal.title, selection: Binding(get: { model.dates[meal.day] ?? "" }, set: { value in
                        model.dates[meal.day] = value.isEmpty ? nil : value
                    })) {
                        Text("Not this period").tag("")
                        ForEach(0..<7, id: \.self) { offset in
                            let date = (MealWeekCalendar.adding(offset, to: model.assignmentStart) ?? model.assignmentStart)
                            Text(MealWeekCalendar.label(date)).tag(date)
                                .disabled(model.dates.contains { $0.key != meal.day && $0.value == date })
                        }
                    }
                }
                Button("Preview dates and shopping changes") { Task { await model.previewAssignment() } }
                    .disabled(!(1...7).contains(model.dates.count) || Set(model.dates.values).count != model.dates.count)
            }.disabled(model.working)
        }
    }

    @ViewBuilder private var replacements: some View {
        Section("Change \(model.editDate.map(MealWeekCalendar.label) ?? "dinner")") {
            TextField("Search recipes", text: $model.query)
            Stepper("\(model.editServings) servings", value: $model.editServings, in: 1...24)
                .onChange(of: model.editServings) { _, _ in model.recipes = [] }
            Button("Search alternatives") { Task { await model.searchRecipes() } }
            ForEach(model.recipes) { recipe in
                Button(recipe.title) {
                    guard let date = model.editDate, let week = model.editingWeek else { return }
                    Task { await model.previewEdit(["operation": AnyCodable("replace"), "date": AnyCodable(date),
                        "recipe_id": AnyCodable(recipe.recipe_id), "servings": AnyCodable(model.editServings)], in: week) }
                }
            }
            if model.recipes.isEmpty && !model.working { Text("Search to load matching alternatives.").foregroundStyle(.secondary) }
        }.disabled(model.working)
    }

    @ViewBuilder private var move: some View {
        if let date = model.editDate, let snapshot = model.editingWeek {
            Section("Move \(MealWeekCalendar.label(date))") {
                Text("Choosing an occupied date swaps the two dinners.").foregroundStyle(.secondary)
                ForEach(0..<7, id: \.self) { offset in
                    let target = (MealWeekCalendar.adding(offset, to: snapshot.startsOn) ?? snapshot.startsOn)
                    if target != date {
                        Button("\(MealWeekCalendar.label(target)) · \(snapshot.meal(on: target)?.title ?? "No dinner")") {
                            Task { await model.previewEdit(["operation": AnyCodable("move"), "date": AnyCodable(date),
                                "target_date": AnyCodable(target)], in: snapshot) }
                        }
                    }
                }
            }.disabled(model.working)
        }
    }

    @ViewBuilder private func preview(_ change: PendingMealWeekChange) -> some View {
        let artifact = Artifact(id: 1, userId: 0, artifactType: .mealPlan, title: "Preview", payload: change.preview.payload, createdAt: Date())
        Section("Dinners after saving") {
            Text("Dates use \(change.preview.timezone)").font(.caption).foregroundStyle(.secondary)
            if let plan = artifact.structuredMealPlan {
                ForEach(plan.meals, id: \.day) { meal in
                    NavigationLink {
                        WeekRecipeView(meal: meal)
                    } label: {
                        VStack(alignment: .leading) {
                            Text(MealWeekCalendar.label((MealWeekCalendar.adding(meal.day - 1, to: change.preview.startsOn) ?? change.preview.startsOn)))
                                .font(.caption).foregroundStyle(.secondary)
                            Text(meal.title)
                            Text("\(meal.servings) servings").font(.caption)
                        }
                    }
                }
                let afterDates = Set(plan.meals.compactMap { MealWeekCalendar.adding($0.day - 1, to: change.preview.startsOn) })
                ForEach(change.previousWeek?.mealDates.filter { !afterDates.contains($0.date) } ?? [], id: \.date) { removed in
                    Text("Removed: \(MealWeekCalendar.label(removed.date))").foregroundStyle(.secondary)
                }
            }
        }
        Section("Shopping changes") {
            if change.preview.shoppingChanges.isEmpty { Text("No quantity changes") }
            ForEach(Array(change.preview.shoppingChanges.enumerated()), id: \.offset) { _, item in
                Text("\(item.name): \(item.wasPresent ? amount(item.before, unit: item.unit) : "Not on list") → \(item.isPresent ? amount(item.after, unit: item.unit) : "Removed")")
            }
            Text("Existing shopping trips keep their original lists and checked items.").font(.caption).foregroundStyle(.secondary)
        }
        if let overlap = change.overlappingWeek {
            Section {
                Text("These dates overlap the saved period starting \(MealWeekCalendar.label(overlap.startsOn)). For overlapping dates, the period that starts later is shown as current.")
                Toggle("I reviewed the overlapping dates", isOn: $model.overlapAcknowledged)
                    .disabled(change.attempted)
            }
        }
    }
}

struct DinnerReminderSettings: View {
    @EnvironmentObject private var notifications: NotificationManager
    @AppStorage("dinnerReminderEnabled") private var enabled = false
    @AppStorage("dinnerReminderHour") private var hour = 16
    @AppStorage("dinnerReminderMinute") private var minute = 30
    @State private var time = Date()
    @State private var status: String?

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            Toggle("Assigned dinner reminders", isOn: $enabled)
                .onChange(of: enabled) { _, value in
                    Task {
                        guard value else { notifications.cancelDinnerReminder(); status = nil; return }
                        let allowed = await notifications.requestAuthorizationIfNeeded()
                        guard allowed, enabled else {
                            enabled = false; status = "Enable notifications in Settings to receive reminders."; return
                        }
                        let count = await notifications.scheduleDinnerReminder(hour: hour, minute: minute)
                        if enabled { status = count == 0 ? "Assign upcoming dinners to dates in Week to receive reminders." : "Reminders follow your assigned dinner dates." }
                    }
                }
            if enabled {
                DatePicker("Reminder time", selection: $time, displayedComponents: .hourAndMinute)
                    .onChange(of: time) { _, value in
                        hour = Calendar.current.component(.hour, from: value)
                        minute = Calendar.current.component(.minute, from: value)
                        Task { await notifications.scheduleDinnerReminder(hour: hour, minute: minute) }
                    }
            }
            Text("Scheduled on this device for dinners assigned in Week, using the household timezone. Dates without a dinner get no reminder.")
                .font(.caption).foregroundStyle(.secondary)
            if let status { Text(status).font(.caption).foregroundStyle(.secondary) }
        }.onAppear {
            time = Calendar.current.date(bySettingHour: hour, minute: minute, second: 0, of: Date()) ?? Date()
        }
    }
}
