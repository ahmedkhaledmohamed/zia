// swift-tools-version: 5.9
import PackageDescription

// Exercise the same Foundation models used by the app, without a simulator.
let package = Package(
    name: "ZiaModels",
    platforms: [.macOS(.v13)],
    targets: [
        .target(name: "ZiaModels", path: "ParentingAssistant/Models",
                sources: ["MealsModels.swift", "ArtifactsModels.swift", "AnyCodable.swift", "ProfileModels.swift", "WidgetData.swift", "RoutinesModels.swift", "ChoresModels.swift", "APIDateCoding.swift", "PantryModels.swift"]),
        .testTarget(name: "ZiaModelTests", dependencies: ["ZiaModels"],
                    path: "ParentingAssistantTests",
                    sources: ["GroceryModelTests.swift", "MealPlanContractTests.swift", "ProfileContractTests.swift", "DatedDinnerTests.swift", "FamilyPlanContractTests.swift", "APIDateCodingTests.swift", "PantryModelTests.swift"],
                    resources: [.copy("Fixtures")])
    ]
)
