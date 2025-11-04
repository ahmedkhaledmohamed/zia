# Xcode Setup Guide

This guide will help you create the Xcode project and test the app.

## Quick Start (2 minutes)

### Step 1: Open Xcode
```bash
open -a Xcode
```

### Step 2: Create New Project

1. **File → New → Project** (or press ⌘⇧N)
2. Select template:
   - Platform: **iOS**
   - Template: **App**
   - Click **Next**

3. Configure project:
   - **Product Name**: `ParentingAssistant`
   - **Team**: Select your Apple Developer team
   - **Organization Identifier**: `com.yourcompany`
   - **Bundle Identifier**: Will auto-fill (e.g., `com.yourcompany.ParentingAssistant`)
   - **Interface**: **SwiftUI** ✅
   - **Language**: **Swift** ✅
   - **Storage**: None
   - **Use Core Data**: ❌
   - **Include Tests**: ❌
   - Click **Next**

4. Save location:
   - Navigate to: `/Users/ahmedm/Developer/ParentingAssistant/parenting-assistant-ios/`
   - **IMPORTANT**: Save INSIDE this directory
   - Click **Create**

### Step 3: Replace Default Files

Xcode creates some default files we don't need:

1. **Delete** these files (select and press Delete → Move to Trash):
   - `ContentView.swift` (if it exists)
   - The auto-generated `ParentingAssistantApp.swift` (we have our own)

2. **Add our source files**:
   - In Xcode's Project Navigator (left sidebar)
   - Right-click on the **ParentingAssistant** folder (blue icon)
   - Select **Add Files to "ParentingAssistant"...**
   - Navigate to and select the `ParentingAssistant` folder in this directory
   - **CRITICAL OPTIONS**:
     - ✅ **Copy items if needed**: CHECKED
     - ✅ **Create groups**: SELECTED (not folder references)
     - ✅ **Add to targets**: ParentingAssistant CHECKED
   - Click **Add**

You should now see this structure in Xcode:
```
ParentingAssistant/
├── AppState/
│   └── AppSession.swift
├── Config/
│   └── AppConfig.swift
├── Features/
│   ├── Auth/
│   │   └── SignInWithAppleButtonView.swift
│   ├── Meals/
│   │   ├── GroceryListView.swift
│   │   ├── MealPlanCard.swift
│   │   └── MealsView.swift
│   └── Settings/
│       └── AboutView.swift
├── Models/
│   ├── MealsModels.swift
│   └── UserModels.swift
├── Services/
│   ├── APIClient.swift
│   ├── AuthService.swift
│   ├── Keychain.swift
│   └── SSEClient.swift
└── ParentingAssistantApp.swift
```

### Step 4: Enable Sign in with Apple

1. Select **ParentingAssistant** project in navigator (blue icon at top)
2. Select **ParentingAssistant** target (not project)
3. Go to **Signing & Capabilities** tab
4. In **Signing** section:
   - Select your **Team**
   - Xcode will automatically manage signing
5. Click **+ Capability** button (top left of capabilities area)
6. Search for and double-click: **Sign in with Apple**

### Step 5: Configure Info.plist (if needed)

For local network access (to connect to localhost backend):

1. Select `Info.plist` in navigator
2. Right-click in the editor → **Add Row**
3. Add these keys:
   - Key: `App Transport Security Settings` (NSAppTransportSecurity)
     - Add child: `Allow Arbitrary Loads in Web Content` → YES
     - Add child: `Allow Local Networking` → YES

Or add raw XML at the bottom:
```xml
<key>NSAppTransportSecurity</key>
<dict>
    <key>NSAllowsArbitraryLoadsInWebContent</key>
    <true/>
    <key>NSAllowsLocalNetworking</key>
    <true/>
</dict>
```

### Step 6: Verify Backend is Running

Before running the app, ensure backend is healthy:

```bash
# In a terminal
cd ../parenting-assistant-platform
docker compose ps

# Should show all 3 containers running (api, db, redis)

# Test health
curl http://localhost:8000/v1/health
# Should return: {"status":"healthy","database":"healthy"}
```

If backend isn't running:
```bash
make up
make migrate
make seed_context
make ingest_recipes
```

### Step 7: Build and Run

1. **Select simulator**:
   - Top of Xcode: Click device dropdown (next to "ParentingAssistant")
   - Select **iPhone 15 Pro** (or any iOS 17+ simulator)

2. **Build & Run**:
   - Press **⌘R** (Command + R)
   - OR click the **▶️ Play** button

3. **Wait for build** (first build takes ~1 minute)

4. **Simulator launches** with your app!

## 🎉 Testing the App

### Expected Flow:

#### 1. Sign In Screen
- See "Parenting Assistant" title
- "Sign in to save your family profile and plans" subtitle
- Black "Continue with Apple" button
- Footer text

#### 2. Sign In with Apple
- **Tap** the button
- Simulator shows Apple ID dialog
- **Enter** your Apple ID credentials (or use simulator's saved credentials)
- **Allow** the app to use your Apple ID
- App creates user in backend via `/v1/users/upsert`

#### 3. Meals Tab (Main Screen)
After successful sign-in:
- Bottom tab bar appears: Meals | Settings
- "Meals" title in large bold
- Blue "Plan Week" button with magic wand icon

#### 4. Plan Meals
- **Tap** "Plan Week"
- Button changes to "Planning…" with bolt icon (disabled)
- Status text: "Planning meals..."
- SSE stream starts from backend
- After ~6-7 seconds:
  - Status: "Done"
  - Weekly meal plan appears in frosted glass card
  - "Open Grocery List" button appears

#### 5. View Grocery List
- **Tap** "Open Grocery List"
- Navigate to new screen
- See items grouped by aisle:
  - Bakery (tortilla)
  - Dairy (cheddar)
  - Meat (chicken breast)
  - Pantry (rice, olive oil, salt, onion)
  - Produce (broccoli, pepper, bell pepper)
- **Swipe back** or tap back button

#### 6. Settings Tab
- **Tap** "Settings" tab at bottom
- See "About" screen
- Read value proposition and privacy statement

## 🐛 Troubleshooting

### Build Errors

**"No such module 'AuthenticationServices'"**
- Make sure iOS Deployment Target is 17.0+
- Project → Build Settings → iOS Deployment Target → 17.0

**"Cannot find 'AppSession' in scope"**
- Verify all files are added to target
- File Inspector (right sidebar) → Target Membership → ParentingAssistant checked

**"Duplicate symbol 'ParentingAssistantApp'"**
- You have two `ParentingAssistantApp.swift` files
- Delete the auto-generated one, keep ours

### Runtime Errors

**"Could not connect to the server"**
```bash
# Check backend
curl http://localhost:8000/v1/health

# Restart backend if needed
cd ../parenting-assistant-platform
make down && make up
```

**"Sign in with Apple failed"**
- Ensure capability is enabled
- Check bundle ID is unique
- Try signing out of Apple ID in simulator: Settings → Apple ID → Sign Out
- Sign back in and try again

**"No data in meal plan"**
```bash
# Verify recipes are ingested
cd ../parenting-assistant-platform
make ingest_recipes

# Check backend logs
make logs
```

**"SSL Error" or "Connection Refused"**
- Check `AppConfig.swift` has correct URL
- For simulator: `http://localhost:8000` works
- For physical device: Use Mac's LAN IP (not localhost)

### Xcode Issues

**Slow build / indexing**
- Clean build folder: Product → Clean Build Folder (⌘⇧K)
- Restart Xcode

**Simulator stuck**
- Force quit simulator
- Xcode → Window → Devices and Simulators → Delete simulator → Create new one

## 📱 Testing on Physical Device

If you want to test on a real iPhone:

1. **Change AppConfig.swift**:
   ```swift
   // Find your Mac's IP
   // Terminal: ifconfig | grep "inet " | grep -v 127.0.0.1
   static var baseURL: URL = URL(string: "http://192.168.1.X:8000")!
   ```

2. **Connect iPhone**:
   - Plug in via USB
   - Trust computer on iPhone
   - Select device in Xcode

3. **Run** (⌘R)

## 🎯 Next Steps

Once the app is working:

- Create a feature branch for your next work
- Make changes
- Test thoroughly
- Create a PR to `develop`

## 📸 Screenshots

Share screenshots of:
- Sign in screen
- Meals tab with plan
- Grocery list
- Settings screen

This helps with documentation and PRs!

---

**Need help?** Check the main README.md or create an issue on GitHub.
