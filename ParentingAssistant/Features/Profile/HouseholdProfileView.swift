import SwiftUI

/// View for managing household profile (kids, diet, schedule)
struct HouseholdProfileView: View {
    @StateObject private var profileClient = ProfileClient()
    @State private var household = HouseholdProfile()
    @State private var isLoading = false
    @State private var isSaving = false
    @State private var errorMessage: String?
    @State private var successMessage: String?
    @State private var showAddKid = false

    var body: some View {
        ZStack {
            ScrollView {
                VStack(spacing: DS.Spacing.lg) {
                    // Kids Section
                    VStack(alignment: .leading, spacing: DS.Spacing.md) {
                        HStack {
                            Text("Children")
                                .font(DS.Typography.titleMedium)
                                .foregroundColor(DS.Colors.textPrimary)
                            Spacer()
                            Button(action: { showAddKid = true }) {
                                Image(systemName: "plus.circle.fill")
                                    .foregroundColor(DS.Colors.primary)
                                    .font(.system(size: 24))
                            }
                        }

                        if household.kids.isEmpty {
                            Text("No children added yet")
                                .font(DS.Typography.bodyMedium)
                                .foregroundColor(DS.Colors.textTertiary)
                                .italic()
                                .padding(.vertical, DS.Spacing.md)
                        } else {
                            ForEach(household.kids) { kid in
                                KidCard(kid: kid) {
                                    removeKid(kid)
                                }
                            }
                        }
                    }
                    .padding(DS.Spacing.md)
                    .background(DS.Colors.surface)
                    .cornerRadius(DS.Radius.md)

                    // Adults Section
                    VStack(alignment: .leading, spacing: DS.Spacing.md) {
                        Text("Adults")
                            .font(DS.Typography.titleMedium)
                            .foregroundColor(DS.Colors.textPrimary)

                        Text("\(household.adults.count) adult(s)")
                            .font(DS.Typography.bodyMedium)
                            .foregroundColor(DS.Colors.textSecondary)
                    }
                    .padding(DS.Spacing.md)
                    .background(DS.Colors.surface)
                    .cornerRadius(DS.Radius.md)

                    // Notes Section
                    VStack(alignment: .leading, spacing: DS.Spacing.md) {
                        Text("Household Notes")
                            .font(DS.Typography.titleMedium)
                            .foregroundColor(DS.Colors.textPrimary)

                        TextField("Any additional notes...", text: Binding(
                            get: { household.notes ?? "" },
                            set: { household.notes = $0.isEmpty ? nil : $0 }
                        ), axis: .vertical)
                            .font(DS.Typography.bodyMedium)
                            .padding(DS.Spacing.md)
                            .background(DS.Colors.background)
                            .cornerRadius(DS.Radius.sm)
                            .lineLimit(3...6)
                    }
                    .padding(DS.Spacing.md)
                    .background(DS.Colors.surface)
                    .cornerRadius(DS.Radius.md)

                    // Save Button
                    Button(action: saveProfile) {
                        HStack {
                            if isSaving {
                                ProgressView()
                                    .progressViewStyle(CircularProgressViewStyle(tint: .white))
                                    .scaleEffect(0.8)
                            }
                            Text(isSaving ? "Saving..." : "Save Profile")
                                .font(DS.Typography.labelLarge)
                                .fontWeight(.semibold)
                        }
                        .frame(maxWidth: .infinity)
                        .padding(DS.Spacing.md)
                        .background(DS.Colors.primary)
                        .foregroundColor(.white)
                        .cornerRadius(DS.Radius.md)
                    }
                    .disabled(isSaving)
                }
                .padding(DS.Spacing.md)
            }
            .background(DS.Colors.background)

            // Success message overlay
            if let success = successMessage {
                VStack {
                    Spacer()
                    HStack {
                        Image(systemName: "checkmark.circle.fill")
                            .foregroundColor(.green)
                        Text(success)
                            .font(DS.Typography.bodyMedium)
                            .foregroundColor(.green)
                        Spacer()
                    }
                    .padding(DS.Spacing.md)
                    .background(DS.Colors.surface)
                    .cornerRadius(DS.Radius.md)
                    .shadow(radius: 4)
                    .padding(DS.Spacing.md)
                }
            }

            // Error message overlay
            if let error = errorMessage {
                VStack {
                    Spacer()
                    HStack {
                        Image(systemName: "exclamationmark.triangle.fill")
                            .foregroundColor(.red)
                        Text(error)
                            .font(DS.Typography.bodyMedium)
                            .foregroundColor(.red)
                        Spacer()
                    }
                    .padding(DS.Spacing.md)
                    .background(DS.Colors.surface)
                    .cornerRadius(DS.Radius.md)
                    .shadow(radius: 4)
                    .padding(DS.Spacing.md)
                }
            }

            // Loading overlay
            if isLoading {
                Color.black.opacity(0.3)
                    .ignoresSafeArea()
                ProgressView("Loading profile...")
                    .padding(DS.Spacing.lg)
                    .background(DS.Colors.surface)
                    .cornerRadius(DS.Radius.md)
            }
        }
        .navigationTitle("Household Profile")
        .navigationBarTitleDisplayMode(.large)
        .sheet(isPresented: $showAddKid) {
            AddKidView { newKid in
                household.kids.append(newKid)
                showAddKid = false
            }
        }
        .onAppear {
            if household.kids.isEmpty && !isLoading {
                loadProfile()
            }
        }
    }

    private func loadProfile() {
        Task {
            await MainActor.run {
                isLoading = true
                errorMessage = nil
            }

            do {
                let profile = try await profileClient.fetchProfile()
                await MainActor.run {
                    self.household = profile.household ?? HouseholdProfile()
                    self.isLoading = false
                }
            } catch {
                await MainActor.run {
                    self.isLoading = false
                    // Log detailed error for debugging
                    print("❌ ProfileClient.fetchProfile error: \(error)")
                    print("   Error details: \(error.localizedDescription)")
                    if let nsError = error as NSError? {
                        print("   Domain: \(nsError.domain), Code: \(nsError.code)")
                        if let data = nsError.userInfo["data"] as? Data,
                           let responseText = String(data: data, encoding: .utf8) {
                            print("   Response: \(responseText)")
                        }
                    }

                    if (error as NSError).domain == "ProfileClient" && (error as NSError).code == 401 {
                        self.errorMessage = "Please sign in to view your profile."
                    } else {
                        self.errorMessage = "Failed to load profile: \(error.localizedDescription)"
                    }
                }
            }
        }
    }

    private func saveProfile() {
        Task {
            await MainActor.run {
                isSaving = true
                errorMessage = nil
                successMessage = nil
            }

            do {
                _ = try await profileClient.updateHousehold(household)
                await MainActor.run {
                    self.isSaving = false
                    self.successMessage = "Profile saved successfully!"
                    // Auto-dismiss success message after 2 seconds
                    DispatchQueue.main.asyncAfter(deadline: .now() + 2) {
                        self.successMessage = nil
                    }
                }
            } catch {
                await MainActor.run {
                    self.isSaving = false
                    if (error as NSError).domain == "ProfileClient" && (error as NSError).code == 401 {
                        self.errorMessage = "Please sign in to save your profile."
                    } else {
                        self.errorMessage = "Failed to save profile. Please try again."
                    }
                }
            }
        }
    }

    private func removeKid(_ kid: Kid) {
        household.kids.removeAll { $0.id == kid.id }
    }
}

// MARK: - Kid Card

struct KidCard: View {
    let kid: Kid
    let onDelete: () -> Void

    var body: some View {
        HStack(spacing: DS.Spacing.md) {
            // Kid info
            VStack(alignment: .leading, spacing: DS.Spacing.xs) {
                Text(kid.name)
                    .font(DS.Typography.titleSmall)
                    .foregroundColor(DS.Colors.textPrimary)

                HStack(spacing: DS.Spacing.sm) {
                    Text("\(kid.ageYears) years old")
                        .font(DS.Typography.bodyMedium)
                        .foregroundColor(DS.Colors.textSecondary)

                    if let bedtime = kid.bedtime {
                        Text("•")
                            .foregroundColor(DS.Colors.textTertiary)
                        Text("Bedtime: \(bedtime)")
                            .font(DS.Typography.bodyMedium)
                            .foregroundColor(DS.Colors.textSecondary)
                    }
                }
            }

            Spacer()

            // Delete button
            Button(action: onDelete) {
                Image(systemName: "trash")
                    .foregroundColor(.red.opacity(0.7))
                    .font(.system(size: 18))
            }
        }
        .padding(DS.Spacing.md)
        .background(DS.Colors.background)
        .cornerRadius(DS.Radius.sm)
    }
}

// MARK: - Add Kid View

struct AddKidView: View {
    @Environment(\.dismiss) var dismiss
    let onAdd: (Kid) -> Void

    @State private var name = ""
    @State private var ageYears = 3
    @State private var bedtime = "19:00"
    @State private var includeBedtime = true

    var body: some View {
        NavigationStack {
            Form {
                Section("Child Information") {
                    TextField("Name", text: $name)
                        .font(DS.Typography.bodyMedium)

                    Stepper("Age: \(ageYears) years", value: $ageYears, in: 0...18)
                        .font(DS.Typography.bodyMedium)
                }

                Section("Bedtime") {
                    Toggle("Set bedtime", isOn: $includeBedtime)
                        .font(DS.Typography.bodyMedium)

                    if includeBedtime {
                        DatePicker("Bedtime", selection: Binding(
                            get: {
                                let formatter = DateFormatter()
                                formatter.dateFormat = "HH:mm"
                                return formatter.date(from: bedtime) ?? Date()
                            },
                            set: { date in
                                let formatter = DateFormatter()
                                formatter.dateFormat = "HH:mm"
                                bedtime = formatter.string(from: date)
                            }
                        ), displayedComponents: .hourAndMinute)
                            .font(DS.Typography.bodyMedium)
                    }
                }
            }
            .navigationTitle("Add Child")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") {
                        dismiss()
                    }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button("Add") {
                        let newKid = Kid(
                            name: name,
                            ageYears: ageYears,
                            bedtime: includeBedtime ? bedtime : nil
                        )
                        onAdd(newKid)
                    }
                    .disabled(name.isEmpty)
                }
            }
        }
    }
}

// MARK: - Previews

#Preview("Household Profile - Empty") {
    NavigationStack {
        HouseholdProfileView()
    }
}

#Preview("Household Profile - With Kids") {
    NavigationStack {
        HouseholdProfileView()
    }
}

#Preview("Add Kid Sheet") {
    AddKidView { kid in
        print("Added kid: \(kid)")
    }
}
