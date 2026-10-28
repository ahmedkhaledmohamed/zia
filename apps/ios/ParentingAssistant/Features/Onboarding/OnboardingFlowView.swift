import SwiftUI

/// Main onboarding flow coordinator
/// Guides new users through profile setup in 4 simple steps
struct OnboardingFlowView: View {
    @StateObject private var viewModel = OnboardingViewModel()
    @Binding var isPresented: Bool
    var onComplete: ((OnboardingChoice) -> Void)?

    var body: some View {
        NavigationStack {
            ZStack {
                DS.Colors.bgSurface.ignoresSafeArea()

                VStack(spacing: 0) {
                    // Progress indicator
                    OnboardingProgressBar(currentStep: viewModel.currentStep, totalSteps: 5)
                        .padding(.horizontal, DS.Spacing.lg)
                        .padding(.top, DS.Spacing.md)

                    // Step content
                    TabView(selection: $viewModel.currentStep) {
                        WelcomeStepView(viewModel: viewModel)
                            .tag(1)

                        KidsStepView(viewModel: viewModel)
                            .tag(2)

                        AllergiesStepView(viewModel: viewModel)
                            .tag(3)

                        BedtimeStepView(viewModel: viewModel)
                            .tag(4)

                        FirstPlanStepView(viewModel: viewModel) {
                            viewModel.clearPersistedState()
                            isPresented = false
                            onComplete?(.mealPlan)
                        }
                        .tag(5)
                    }
                    .tabViewStyle(.page(indexDisplayMode: .never))
                    .animation(.easeInOut(duration: 0.3), value: viewModel.currentStep)
                }
            }
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .navigationBarLeading) {
                    if viewModel.currentStep > 1 {
                        Button {
                            withAnimation {
                                viewModel.currentStep -= 1
                            }
                        } label: {
                            Image(systemName: "chevron.left")
                                .foregroundColor(DS.Colors.textPrimary)
                        }
                    }
                }

                ToolbarItem(placement: .navigationBarTrailing) {
                    Button("Skip") {
                        viewModel.clearPersistedState()
                        isPresented = false
                    }
                    .foregroundColor(DS.Colors.textSecondary)
                }
            }
            .onAppear {
                Analytics.capture("screen_viewed", properties: ["screen": "onboarding"])
            }
            .sheet(isPresented: $viewModel.showChoiceSheet) {
                OnboardingChoiceSheet(viewModel: viewModel) { choice in
                    Analytics.capture("onboarding_completed", properties: ["choice": choice == .mealPlan ? "meal_plan" : "bedtime_routine"])
                    viewModel.showChoiceSheet = false
                    isPresented = false
                    onComplete?(choice)
                }
            }
        }
    }
}

// MARK: - Progress Bar

struct OnboardingProgressBar: View {
    let currentStep: Int
    let totalSteps: Int

    var body: some View {
        HStack(spacing: DS.Spacing.xs) {
            ForEach(1...totalSteps, id: \.self) { step in
                Capsule()
                    .fill(step <= currentStep ? DS.Colors.primary : DS.Colors.border)
                    .frame(height: 4)
            }
        }
    }
}

// MARK: - Step 1: Welcome

struct WelcomeStepView: View {
    @ObservedObject var viewModel: OnboardingViewModel

    var body: some View {
        VStack(spacing: DS.Spacing.xl) {
            Spacer()

            // Icon
            Image(systemName: "figure.and.child.holdinghands")
                .font(.system(size: 80))
                .foregroundColor(DS.Colors.primary)

            VStack(spacing: DS.Spacing.md) {
                Text("Welcome to Zia")
                    .font(DS.Typography.title.font)
                    .foregroundColor(DS.Colors.textPrimary)
                    .multilineTextAlignment(.center)

                Text("Your AI-powered family assistant for meal planning, bedtime routines, and household organization - personalized for your family.")
                    .font(DS.Typography.body.font)
                    .foregroundColor(DS.Colors.textSecondary)
                    .multilineTextAlignment(.center)
                    .padding(.horizontal, DS.Spacing.lg)
            }

            Spacer()

            DSButton("Get Started", icon: "arrow.right", style: .primary) {
                Analytics.capture("onboarding_step_completed", properties: ["step": 1, "step_name": "welcome"])
                withAnimation {
                    viewModel.currentStep = 2
                }
            }
            .padding(.horizontal, DS.Spacing.lg)
            .padding(.bottom, DS.Spacing.xxl)
        }
        .padding(.horizontal, DS.Spacing.lg)
    }
}

// MARK: - Step 2: Kids & Ages

struct KidsStepView: View {
    @ObservedObject var viewModel: OnboardingViewModel
    @State private var newKidName = ""
    @State private var newKidAge = 5

    var body: some View {
        VStack(spacing: DS.Spacing.lg) {
            VStack(spacing: DS.Spacing.sm) {
                Text("Who's in your family?")
                    .font(DS.Typography.title.font)
                    .foregroundColor(DS.Colors.textPrimary)

                Text("Add your children so we can personalize meal plans and routines for their ages.")
                    .font(DS.Typography.body.font)
                    .foregroundColor(DS.Colors.textSecondary)
                    .multilineTextAlignment(.center)
            }
            .padding(.top, DS.Spacing.xl)

            // Kids list
            ScrollView {
                VStack(spacing: DS.Spacing.sm) {
                    ForEach(viewModel.kids.indices, id: \.self) { index in
                        HStack {
                            VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                                Text(viewModel.kids[index].name.isEmpty ? "Child \(index + 1)" : viewModel.kids[index].name)
                                    .font(DS.Typography.bodyLarge)
                                    .foregroundColor(DS.Colors.textPrimary)
                                Text("\(viewModel.kids[index].ageYears) years old")
                                    .font(DS.Typography.bodySmall)
                                    .foregroundColor(DS.Colors.textSecondary)
                            }
                            Spacer()
                            Button {
                                viewModel.kids.remove(at: index)
                            } label: {
                                Image(systemName: "xmark.circle.fill")
                                    .foregroundColor(DS.Colors.textTertiary)
                            }
                        }
                        .padding(DS.Spacing.md)
                        .background(DS.Colors.surface)
                        .cornerRadius(DS.Radius.md)
                    }

                    // Add kid form
                    VStack(spacing: DS.Spacing.sm) {
                        TextField("Child's name (optional)", text: $newKidName)
                            .textFieldStyle(.roundedBorder)

                        HStack {
                            Text("Age:")
                                .foregroundColor(DS.Colors.textSecondary)
                            Picker("Age", selection: $newKidAge) {
                                ForEach(0..<18) { age in
                                    Text("\(age) years").tag(age)
                                }
                            }
                            .pickerStyle(.menu)
                            Spacer()
                        }

                        DSButton("Add Child", icon: "plus", style: .secondary) {
                            let name = newKidName.isEmpty ? "Child \(viewModel.kids.count + 1)" : newKidName
                            viewModel.kids.append(Kid(name: name, ageYears: newKidAge))
                            newKidName = ""
                            newKidAge = 5
                        }
                    }
                    .padding(DS.Spacing.md)
                    .background(DS.Colors.bgSurface)
                    .cornerRadius(DS.Radius.md)
                    .overlay(
                        RoundedRectangle(cornerRadius: DS.Radius.md)
                            .stroke(DS.Colors.border, lineWidth: 1)
                    )
                }
                .padding(.horizontal, DS.Spacing.lg)
            }

            Spacer()

            DSButton("Continue", icon: "arrow.right", style: .primary) {
                Analytics.capture("onboarding_step_completed", properties: ["step": 2, "step_name": "kids"])
                withAnimation {
                    viewModel.currentStep = 3
                }
            }
            .disabled(viewModel.kids.isEmpty)
            .opacity(viewModel.kids.isEmpty ? 0.5 : 1)
            .padding(.horizontal, DS.Spacing.lg)
            .padding(.bottom, DS.Spacing.xxl)
        }
    }
}

// MARK: - Step 3: Allergies & Diet

struct AllergiesStepView: View {
    @ObservedObject var viewModel: OnboardingViewModel
    @State private var customAllergy = ""

    let commonAllergies = ["Peanuts", "Tree nuts", "Milk", "Eggs", "Wheat", "Soy", "Fish", "Shellfish"]

    var body: some View {
        VStack(spacing: DS.Spacing.lg) {
            VStack(spacing: DS.Spacing.sm) {
                Text("Any food allergies?")
                    .font(DS.Typography.title.font)
                    .foregroundColor(DS.Colors.textPrimary)

                Text("We'll make sure to avoid these ingredients in all meal suggestions.")
                    .font(DS.Typography.body.font)
                    .foregroundColor(DS.Colors.textSecondary)
                    .multilineTextAlignment(.center)
            }
            .padding(.top, DS.Spacing.xl)

            ScrollView {
                VStack(spacing: DS.Spacing.md) {
                    // Common allergies chips
                    FlowLayout(spacing: DS.Spacing.sm) {
                        ForEach(commonAllergies, id: \.self) { allergy in
                            AllergyChip(
                                title: allergy,
                                isSelected: viewModel.allergies.contains(allergy)
                            ) {
                                if viewModel.allergies.contains(allergy) {
                                    viewModel.allergies.removeAll { $0 == allergy }
                                } else {
                                    viewModel.allergies.append(allergy)
                                }
                            }
                        }
                    }
                    .padding(.horizontal, DS.Spacing.lg)

                    // Custom allergy input
                    HStack {
                        TextField("Other allergy...", text: $customAllergy)
                            .textFieldStyle(.roundedBorder)

                        Button {
                            if !customAllergy.isEmpty && !viewModel.allergies.contains(customAllergy) {
                                viewModel.allergies.append(customAllergy)
                                customAllergy = ""
                            }
                        } label: {
                            Image(systemName: "plus.circle.fill")
                                .font(.title2)
                                .foregroundColor(DS.Colors.primary)
                        }
                        .disabled(customAllergy.isEmpty)
                    }
                    .padding(.horizontal, DS.Spacing.lg)

                    // Selected allergies
                    if !viewModel.allergies.isEmpty {
                        VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                            Text("Selected:")
                                .font(DS.Typography.labelMedium)
                                .foregroundColor(DS.Colors.textSecondary)

                            FlowLayout(spacing: DS.Spacing.xs) {
                                ForEach(viewModel.allergies, id: \.self) { allergy in
                                    HStack(spacing: DS.Spacing.xxs) {
                                        Text(allergy)
                                            .font(DS.Typography.bodySmall)
                                        Image(systemName: "xmark")
                                            .font(.caption)
                                    }
                                    .padding(.horizontal, DS.Spacing.sm)
                                    .padding(.vertical, DS.Spacing.xs)
                                    .background(DS.Colors.danger.opacity(0.1))
                                    .foregroundColor(DS.Colors.danger)
                                    .cornerRadius(DS.Radius.pill)
                                    .onTapGesture {
                                        viewModel.allergies.removeAll { $0 == allergy }
                                    }
                                }
                            }
                        }
                        .padding(.horizontal, DS.Spacing.lg)
                    }
                }
            }

            Spacer()

            DSButton("Continue", icon: "arrow.right", style: .primary) {
                Analytics.capture("onboarding_step_completed", properties: ["step": 3, "step_name": "allergies"])
                withAnimation {
                    viewModel.currentStep = 4
                }
            }
            .padding(.horizontal, DS.Spacing.lg)
            .padding(.bottom, DS.Spacing.xxl)
        }
    }
}

struct AllergyChip: View {
    let title: String
    let isSelected: Bool
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            Text(title)
                .font(DS.Typography.bodySmall)
                .padding(.horizontal, DS.Spacing.md)
                .padding(.vertical, DS.Spacing.sm)
                .background(isSelected ? DS.Colors.primaryButton : DS.Colors.surface)
                .foregroundColor(isSelected ? .white : DS.Colors.textPrimary)
                .cornerRadius(DS.Radius.pill)
                .overlay(
                    RoundedRectangle(cornerRadius: DS.Radius.pill)
                        .stroke(isSelected ? DS.Colors.primaryButton : DS.Colors.border, lineWidth: 1)
                )
        }
    }
}

// MARK: - Step 4: Bedtime

struct BedtimeStepView: View {
    @ObservedObject var viewModel: OnboardingViewModel

    var body: some View {
        VStack(spacing: DS.Spacing.lg) {
            VStack(spacing: DS.Spacing.sm) {
                Text("Bedtime preferences")
                    .font(DS.Typography.title.font)
                    .foregroundColor(DS.Colors.textPrimary)

                Text("Help us create the perfect wind-down routine for your family.")
                    .font(DS.Typography.body.font)
                    .foregroundColor(DS.Colors.textSecondary)
                    .multilineTextAlignment(.center)
            }
            .padding(.top, DS.Spacing.xl)

            VStack(spacing: DS.Spacing.lg) {
                // Weekday bedtime
                VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                    Text("Weekday bedtime")
                        .font(DS.Typography.labelLarge)
                        .foregroundColor(DS.Colors.textPrimary)

                    DatePicker(
                        "Bedtime",
                        selection: $viewModel.weekdayBedtime,
                        displayedComponents: .hourAndMinute
                    )
                    .datePickerStyle(.wheel)
                    .labelsHidden()
                    .frame(height: 100)
                }
                .padding(DS.Spacing.md)
                .background(DS.Colors.surface)
                .cornerRadius(DS.Radius.md)

                // Wind-down time
                VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                    Text("Wind-down time before bed")
                        .font(DS.Typography.labelLarge)
                        .foregroundColor(DS.Colors.textPrimary)

                    Picker("Minutes", selection: $viewModel.windDownMinutes) {
                        Text("15 min").tag(15)
                        Text("30 min").tag(30)
                        Text("45 min").tag(45)
                        Text("60 min").tag(60)
                    }
                    .pickerStyle(.segmented)
                }
                .padding(DS.Spacing.md)
                .background(DS.Colors.surface)
                .cornerRadius(DS.Radius.md)
            }
            .padding(.horizontal, DS.Spacing.lg)

            Spacer()

            DSButton("Continue", icon: "arrow.right", style: .primary) {
                Analytics.capture("onboarding_step_completed", properties: ["step": 4, "step_name": "bedtime"])
                Task {
                    await viewModel.submitOnboarding()
                }
            }
            .padding(.horizontal, DS.Spacing.lg)
            .padding(.bottom, DS.Spacing.xxl)
        }
    }
}

// MARK: - Choice Sheet

enum OnboardingChoice {
    case mealPlan
    case bedtimeRoutine
}

struct OnboardingChoiceSheet: View {
    @ObservedObject var viewModel: OnboardingViewModel
    var onSelect: (OnboardingChoice) -> Void

    var body: some View {
        VStack(spacing: DS.Spacing.xl) {
            VStack(spacing: DS.Spacing.sm) {
                Image(systemName: "checkmark.circle.fill")
                    .font(.system(size: 60))
                    .foregroundColor(DS.Colors.success)

                Text("You're all set!")
                    .font(DS.Typography.title.font)
                    .foregroundColor(DS.Colors.textPrimary)

                Text("What would you like to try first?")
                    .font(DS.Typography.body.font)
                    .foregroundColor(DS.Colors.textSecondary)
            }
            .padding(.top, DS.Spacing.xxl)

            VStack(spacing: DS.Spacing.md) {
                ChoiceCard(
                    icon: "fork.knife",
                    title: "Plan Meals",
                    subtitle: "Get personalized dinner ideas for your family",
                    color: DS.Colors.badgeFresh
                ) {
                    onSelect(.mealPlan)
                }

                ChoiceCard(
                    icon: "moon.stars",
                    title: "Create Bedtime Routine",
                    subtitle: "Build a calming routine for tonight",
                    color: DS.Colors.badgeSleep
                ) {
                    onSelect(.bedtimeRoutine)
                }
            }
            .padding(.horizontal, DS.Spacing.lg)

            Spacer()

            Button("I'll explore on my own") {
                onSelect(.mealPlan) // Default to home
            }
            .font(DS.Typography.bodyMedium)
            .foregroundColor(DS.Colors.textSecondary)
            .padding(.bottom, DS.Spacing.xl)
        }
        .presentationDetents([.medium, .large])
    }
}

struct ChoiceCard: View {
    let icon: String
    let title: String
    let subtitle: String
    let color: Color
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            HStack(spacing: DS.Spacing.md) {
                Image(systemName: icon)
                    .font(.title)
                    .foregroundColor(color)
                    .frame(width: 50, height: 50)
                    .background(color.opacity(0.1))
                    .cornerRadius(DS.Radius.md)

                VStack(alignment: .leading, spacing: DS.Spacing.xxs) {
                    Text(title)
                        .font(DS.Typography.titleSmall)
                        .foregroundColor(DS.Colors.textPrimary)
                    Text(subtitle)
                        .font(DS.Typography.bodySmall)
                        .foregroundColor(DS.Colors.textSecondary)
                }

                Spacer()

                Image(systemName: "chevron.right")
                    .foregroundColor(DS.Colors.textTertiary)
            }
            .padding(DS.Spacing.md)
            .background(DS.Colors.surface)
            .cornerRadius(DS.Radius.lg)
        }
    }
}

// MARK: - Step 5: First Plan Generation

struct FirstPlanStepView: View {
    @ObservedObject var viewModel: OnboardingViewModel
    var onComplete: () -> Void

    @StateObject private var assistClient = AssistClient()
    @State private var streamedText = ""
    @State private var isGenerating = false
    @State private var isComplete = false
    @State private var selectedMode: String?

    var body: some View {
        VStack(spacing: DS.Spacing.lg) {
            if !isGenerating && !isComplete {
                // Choice UI
                VStack(spacing: DS.Spacing.sm) {
                    Image(systemName: "wand.and.stars")
                        .font(.system(size: 50))
                        .foregroundColor(DS.Colors.primary)

                    Text("Let's make your first plan")
                        .font(DS.Typography.title.font)
                        .foregroundColor(DS.Colors.textPrimary)

                    Text("Pick one and watch Zia work her magic.")
                        .font(DS.Typography.body.font)
                        .foregroundColor(DS.Colors.textSecondary)
                }
                .padding(.top, DS.Spacing.xl)

                VStack(spacing: DS.Spacing.md) {
                    ChoiceCard(
                        icon: "fork.knife",
                        title: "Plan tonight's dinner",
                        subtitle: "A personalized meal idea for your family",
                        color: DS.Colors.badgeFresh
                    ) {
                        selectedMode = "meals"
                        generatePlan(mode: "meals", prompt: viewModel.generateMealPlanGoal())
                    }

                    ChoiceCard(
                        icon: "moon.stars",
                        title: "Build a bedtime routine",
                        subtitle: "A calming routine tailored to your kids",
                        color: DS.Colors.badgeSleep
                    ) {
                        selectedMode = "routines"
                        generatePlan(mode: "routines", prompt: viewModel.generateBedtimeGoal())
                    }
                }
                .padding(.horizontal, DS.Spacing.lg)

                Button("Skip for now") {
                    Analytics.capture("onboarding_first_plan_skipped")
                    onComplete()
                }
                .font(DS.Typography.bodyMedium)
                .foregroundColor(DS.Colors.textSecondary)
                .padding(.top, DS.Spacing.md)
            }

            if isGenerating || isComplete {
                // Streaming result
                ScrollView {
                    VStack(alignment: .leading, spacing: DS.Spacing.sm) {
                        HStack {
                            Image(systemName: selectedMode == "meals" ? "fork.knife" : "moon.stars")
                                .foregroundColor(DS.Colors.primary)
                            Text(selectedMode == "meals" ? "Tonight's Dinner" : "Bedtime Routine")
                                .font(DS.Typography.titleSmall)
                        }
                        .padding(.top, DS.Spacing.lg)

                        Text(streamedText)
                            .font(DS.Typography.body.font)
                            .foregroundColor(DS.Colors.textPrimary)

                        if isGenerating {
                            HStack(spacing: DS.Spacing.xs) {
                                ProgressView()
                                    .scaleEffect(0.8)
                                Text("Zia is thinking...")
                                    .font(DS.Typography.bodySmall)
                                    .foregroundColor(DS.Colors.textTertiary)
                            }
                        }
                    }
                    .padding(DS.Spacing.md)
                    .background(DS.Colors.surface)
                    .cornerRadius(DS.Radius.lg)
                }
                .padding(.horizontal, DS.Spacing.lg)
            }

            Spacer()

            if isComplete {
                DSButton("Let's go!", icon: "arrow.right", style: .primary) {
                    Analytics.capture("onboarding_first_plan_completed", properties: [
                        "mode": selectedMode ?? "unknown"
                    ])
                    onComplete()
                }
                .padding(.horizontal, DS.Spacing.lg)
                .padding(.bottom, DS.Spacing.xxl)
            }
        }
    }

    private func generatePlan(mode: String, prompt: String) {
        isGenerating = true
        Analytics.capture("onboarding_first_plan_started", properties: ["mode": mode])

        assistClient.streamChatWithMode(
            goal: prompt,
            mode: mode,
            onToken: { token in
                streamedText += token
            },
            onFinal: { _, _ in
                isGenerating = false
                isComplete = true
            },
            onError: { _ in
                isGenerating = false
                isComplete = true
            }
        )
    }
}

// MARK: - Flow Layout (for chips)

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

// MARK: - Preview

#Preview {
    OnboardingFlowView(isPresented: .constant(true))
}
