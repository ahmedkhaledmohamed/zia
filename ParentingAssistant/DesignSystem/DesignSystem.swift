import SwiftUI

/// Centralized design system tokens for the Parenting Assistant app
/// Matches Figma design tokens for consistent UI
enum DS {
    enum Colors {
        // Primary palette
        static let primary = Color(red: 0.37, green: 0.49, blue: 0.96)      // #5F7DF5
        static let primaryLight = Color(red: 0.47, green: 0.59, blue: 0.97) // #7896F7
        static let primaryDark = Color(red: 0.27, green: 0.39, blue: 0.86)  // #4563DB

        // Neutral palette
        static let background = Color(red: 0.98, green: 0.98, blue: 0.99)   // #FAFAFC
        static let surface = Color.white                                     // #FFFFFF
        static let surfaceElevated = Color(red: 0.96, green: 0.97, blue: 0.98) // #F5F6F9

        // Text colors
        static let textPrimary = Color(red: 0.13, green: 0.13, blue: 0.15)  // #212126
        static let textSecondary = Color(red: 0.45, green: 0.47, blue: 0.52) // #737884
        static let textTertiary = Color(red: 0.65, green: 0.67, blue: 0.72)  // #A6ABB8

        // Semantic colors
        static let success = Color(red: 0.20, green: 0.78, blue: 0.35)      // #33C759
        static let warning = Color(red: 1.00, green: 0.80, blue: 0.00)      // #FFCC00
        static let error = Color(red: 1.00, green: 0.23, blue: 0.19)        // #FF3B30

        // AI Chat bubble colors
        static let userBubble = Color(red: 0.37, green: 0.49, blue: 0.96)   // #5F7DF5
        static let assistantBubble = Color(red: 0.95, green: 0.96, blue: 0.98) // #F2F4F9

        // Border and divider
        static let border = Color(red: 0.88, green: 0.90, blue: 0.93)       // #E1E5ED
        static let divider = Color(red: 0.93, green: 0.94, blue: 0.96)      // #EDF0F4
    }

    enum Spacing {
        static let xxs: CGFloat = 4
        static let xs: CGFloat = 8
        static let sm: CGFloat = 12
        static let md: CGFloat = 16
        static let lg: CGFloat = 24
        static let xl: CGFloat = 32
        static let xxl: CGFloat = 48
    }

    enum Radius {
        static let sm: CGFloat = 8
        static let md: CGFloat = 12
        static let lg: CGFloat = 16
        static let xl: CGFloat = 24
        static let pill: CGFloat = 999
    }

    enum Typography {
        // Display styles
        static let displayLarge = Font.system(size: 34, weight: .bold)
        static let displayMedium = Font.system(size: 28, weight: .bold)

        // Title styles
        static let titleLarge = Font.system(size: 24, weight: .semibold)
        static let titleMedium = Font.system(size: 20, weight: .semibold)
        static let titleSmall = Font.system(size: 18, weight: .semibold)

        // Body styles
        static let bodyLarge = Font.system(size: 17, weight: .regular)
        static let bodyMedium = Font.system(size: 15, weight: .regular)
        static let bodySmall = Font.system(size: 13, weight: .regular)

        // Label styles
        static let labelLarge = Font.system(size: 15, weight: .medium)
        static let labelMedium = Font.system(size: 13, weight: .medium)
        static let labelSmall = Font.system(size: 11, weight: .medium)
    }
}
