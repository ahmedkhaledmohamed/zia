//
//  DesignSystem.swift
//  ParentingAssistant
//
//  AUTO-GENERATED FILE. DO NOT EDIT BY HAND.
//  Generated from ios/DesignSystem/tokens.json
//
//  Usage examples:
//  - background:    Color(DS.Colors.bgSurface)
//  - padding:       .padding(DS.Spacing.lg)
//  - corner radius: .cornerRadius(DS.Radius.md)
//  - text style:    Text("Title").font(DS.Typography.title.font)
//

import SwiftUI

// Namespace for design tokens generated from Figma.
public enum DS {

    public enum Colors {
        public static let bgPrimary = Color(hex: "#FFFFFF")
        public static let bgSurface = Color(hex: "#F7F7FA")
        public static let accent = Color(hex: "#2563EB")
        public static let accentSoft = Color(hex: "#E0EDFF")
        public static let danger = Color(hex: "#DC2626")
        public static let textPrimary = Color(hex: "#111827")
        public static let textSecondary = Color(hex: "#6B7280")
        public static let badgeFresh = Color(hex: "#22C55E")
        public static let badgeSleep = Color(hex: "#8B5CF6")

        // Compatibility aliases for existing code
        public static let primary = accent
        public static let surface = bgPrimary
        public static let background = bgSurface
        public static let textTertiary = Color(hex: "#9CA3AF") // Gray-400
        public static let userBubble = accent
        public static let assistantBubble = accentSoft
        public static let border = Color(hex: "#E5E7EB") // Gray-200
        public static let divider = Color(hex: "#F3F4F6") // Gray-100
        public static let success = badgeFresh
        public static let error = danger
        public static let surfaceElevated = Color(hex: "#F9FAFB") // Gray-50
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

fileprivate extension Color {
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
