//
//  DesignSystem.swift
//  ParentingAssistant
//
//  Design System with Dark Mode Support
//
//  Usage examples:
//  - background:    Color(DS.Colors.bgSurface)
//  - padding:       .padding(DS.Spacing.lg)
//  - corner radius: .cornerRadius(DS.Radius.md)
//  - text style:    Text("Title").font(DS.Typography.title.font)
//

import SwiftUI

// MARK: - Dynamic Color Helper

private func dynamicColor(light: String, dark: String) -> Color {
    Color(UIColor { traitCollection in
        traitCollection.userInterfaceStyle == .dark
            ? UIColor(hex: dark)
            : UIColor(hex: light)
    })
}

// Namespace for design tokens generated from Figma.
public enum DS {

    public enum Colors {
        // Core backgrounds - adapt to dark mode
        public static let bgPrimary = dynamicColor(light: "#FFFFFF", dark: "#1C1C1E")
        public static let bgSurface = dynamicColor(light: "#F7F7FA", dark: "#2C2C2E")

        // Primary UI color - Charcoal/Dark gray (neutral, not feature-specific)
        public static let primary = dynamicColor(light: "#374151", dark: "#E5E7EB")
        public static let primarySoft = dynamicColor(light: "#F3F4F6", dark: "#4B5563")

        // Button background - always dark for white text contrast
        public static let primaryButton = Color(hex: "#374151")

        // Feature-specific colors (distinct for each feature)
        public static let featureMeals = Color(hex: "#10B981")      // Green - meals/food
        public static let featureRoutines = Color(hex: "#8B5CF6")   // Purple - bedtime/routines
        public static let featureChores = Color(hex: "#3B82F6")     // Blue - chores/tasks
        public static let featureActivities = Color(hex: "#F59E0B") // Amber - activities/play
        public static let featureSchool = Color(hex: "#EC4899")     // Pink - school/lunch
        public static let featureHealth = Color(hex: "#14B8A6")     // Teal - health/milestones
        public static let featureEvents = Color(hex: "#F97316")     // Orange - events/parties
        public static let featureTravel = Color(hex: "#6366F1")     // Indigo - travel/outings

        // Feature soft backgrounds
        public static let featureMealsSoft = dynamicColor(light: "#D1FAE5", dark: "#064E3B")
        public static let featureRoutinesSoft = dynamicColor(light: "#EDE9FE", dark: "#4C1D95")
        public static let featureChoresSoft = dynamicColor(light: "#DBEAFE", dark: "#1E3A8A")
        public static let featureActivitiesSoft = dynamicColor(light: "#FEF3C7", dark: "#78350F")
        public static let featureSchoolSoft = dynamicColor(light: "#FCE7F3", dark: "#831843")
        public static let featureHealthSoft = dynamicColor(light: "#CCFBF1", dark: "#134E4A")
        public static let featureEventsSoft = dynamicColor(light: "#FFEDD5", dark: "#7C2D12")
        public static let featureTravelSoft = dynamicColor(light: "#E0E7FF", dark: "#312E81")

        // Status colors - consistent across modes
        public static let danger = Color(hex: "#DC2626")
        public static let success = Color(hex: "#22C55E")

        // Text colors - adapt to dark mode
        public static let textPrimary = dynamicColor(light: "#111827", dark: "#F9FAFB")
        public static let textSecondary = dynamicColor(light: "#6B7280", dark: "#9CA3AF")
        public static let textTertiary = dynamicColor(light: "#9CA3AF", dark: "#6B7280")

        // Chat bubbles - neutral colors
        public static let userBubble = dynamicColor(light: "#374151", dark: "#4B5563")
        public static let assistantBubble = dynamicColor(light: "#F3F4F6", dark: "#2C2C2E")

        // Borders and dividers - adapt to dark mode
        public static let border = dynamicColor(light: "#E5E7EB", dark: "#3A3A3C")
        public static let divider = dynamicColor(light: "#F3F4F6", dark: "#3A3A3C")
        public static let surfaceElevated = dynamicColor(light: "#F9FAFB", dark: "#3A3A3C")

        // Card/surface for elevated content
        public static let cardBackground = dynamicColor(light: "#FFFFFF", dark: "#2C2C2E")

        // Compatibility aliases
        public static let surface = bgPrimary
        public static let background = bgSurface
        public static let accent = featureChores  // Legacy: chores/tasks color
        public static let accentSoft = featureChoresSoft  // Legacy alias
        public static let error = danger
        public static let badgeFresh = featureMeals  // Legacy: meals color
        public static let badgeSleep = featureRoutines  // Legacy: routines color
    }

    public enum Spacing {
        public static let xxs: CGFloat = 2
        public static let xs: CGFloat = 4
        public static let sm: CGFloat = 8
        public static let md: CGFloat = 12
        public static let lg: CGFloat = 16
        public static let xl: CGFloat = 24
        public static let xxl: CGFloat = 32
    }

    public enum Radius {
        public static let sm: CGFloat = 8
        public static let md: CGFloat = 12
        public static let lg: CGFloat = 16
        public static let pill: CGFloat = 999
    }

    public enum Typography {
        public struct title {
            public static let font: Font = .system(size: 24, weight: .bold)
            public static let lineHeight: CGFloat = 30
        }
        public struct subtitle {
            public static let font: Font = .system(size: 18, weight: .semibold)
            public static let lineHeight: CGFloat = 24
        }
        public struct body {
            public static let font: Font = .system(size: 15, weight: .regular)
            public static let lineHeight: CGFloat = 20
        }
        public struct caption {
            public static let font: Font = .system(size: 13, weight: .regular)
            public static let lineHeight: CGFloat = 18
        }

        // Compatibility aliases for existing code
        public static let displayLarge = Font.system(size: 34, weight: .bold)
        public static let displayMedium = Font.system(size: 28, weight: .bold)
        public static let titleLarge = Font.system(size: 24, weight: .semibold)
        public static let titleMedium = Font.system(size: 20, weight: .semibold)
        public static let titleSmall = Font.system(size: 18, weight: .semibold)
        public static let bodyLarge = Font.system(size: 17, weight: .regular)
        public static let bodyMedium = Font.system(size: 15, weight: .regular)
        public static let bodySmall = Font.system(size: 13, weight: .regular)
        public static let labelLarge = Font.system(size: 15, weight: .medium)
        public static let labelMedium = Font.system(size: 13, weight: .medium)
        public static let labelSmall = Font.system(size: 11, weight: .medium)
    }
}

// MARK: - Color Hex Extension

extension Color {
    init(hex: String) {
        let r, g, b, a: Double

        var hexColor = hex.trimmingCharacters(in: .whitespacesAndNewlines)
        if hexColor.hasPrefix("#") {
            hexColor.removeFirst()
        }

        if hexColor.count == 6 {
            hexColor += "FF"
        }

        if hexColor.count == 8, let intVal = UInt64(hexColor, radix: 16) {
            r = Double((intVal & 0xff000000) >> 24) / 255.0
            g = Double((intVal & 0x00ff0000) >> 16) / 255.0
            b = Double((intVal & 0x0000ff00) >> 8) / 255.0
            a = Double(intVal & 0x000000ff) / 255.0
        } else {
            r = 0; g = 0; b = 0; a = 1
        }

        self.init(.sRGB, red: r, green: g, blue: b, opacity: a)
    }
}

// MARK: - UIColor Hex Extension (for dynamic colors)

extension UIColor {
    convenience init(hex: String) {
        var hexColor = hex.trimmingCharacters(in: .whitespacesAndNewlines)
        if hexColor.hasPrefix("#") {
            hexColor.removeFirst()
        }

        if hexColor.count == 6 {
            hexColor += "FF"
        }

        var intVal: UInt64 = 0
        Scanner(string: hexColor).scanHexInt64(&intVal)

        let r = CGFloat((intVal & 0xff000000) >> 24) / 255.0
        let g = CGFloat((intVal & 0x00ff0000) >> 16) / 255.0
        let b = CGFloat((intVal & 0x0000ff00) >> 8) / 255.0
        let a = CGFloat(intVal & 0x000000ff) / 255.0

        self.init(red: r, green: g, blue: b, alpha: a)
    }
}
