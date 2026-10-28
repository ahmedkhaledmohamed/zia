import XCTest
@testable import ParentingAssistant

@MainActor
final class OnboardingViewModelTests: XCTestCase {

    override func tearDown() {
        UserDefaults.standard.removeObject(forKey: "onboarding_step")
        UserDefaults.standard.removeObject(forKey: "onboarding_kids")
        UserDefaults.standard.removeObject(forKey: "onboarding_allergies")
        super.tearDown()
    }

    func testInitialStepIsOne() {
        let vm = OnboardingViewModel()
        XCTAssertEqual(vm.currentStep, 1)
    }

    func testStepPersistsToUserDefaults() {
        let vm = OnboardingViewModel()
        vm.currentStep = 3
        XCTAssertEqual(UserDefaults.standard.integer(forKey: "onboarding_step"), 3)
    }

    func testRestoresStepFromUserDefaults() {
        UserDefaults.standard.set(4, forKey: "onboarding_step")
        let vm = OnboardingViewModel()
        XCTAssertEqual(vm.currentStep, 4)
    }

    func testAllergiesPersistToUserDefaults() {
        let vm = OnboardingViewModel()
        vm.allergies = ["peanuts", "milk"]
        let saved = UserDefaults.standard.stringArray(forKey: "onboarding_allergies")
        XCTAssertEqual(saved, ["peanuts", "milk"])
    }

    func testClearPersistedStateRemovesAllKeys() {
        let vm = OnboardingViewModel()
        vm.currentStep = 3
        vm.allergies = ["eggs"]
        vm.clearPersistedState()
        XCTAssertEqual(UserDefaults.standard.integer(forKey: "onboarding_step"), 0)
        XCTAssertNil(UserDefaults.standard.stringArray(forKey: "onboarding_allergies"))
        XCTAssertNil(UserDefaults.standard.data(forKey: "onboarding_kids"))
    }

    func testGenerateMealPlanGoalIncludesAllergies() {
        let vm = OnboardingViewModel()
        vm.kids = [Kid(name: "Emma", ageYears: 4)]
        vm.allergies = ["peanuts", "milk"]
        let goal = vm.generateMealPlanGoal()
        XCTAssertTrue(goal.contains("peanuts"))
        XCTAssertTrue(goal.contains("4-year-old"))
    }

    func testGenerateBedtimeGoalIncludesWindDown() {
        let vm = OnboardingViewModel()
        vm.kids = [Kid(name: "Jake", ageYears: 7)]
        vm.windDownMinutes = 30
        let goal = vm.generateBedtimeGoal()
        XCTAssertTrue(goal.contains("7-year-old"))
        XCTAssertTrue(goal.contains("30-minute"))
    }

    func testEmptyKidsDisablesProceed() {
        let vm = OnboardingViewModel()
        vm.kids = []
        XCTAssertFalse(vm.canProceedFromKids)
    }

    func testKidsEnablesProceed() {
        let vm = OnboardingViewModel()
        vm.kids = [Kid(name: "Test", ageYears: 5)]
        XCTAssertTrue(vm.canProceedFromKids)
    }
}
