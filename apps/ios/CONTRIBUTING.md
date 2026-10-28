# Contributing to Parenting Assistant iOS

Thank you for contributing! This document outlines our development workflow for the iOS app.

## 🔄 Git Workflow

We use a **branch-based workflow** with pull requests for all changes.

### Branch Strategy

- **`main`** - Production-ready code, protected branch
- **`develop`** - Integration branch for features, default branch for PRs
- **`feature/*`** - Feature branches (e.g., `feature/household-preferences`)
- **`fix/*`** - Bug fix branches (e.g., `fix/sse-connection-timeout`)
- **`ui/*`** - UI/UX improvements (e.g., `ui/meal-card-redesign`)

### Development Process

#### 1. Create a Feature Branch

Always branch from `develop`:

```bash
git checkout develop
git pull origin develop
git checkout -b feature/your-feature-name
```

#### 2. Make Your Changes in Xcode

- Follow SwiftUI best practices
- Use `@MainActor` for view models
- Keep views small and focused
- Add comments for complex logic

#### 3. Commit Conventions

Use conventional commit messages:

```
feat: add household preferences screen
fix: resolve SSE stream memory leak
ui: improve meal plan card design
refactor: extract reusable card component
docs: update setup instructions
```

#### 4. Push Your Branch

```bash
git add .
git commit -m "feat: your feature description"
git push -u origin feature/your-feature-name
```

#### 5. Create a Pull Request

1. Go to GitHub repository
2. Click **"Compare & pull request"** button
3. Set base branch to **`develop`** (not `main`)
4. Fill out the PR template (see below)
5. Add screenshots/videos of UI changes
6. Request review if needed

#### 6. Code Review

- Address review comments
- Push updates to the same branch
- Ensure app builds without warnings
- Test on both simulator and device if possible

## 🧪 Testing Requirements

Before creating a PR:

### Build & Run
```bash
# In Xcode
⌘B - Build (should succeed with no warnings)
⌘R - Run on simulator
```

### Manual Testing Checklist
- [ ] App launches without crashes
- [ ] Sign in with Apple works
- [ ] Meals planning streams successfully
- [ ] Grocery list displays correctly
- [ ] Navigation works as expected
- [ ] No memory leaks (use Instruments if adding network code)
- [ ] Works on both light and dark mode

### Simulator Testing
- [ ] iPhone 15 Pro (iOS 17)
- [ ] iPad Pro (if iPad support added)

### Device Testing (if possible)
- [ ] Physical iPhone with iOS 17+

## 📝 Pull Request Template

```markdown
## Description
Brief description of what this PR does.

## Type of Change
- [ ] Bug fix (non-breaking change which fixes an issue)
- [ ] New feature (non-breaking change which adds functionality)
- [ ] UI/UX improvement
- [ ] Performance improvement
- [ ] Documentation update

## Changes
- Change 1
- Change 2
- Change 3

## Screenshots/Videos
<!-- Add screenshots or screen recordings for UI changes -->

### Before
[Screenshot of old UI]

### After
[Screenshot of new UI]

## Testing
- [ ] Tested on iPhone 15 Pro simulator (iOS 17)
- [ ] Tested Sign in with Apple flow
- [ ] Tested SSE streaming
- [ ] Tested navigation flows
- [ ] No Xcode build warnings
- [ ] No console errors/warnings
- [ ] Works in both light and dark mode

## Backend Compatibility
- [ ] Works with current backend (Step 5)
- [ ] No backend changes required
- [ ] Backend changes documented

## Checklist
- [ ] Code follows SwiftUI best practices
- [ ] No force unwraps (`!`) except where absolutely necessary
- [ ] Proper error handling
- [ ] No hardcoded strings (use localization if adding new text)
- [ ] Accessibility labels added for new UI elements
- [ ] No memory leaks introduced
- [ ] Self-reviewed the code
```

## 🎨 Code Style

### SwiftUI Best Practices

```swift
// ✅ Good: Small, focused views
struct MealCard: View {
    let meal: Meal
    var body: some View {
        VStack(alignment: .leading) {
            Text(meal.title).font(.headline)
            Text(meal.description).font(.body)
        }
    }
}

// ❌ Avoid: Massive views with lots of logic
```

### View Models

```swift
// ✅ Good: @MainActor for UI updates
@MainActor
final class MealsVM: ObservableObject {
    @Published var planText: String = ""

    func startPlanning() {
        Task { /* async work */ }
    }
}
```

### Naming Conventions

- Views: `MealsView`, `GroceryListView`
- ViewModels: `MealsVM`, `SettingsVM`
- Models: `Meal`, `GroceryItem`, `HouseholdPrefs`
- Services: `AuthService`, `APIClient`, `SSEClient`

## 🚫 What NOT to Do

- ❌ Don't push directly to `main`
- ❌ Don't commit `.xcodeproj/xcuserdata/`
- ❌ Don't commit API keys or secrets
- ❌ Don't use `!` force unwraps without good reason
- ❌ Don't create massive view files (>200 lines)
- ❌ Don't ignore Xcode warnings

## 📦 Dependencies

### Adding Swift Packages

1. Xcode → File → Add Package Dependencies
2. Enter package URL
3. Select version/branch
4. Document in PR why it's needed

### Avoid
- Heavy third-party dependencies
- Packages with frequent breaking changes
- Unmaintained packages

## 🔐 Privacy & Security

- Never commit real API keys
- Use AppConfig for backend URLs
- Test with both localhost and production URLs
- Respect user privacy (no tracking without consent)
- Use Keychain for sensitive data

## 📱 Platform Support

Current minimum requirements:
- **iOS**: 17.0+
- **Swift**: 5.9+
- **Xcode**: 15.0+

## 🐛 Reporting Issues

When reporting bugs:

1. Check existing issues first
2. Provide steps to reproduce
3. Include Xcode version
4. Include iOS version (simulator/device)
5. Add crash logs if applicable
6. Screenshots of the issue

## 💬 Questions?

- GitHub Discussions for general questions
- Issues for bug reports and feature requests
- PRs for code contributions

---

**Happy coding!** 🚀📱

Built with Claude Code 🤖
