# Step 10.1: Sign Out + 401 Handling + API Switcher (iOS)

This step adds sign out functionality, automatic logout on 401 errors (expired JWT), and a debug API host switcher for testing staging vs production environments.

## Overview

In this step, we'll:
- Implement explicit sign out functionality
- Add 401 unauthorized detection in SSE streams
- Auto-logout users when JWT expires
- Create debug API host switcher (staging/prod)
- Handle session expiration gracefully
- Improve developer experience with runtime API switching

---

## 1. Dynamic API Configuration

### Support Runtime API Override

**File:** `Config/AppConfig.swift` (Replace entire file)

```swift
import Foundation

enum AppConfig {
    // Default cloud API host (same for DEBUG/RELEASE unless override set)
    private static let defaultHost = "https://REPLACE_DO_APP_DOMAIN" // e.g., https://parenting-assistant-api-xxxxx.ondigitalocean.app
    
    private static let overrideKey = "apiHostOverride"
    
    static var baseURL: URL {
        if let s = UserDefaults.standard.string(forKey: overrideKey),
           let u = URL(string: s), !s.isEmpty { 
            return u 
        }
        return URL(string: defaultHost)!
    }
    
    static func setAPIHostOverride(_ value: String?) {
        if let value, !value.isEmpty {
            UserDefaults.standard.set(value, forKey: overrideKey)
        } else {
            UserDefaults.standard.removeObject(forKey: overrideKey)
        }
    }
    
    static func resetAPIHost() { 
        setAPIHostOverride(nil) 
    }
    
    static let sseAssistPath = "/v1/assist/stream"
    static let usersUpsertPath = "/v1/users/upsert"
    static let householdsUpsertPath = "/v1/households/upsert"
    static let householdsGetPath = "/v1/households/by_user"
    static let authApplePath = "/v1/auth/apple"
}
```

> **Note:** Replace `REPLACE_DO_APP_DOMAIN` with your actual production domain if not already done in Step 10.

### Features

- **UserDefaults override**: Allows runtime API host changes
- **Persistent**: Survives app restarts
- **Fallback**: Returns default if no override set
- **Resetable**: Can clear override and return to default

---

## 2. Enhanced SSE Client with 401 Detection

### Add Unauthorized Event

**File:** `Services/SSEClient.swift` (Replace entire file)

```swift
import Foundation

enum SSEEvent: Equatable {
    case context([String: Any])
    case token(String)
    case toolCall([String: Any])
    case toolResult([String: Any])
    case final([String: Any])
    case refusal(String)
    case done(Int)
    case error(String)
    case unauthorized       // NEW: map HTTP 401 to this signal
    case unknown(String, Data)
    
    static func == (lhs: SSEEvent, rhs: SSEEvent) -> Bool {
        switch (lhs, rhs) {
        case (.token(let a), .token(let b)): return a == b
        case (.refusal(let a), .refusal(let b)): return a == b
        case (.done(let a), .done(let b)): return a == b
        case (.error(let a), .error(let b)): return a == b
        case (.unauthorized, .unauthorized): return true
        default: return false
        }
    }
}

final class SSEClient: NSObject, URLSessionDataDelegate {
    private var onEvent: ((SSEEvent) -> Void)?
    private var task: URLSessionDataTask?
    private var session: URLSession?
    private var isCancelled = false
    
    func cancel() {
        isCancelled = true
        task?.cancel()
        session?.invalidateAndCancel()
    }
    
    func postStream<T: Encodable>(path: String, body: T, jwt: String?, onEvent: @escaping (SSEEvent) -> Void) {
        self.onEvent = onEvent
        isCancelled = false
        var attempt = 0
        
        func runOnce() {
            var req = URLRequest(url: AppConfig.baseURL.appendingPathComponent(path))
            req.httpMethod = "POST"
            req.addValue("application/json", forHTTPHeaderField: "Content-Type")
            req.addValue("text/event-stream", forHTTPHeaderField: "Accept")
            if let jwt { 
                req.addValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization") 
            }
            req.httpBody = try? JSONEncoder().encode(body)
            
            let s = URLSession(configuration: .default, delegate: self, delegateQueue: nil)
            self.session = s
            self.task = s.dataTask(with: req) { _, resp, err in
                if self.isCancelled { return }
                
                if let err {
                    self.onEvent?(.error(err.localizedDescription))
                    attempt += 1
                    if attempt <= 3 {
                        let delay = Double(attempt * attempt)
                        DispatchQueue.global().asyncAfter(deadline: .now() + delay) { 
                            runOnce() 
                        }
                    }
                    return
                }
                
                if let http = resp as? HTTPURLResponse {
                    if http.statusCode == 401 {
                        self.onEvent?(.unauthorized)
                        return
                    }
                    if http.statusCode >= 400 {
                        self.onEvent?(.error("HTTP \(http.statusCode)"))
                        return
                    }
                }
            }
            self.task?.resume()
        }
        
        runOnce()
    }
    
    func urlSession(_ session: URLSession, dataTask: URLSessionDataTask, didReceive data: Data) {
        guard let text = String(data: data, encoding: .utf8) else { return }
        
        for raw in text.split(separator: "\n") where raw.hasPrefix("data:") {
            let jsonText = raw.dropFirst(5).trimmingCharacters(in: .whitespaces)
            guard let d = jsonText.data(using: .utf8) else { continue }
            
            if let obj = try? JSONSerialization.jsonObject(with: d) as? [String: Any],
               let ev = obj["event"] as? String {
                switch ev {
                case "context": 
                    onEvent?(.context(obj["data"] as? [String: Any] ?? [:]))
                case "token": 
                    onEvent?(.token(obj["data"] as? String ?? ""))
                case "tool_call": 
                    onEvent?(.toolCall(obj["data"] as? [String: Any] ?? [:]))
                case "tool_result": 
                    onEvent?(.toolResult(obj["data"] as? [String: Any] ?? [:]))
                case "final": 
                    onEvent?(.final(obj["data"] as? [String: Any] ?? [:]))
                case "refusal": 
                    onEvent?(.refusal(obj["data"] as? String ?? ""))
                case "done":
                    let ms = (obj["elapsed_ms"] as? NSNumber)?.intValue ?? 0
                    onEvent?(.done(ms))
                    cancel()
                default:
                    onEvent?(.unknown(ev, d))
                }
            }
        }
    }
}
```

### Key Changes

- **New event**: `.unauthorized` for HTTP 401 responses
- **Early detection**: Checks status code before parsing events
- **No retry**: 401 errors don't trigger retry logic (intentional)
- **Clean separation**: Auth failures handled differently from network errors

---

## 3. Auto-Logout on 401 in ViewModels

### Update Meals View Model

**File:** `Features/Meals/MealsView.swift`

Add case to SSE event handler inside `startPlanning()`:

```swift
sse.postStream(path: AppConfig.sseAssistPath, body: body, jwt: jwt) { [weak self] ev in
    Task { @MainActor in
        guard let self = self else { return }
        
        switch ev {
        case .token(let t): 
            self.status = t
            
        case .final(let data):
            // ... existing implementation ...
            
        case .refusal(let msg):
            // ... existing implementation ...
            
        case .error(let e):
            self.status = "Error: \(e)"
            self.streaming = false
            
        case .unauthorized:  // NEW
            self.status = "Session expired. Please sign in again."
            self.streaming = false
            AppSession.shared.signOut()
            
        case .done: 
            self.streaming = false
            
        default: 
            break
        }
    }
}
```

### Update Chores View Model

**File:** `Features/Chores/ChoresView.swift`

Add case to SSE event handler inside `plan()`:

```swift
sse.postStream(path: AppConfig.sseAssistPath, body: body, jwt: jwt) { [weak self] ev in
    Task { @MainActor in
        guard let self = self else { return }
        
        switch ev {
        case .token(let t): 
            self.status = t
            
        case .final(let data):
            // ... existing implementation ...
            
        case .refusal(let msg):
            // ... existing implementation ...
            
        case .error(let e):
            self.status = "Error: \(e)"
            self.streaming = false
            
        case .unauthorized:  // NEW
            self.status = "Session expired. Please sign in again."
            self.streaming = false
            AppSession.shared.signOut()
            
        case .done: 
            self.streaming = false
            
        default: 
            break
        }
    }
}
```

### Update Routines View Model

**File:** `Features/Routines/RoutinesView.swift`

Add case to SSE event handler inside `design()`:

```swift
sse.postStream(path: AppConfig.sseAssistPath, body: body, jwt: jwt) { [weak self] ev in
    Task { @MainActor in
        guard let self = self else { return }
        
        switch ev {
        case .token(let t): 
            self.status = t
            
        case .final(let data):
            // ... existing implementation ...
            
        case .refusal(let msg):
            // ... existing implementation ...
            
        case .error(let e):
            self.status = "Error: \(e)"
            self.streaming = false
            
        case .unauthorized:  // NEW
            self.status = "Session expired. Please sign in again."
            self.streaming = false
            AppSession.shared.signOut()
            
        case .done: 
            self.streaming = false
            
        default: 
            break
        }
    }
}
```

### User Experience

When JWT expires:
1. Backend returns HTTP 401
2. SSEClient emits `.unauthorized` event
3. ViewModel displays "Session expired" message
4. `AppSession.shared.signOut()` called automatically
5. App returns to sign in screen
6. User can re-authenticate with Apple

---

## 4. Enhanced Settings with Sign Out & API Switcher

### Complete Settings View

**File:** `Features/Settings/AboutView.swift` (Replace entire file)

```swift
import SwiftUI

struct AboutView: View {
    @State private var aiOn = FeatureFlags.aiAssistEnabled
    @State private var apiHost: String = AppConfig.baseURL.absoluteString
    @State private var showSaved = false
    
    var body: some View {
        Form {
            Section(header: Text("Why not just use a generic assistant?")) {
                Text("""
We win on context, continuity, actions, safety, UX, and a data flywheel — not just answers.
Applied AI = capability + context + continuity + consequences.
""")
            }
            
            Section(header: Text("Privacy")) {
                Text("Local-first where possible. You control if AI is used. Export anytime.")
            }
            
            Section(header: Text("Features")) {
                Toggle("AI Assist Enabled", isOn: Binding(
                    get: { aiOn },
                    set: { aiOn = $0; FeatureFlags.aiAssistEnabled = $0 }
                ))
            }
            
            Section(header: Text("Account")) {
                Button(role: .destructive) {
                    AppSession.shared.signOut()
                } label: {
                    Label("Sign Out", systemImage: "rectangle.portrait.and.arrow.right")
                }
            }
            
            #if DEBUG
            Section(header: Text("Debug API Host")) {
                TextField("https://api.example.com", text: $apiHost)
                    .textInputAutocapitalization(.never)
                    .autocorrectionDisabled(true)
                    .keyboardType(.URL)
                
                HStack {
                    Button("Save") {
                        AppConfig.setAPIHostOverride(apiHost)
                        showSaved = true
                    }
                    
                    Button("Reset") {
                        AppConfig.resetAPIHost()
                        apiHost = AppConfig.baseURL.absoluteString
                    }
                }
                
                if showSaved {
                    Text("Saved. Restart app to ensure new host is used on all requests.")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }
                
                Text(AppConfig.baseURL.absoluteString)
                    .font(.footnote)
                    .foregroundStyle(.secondary)
            }
            #else
            Section(header: Text("API")) {
                Text(AppConfig.baseURL.absoluteString)
                    .font(.footnote)
                    .foregroundStyle(.secondary)
            }
            #endif
        }
        .navigationTitle("Settings")
    }
}
```

### Features

**Account Section:**
- ✅ Sign Out button (destructive role = red color)
- ✅ Icon for visual clarity
- ✅ Calls `AppSession.shared.signOut()`

**Debug Section (DEBUG builds only):**
- ✅ Text field for API host URL
- ✅ Save button to persist override
- ✅ Reset button to clear override
- ✅ Confirmation message after save
- ✅ Current effective URL displayed

**Release Builds:**
- Shows read-only API URL
- No ability to override (security)

---

## 5. Optional: 401 Handling for Non-SSE Requests

### Enhanced API Client

**File:** `Services/APIClient.swift`

Add helper method for 401 detection:

```swift
import Foundation

struct APIClient {
    var jwt: String?
    
    func makeRequest(path: String, method: String = "GET", body: Encodable? = nil) throws -> URLRequest {
        var req = URLRequest(url: AppConfig.baseURL.appendingPathComponent(path))
        req.httpMethod = method
        if let jwt { 
            req.addValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization") 
        }
        if let body {
            req.httpBody = try JSONEncoder().encode(AnyEncodable(body))
            req.addValue("application/json", forHTTPHeaderField: "Content-Type")
        }
        return req
    }
    
    // NEW: Helper for handling HTTP responses with auto-logout on 401
    static func handleHTTP(_ resp: HTTPURLResponse, data: Data?) throws {
        if resp.statusCode == 401 {
            Task { @MainActor in 
                AppSession.shared.signOut() 
            }
            throw URLError(.userAuthenticationRequired)
        }
        
        if !(200..<300).contains(resp.statusCode) {
            let msg = data.flatMap { String(data: $0, encoding: .utf8) } ?? "HTTP \(resp.statusCode)"
            throw NSError(domain: "api", code: resp.statusCode, userInfo: [NSLocalizedDescriptionKey: msg])
        }
    }
    
    struct AnyEncodable: Encodable {
        private let _encode: (Encoder) throws -> Void
        init(_ encodable: Encodable) { 
            _encode = encodable.encode 
        }
        func encode(to encoder: Encoder) throws { 
            try _encode(encoder) 
        }
    }
}
```

### Usage Example

If you add future non-streaming endpoints:

```swift
let client = APIClient(jwt: session.jwt)
let req = try client.makeRequest(path: "/v1/some/endpoint", method: "POST", body: myData)
let (data, resp) = try await URLSession.shared.data(for: req)

// Handle response with automatic 401 logout
if let http = resp as? HTTPURLResponse {
    try APIClient.handleHTTP(http, data: data)
}

// Process successful response
let result = try JSONDecoder().decode(MyResponse.self, from: data)
```

---

## 6. Testing & Verification

### Test Sign Out

1. **Run app** and sign in with Apple
2. **Navigate** to Settings tab
3. **Tap** "Sign Out" button
4. **Verify**: 
   - Returns to sign in screen
   - JWT cleared from Keychain
   - User ID cleared from session

### Test 401 Auto-Logout

**Backend Setup** (temporary):

```bash
# In backend .env, set very short JWT TTL
JWT_TTL_MINUTES=1

# Redeploy
docker compose up -d --build
```

**iOS Testing:**

1. Sign in with Apple (JWT valid for 1 minute)
2. Wait 2 minutes (JWT expires)
3. Tap "Plan Week" in Meals
4. **Verify**:
   - Status shows "Session expired. Please sign in again."
   - App automatically returns to sign in screen
   - No crash or hang

**Restore Backend:**

```bash
# Reset to default 24 hours
JWT_TTL_MINUTES=1440

# Redeploy
docker compose up -d --build
```

### Test API Host Switcher (DEBUG Only)

1. **Build** in Debug configuration
2. **Navigate** to Settings
3. **See** "Debug API Host" section
4. **Enter** staging URL: `https://staging.yourapp.com`
5. **Tap** "Save"
6. **See** confirmation message
7. **Force quit** and relaunch app
8. **Verify** requests go to staging (check Xcode Network tab)
9. **Tap** "Reset" to return to default
10. **Relaunch** and verify production URL used

### Test Release Build

1. **Build** in Release configuration
2. **Navigate** to Settings
3. **Verify**: 
   - No "Debug API Host" section
   - Only read-only "API" section shows
   - Sign Out button still present

---

## 7. Architecture & Flow Diagrams

### Sign Out Flow

```
User taps "Sign Out"
    ↓
AppSession.shared.signOut()
    ↓
Clear userId from memory
Clear jwt from memory
Set isAuthenticated = false
    ↓
Remove "userId" from Keychain
Remove "jwt" from Keychain
    ↓
@Published properties update
    ↓
SwiftUI observes isAuthenticated = false
    ↓
App returns to SignInWithAppleButtonView
```

### 401 Auto-Logout Flow

```
User action (Plan Week, etc.)
    ↓
SSEClient POST with JWT
    ↓
Backend JWT middleware verifies token
    ↓
JWT expired → Backend returns HTTP 401
    ↓
SSEClient detects statusCode == 401
    ↓
Emits .unauthorized event
    ↓
ViewModel receives event
    ↓
Sets status = "Session expired..."
Calls AppSession.shared.signOut()
    ↓
Keychain cleared, session reset
    ↓
App returns to sign in screen
```

### API Host Override Flow

```
DEBUG Build + Settings
    ↓
User enters custom URL
    ↓
Taps "Save"
    ↓
AppConfig.setAPIHostOverride(url)
    ↓
UserDefaults.standard.set(url, "apiHostOverride")
    ↓
App relaunch
    ↓
AppConfig.baseURL computed property
    ↓
Checks UserDefaults for override
    ↓
Override exists → Returns override URL
    ↓
All API requests use override URL
```

---

## 8. User Experience Improvements

### Clear Feedback

| Scenario | Message | Action |
|----------|---------|--------|
| Manual sign out | (no message) | Returns to sign in immediately |
| JWT expired | "Session expired. Please sign in again." | Auto sign out + return to sign in |
| Network error | "Error: The Internet connection appears to be offline" | Stays on current screen, retry possible |
| Backend error | "Error: HTTP 500" | Stays on current screen |

### Developer Experience

**API Switcher Benefits:**
- Test staging without rebuilding
- Quick environment switching
- No need for multiple build schemes
- Safe (DEBUG only, can't ship to production)

**Testing Scenarios:**
```swift
// Test different environments quickly
Production:  https://api.yourapp.com
Staging:     https://staging.yourapp.com
Dev:         https://dev.yourapp.com
Local:       http://192.168.1.5:8000
```

---

## 9. Security Considerations

### Sign Out Security

**What's cleared:**
- ✅ JWT from Keychain
- ✅ User ID from Keychain
- ✅ Session state in memory

**What's NOT cleared:**
- Feature flags (intentional - user preferences)
- Cached data (future: add clear cache on sign out)

### API Override Security

**Protection:**
- ✅ `#if DEBUG` preprocessor - physically removed from Release builds
- ✅ UserDefaults (not secure) acceptable since DEBUG only
- ✅ Cannot ship to App Store with override capability

**Warning:**
Never make API override available in production builds. This could:
- Allow MITM attacks
- Expose user data to malicious servers
- Bypass certificate pinning (if implemented)

### 401 Handling Security

**Benefits:**
- Prevents stale token usage
- Forces re-authentication
- Protects against token theft
- Immediate logout on compromise

**Considerations:**
- Auto-logout is destructive (user loses unsaved state)
- Could be triggered by network issues (mitigated by specific 401 check)
- Should log out even if user is mid-interaction (correct behavior)

---

## 10. Troubleshooting

### Sign Out Doesn't Work

**Problem:** Tapping Sign Out does nothing or app doesn't return to sign in

**Solutions:**
- Verify `AppSession.shared.signOut()` is called
- Check `@Published var isAuthenticated` updates to `false`
- Verify `ParentingAssistantApp.swift` observes `session.isAuthenticated`
- Check for crashes in Xcode console

### 401 Not Detected

**Problem:** Expired JWT doesn't trigger auto-logout

**Solutions:**
- Verify backend returns HTTP 401 (not 403 or 500)
- Check `SSEClient` detects `statusCode == 401`
- Ensure `.unauthorized` case added to all ViewModels
- Test with very short JWT TTL (1 minute)

### API Override Doesn't Work

**Problem:** Saved API host not used

**Solutions:**
- Verify you're running DEBUG build
- Force quit and relaunch app (not just rebuild)
- Check UserDefaults: `defaults read com.yourcompany.ParentingAssistant`
- Print `AppConfig.baseURL` in console

### Can't Test 401 Flow

**Problem:** JWT never expires during testing

**Solutions:**
```bash
# Backend: Set 1-minute TTL
JWT_TTL_MINUTES=1
docker compose up -d --build

# iOS: Sign in, wait 2 minutes, test
# Restore after testing:
JWT_TTL_MINUTES=1440
docker compose up -d --build
```

---

## Summary

✅ **Sign Out:**
- Manual sign out button in Settings
- Clears JWT and user ID from Keychain
- Returns to sign in screen
- Destructive role (red button)

✅ **401 Auto-Logout:**
- Detects HTTP 401 in SSE streams
- Shows "Session expired" message
- Automatically signs out user
- Handles expired JWTs gracefully

✅ **API Host Switcher (DEBUG):**
- Runtime API host override
- Persistent across launches
- Reset to default capability
- Confirmation message on save

✅ **API Client Enhancement:**
- 401 handling for non-SSE requests
- Automatic logout on auth failure
- Error message clarity

---

## Files Modified

### Modified (5 files):
- `Config/AppConfig.swift` - Runtime API host override
- `Services/SSEClient.swift` - 401 detection and `.unauthorized` event
- `Features/Meals/MealsView.swift` - Auto-logout on 401
- `Features/Chores/ChoresView.swift` - Auto-logout on 401
- `Features/Routines/RoutinesView.swift` - Auto-logout on 401
- `Features/Settings/AboutView.swift` - Sign out button + API switcher
- `Services/APIClient.swift` - 401 handler for non-SSE requests

### No Changes Needed:
- `AppState/AppSession.swift` - Sign out already implemented in Step 7
- Other ViewModels - Only streaming VMs need 401 handling

---

## Testing Checklist

After completing Step 10.1:

- [ ] Sign Out button visible in Settings
- [ ] Sign Out clears JWT from Keychain
- [ ] Sign Out returns to sign in screen
- [ ] Short JWT TTL (1 min) triggers auto-logout
- [ ] "Session expired" message appears on 401
- [ ] App automatically returns to sign in on 401
- [ ] No crash when JWT expires mid-stream
- [ ] DEBUG: API Host switcher visible
- [ ] DEBUG: Can save custom API host
- [ ] DEBUG: Can reset to default host
- [ ] DEBUG: Override persists across launches
- [ ] RELEASE: API switcher not visible
- [ ] RELEASE: Only read-only API display

---

## Production Readiness

Your iOS app now has:

- ✅ **Complete auth lifecycle**: Sign in + Sign out
- ✅ **Session management**: JWT expiration handling
- ✅ **Developer tools**: API host switcher for testing
- ✅ **User feedback**: Clear messages for auth states
- ✅ **Security**: Automatic logout on token expiry

### Ready for:
- TestFlight beta testing
- App Store submission
- Production deployment
- Multi-environment testing (staging/prod)

---

## Next Steps

**Step 11** (Backend) will add:
- Observability & monitoring dashboards
- Log aggregation and analysis
- Error tracking and alerting
- Performance metrics
- Cost tracking
- Uptime monitoring

---

**Project Status:** ✅ Complete auth lifecycle with production-ready session management!

Built with Claude Code 🤖



