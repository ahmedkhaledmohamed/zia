# iOS Changes: Debug Auth Token Support

## Summary

Added debug functionality to easily extract the JWT authentication token from the iOS app for production API testing.

## Files Changed

### 1. `ParentingAssistant/Services/AuthService.swift`
**What changed:** Added console logging when JWT token is received from backend

**Code added:**
- Prints formatted token output to Xcode console after successful Apple Sign-In
- Includes instructions for using the token with test scripts
- Only runs during authentication flow

**Why:** Makes it easy to grab the token from Xcode console during sign-in

---

### 2. `ParentingAssistant/AppState/AppSession.swift`
**What changed:** Added `printAuthToken()` helper function

**Code added:**
```swift
func printAuthToken() {
    // Prints current JWT token to console
}
```

**Why:** Allows printing the current token anytime during debugging without re-authenticating

---

### 3. `ParentingAssistant/Features/Debug/DebugTokenView.swift` *(NEW)*
**What:** SwiftUI view to display and copy the current auth token

**Features:**
- Shows User ID and JWT token
- "Copy Token" button - copies token to clipboard with confirmation
- Shows usage instructions
- Only compiled in DEBUG builds

**Why:** Provides a user-friendly UI to access the token without using Xcode console

---

### 4. `ParentingAssistant/Features/Profile/ProfileView.swift`
**What changed:** Added navigation link to DebugTokenView in the Profile screen

**Code added:**
- Navigation link labeled "Debug: Auth Token" in the `#if DEBUG` section
- Uses key icon for visual consistency
- Placed between existing debug options

**Why:** Makes the debug token view easily accessible from the Profile tab

---

## How to Use

### Option 1: Debug View (Recommended)
1. Run app in DEBUG mode
2. Sign in with Apple
3. Go to Profile tab → "Debug: Auth Token"
4. Tap "Copy Token"
5. Paste into terminal

### Option 2: Xcode Console
1. Run app in DEBUG mode
2. Sign in with Apple
3. Check Xcode console for printed token
4. Copy from console output

See `DEBUG_TOKEN_GUIDE.md` for detailed instructions.

## Testing with the Token

```bash
cd gateway
export AUTH_TOKEN="<your-token>"
./test_production.sh production
```

This tests Step 31 deployment:
- Profile loading with allergies
- Allergy safety (CRITICAL)
- Meal personalization
- Routine personalization
- Memory writeback

## Security

✅ **Safe for development:**
- All debug code wrapped in `#if DEBUG`
- Automatically excluded from release builds
- No token exposure in production

⚠️ **Best practices:**
- Never commit actual tokens to git
- Use only for authorized testing
- Tokens expire after 24 hours

## Git Status

```
Modified:
- ParentingAssistant/Services/AuthService.swift
- ParentingAssistant/AppState/AppSession.swift
- ParentingAssistant/Features/Profile/ProfileView.swift

Added:
- ParentingAssistant/Features/Debug/DebugTokenView.swift
- DEBUG_TOKEN_GUIDE.md
- AUTH_TOKEN_CHANGES.md (this file)
```

## Next Steps

1. **Commit these changes** to enable token extraction
2. **Run the iOS app** in Xcode
3. **Sign in** with Apple
4. **Get the token** using one of the methods above
5. **Run production tests** with `./test_production.sh production`

## Related Documentation

- `DEBUG_TOKEN_GUIDE.md` - How to extract and use the token
- `gateway/DEPLOYMENT_MONITORING.md` - Production monitoring guide
- `gateway/test_production.sh` - Production test script
- `gateway/QUICK_COMMANDS.md` - Quick reference commands
