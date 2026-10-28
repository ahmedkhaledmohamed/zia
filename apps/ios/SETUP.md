# 🚀 Quick Setup Guide

The iOS project is now fully configured and ready to run!

## What Was Generated

✅ **Xcode Project Structure**
- `ParentingAssistant.xcodeproj/` - Full Xcode project
- All Swift source files properly referenced
- Build configurations (Debug & Release)

✅ **Required Files**
- `Info.plist` - App metadata and permissions
- `ParentingAssistant.entitlements` - Sign in with Apple capability
- `Assets.xcassets/` - Asset catalog with app icon placeholder
- `.gitignore` - Prevents build artifacts in git

✅ **Project Settings**
- Bundle ID: `com.yourcompany.ParentingAssistant`
- iOS Deployment Target: 17.0+
- Swift 5.9
- Sign in with Apple entitlement enabled

## How to Run

### 1. Open in Xcode

```bash
cd /Users/ahmedm/Developer/ParentingAssistant/parenting-assistant-ios
open ParentingAssistant.xcodeproj
```

**Or** double-click `ParentingAssistant.xcodeproj` in Finder.

### 2. Configure Signing

1. Select the **ParentingAssistant** project in the navigator
2. Select the **ParentingAssistant** target
3. Go to **Signing & Capabilities** tab
4. Select your **Team** from the dropdown (requires Apple Developer account)
5. Xcode will automatically provision the app

> **Note:** The "Sign in with Apple" capability is already configured in the entitlements file.

### 3. Update Bundle Identifier (Optional)

If you want to use a different bundle identifier:

1. In **Signing & Capabilities**, change `com.yourcompany.ParentingAssistant`
2. Must be unique across the App Store

### 4. Start Backend

Ensure the FastAPI backend is running:

```bash
cd ../parenting-assistant-platform
docker compose up -d --build
make migrate
make seed_context
make ingest_recipes
```

Verify backend:
```bash
curl http://localhost:8000/v1/health
# Should return: {"status":"ok"}
```

### 5. Configure API URL

The app defaults to `http://localhost:8000`.

**For Simulator:** No changes needed ✅

**For Physical Device:** 
1. Find your Mac's IP: `ifconfig | grep "inet " | grep -v 127.0.0.1`
2. Edit `ParentingAssistant/Config/AppConfig.swift`:
   ```swift
   static var baseURL: URL = URL(string: "http://192.168.1.x:8000")!
   ```

### 6. Build & Run

1. Select a simulator (e.g., **iPhone 15 Pro**)
2. Press **⌘R** or click the **Play** button
3. Wait for build to complete
4. App should launch in simulator

## Testing the App

### First Launch

1. **Sign In**
   - Tap "Continue with Apple"
   - Simulator will use your Apple ID
   - Grant permission

2. **Meals Tab**
   - Tap "Plan Week" button
   - Watch real-time streaming
   - View generated meal plan
   - Tap "Open Grocery List"

### Expected Behavior

✅ Sign in creates user via `/v1/users/upsert`  
✅ Status updates stream in real-time  
✅ Meal plan appears in card  
✅ Grocery list organized by aisle  

## Troubleshooting

### "Failed to open project"
- Make sure you're opening `ParentingAssistant.xcodeproj`, not the folder
- Try: `open ParentingAssistant.xcodeproj` from terminal

### "Signing for ParentingAssistant requires a development team"
- Go to Signing & Capabilities
- Select your Apple Developer team
- Or use "Automatically manage signing"

### "Could not connect to server"
- Check backend is running: `curl http://localhost:8000/v1/health`
- For device testing, use Mac's LAN IP, not localhost
- Verify firewall allows port 8000

### "Sign in with Apple failed"
- Ensure you're signed into iCloud on simulator/device
- Check entitlements file is properly configured
- Verify bundle ID matches Apple Developer Portal

### Build Errors
- Clean build folder: **⌘⇧K**
- Restart Xcode
- Check all Swift files are in project target

## Project Structure

```
ParentingAssistant.xcodeproj/       # Xcode project
ParentingAssistant/
├── ParentingAssistantApp.swift     # App entry point (@main)
├── Config/
│   └── AppConfig.swift             # API configuration
├── Services/
│   ├── Keychain.swift              # Secure storage
│   ├── AuthService.swift           # Sign in with Apple
│   ├── APIClient.swift             # HTTP client
│   └── SSEClient.swift             # Streaming client
├── Models/
│   ├── UserModels.swift            # User/household models
│   └── MealsModels.swift           # Meals/grocery models
├── AppState/
│   └── AppSession.swift            # Global auth state
├── Features/
│   ├── Auth/
│   │   └── SignInWithAppleButtonView.swift
│   ├── Meals/
│   │   ├── MealsView.swift
│   │   ├── GroceryListView.swift
│   │   └── MealPlanCard.swift
│   └── Settings/
│       └── AboutView.swift
├── Assets.xcassets/                # Images and colors
├── Info.plist                      # App metadata
└── ParentingAssistant.entitlements # Capabilities
```

## Next Steps

Once you have the app running:

1. **Test all flows:** Sign in → Plan meals → View groceries
2. **Customize:** Update bundle ID, app name, icons
3. **Add features:** See `ChatGPTSteps/Step6.md` for Step 7 preview
4. **Deploy backend:** Update `AppConfig.baseURL` for production

## Need Help?

- Check `README.md` for detailed documentation
- Review `ChatGPTSteps/Step6.md` for architecture details
- Xcode console shows detailed error logs
- Backend logs: `docker compose logs -f api`

---

**Project Status:** ✅ Fully configured and ready to run!

Built with Claude Code 🤖



