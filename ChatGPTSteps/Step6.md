# Step 6: iOS App - Auth + SSE + Meals UI

This step scaffolds the native iOS app using SwiftUI with Sign in with Apple authentication, an SSE client for real-time streaming, and the first Meals flow that renders meal plans and grocery lists.

## Overview

In this step, we'll:

- Build a SwiftUI iOS app (iOS 17+)
- Implement Sign in with Apple authentication
- Create an SSE client for `/v1/assist/stream`
- Build the Meals UI with real-time streaming
- Display meal plans and grocery lists
- Store credentials securely in Keychain
- Connect to the backend API

---

## 1. Project Scaffolding

### Project Structure

Create a SwiftUI app with **Bundle ID**: `com.yourcompany.ParentingAssistant`

**Target iOS:** 17.0+

```
ParentingAssistant/
├── ParentingAssistantApp.swift
├── Config/
│   └── AppConfig.swift
├── Services/
│   ├── Keychain.swift
│   ├── AuthService.swift
│   ├── APIClient.swift
│   └── SSEClient.swift
├── Models/
│   ├── UserModels.swift
│   └── MealsModels.swift
├── Features/
│   ├── Auth/
│   │   └── SignInWithAppleButtonView.swift
│   ├── Meals/
│   │   ├── MealsView.swift
│   │   ├── GroceryListView.swift
│   │   └── MealPlanCard.swift
│   └── Settings/
│       └── AboutView.swift
└── AppState/
    └── AppSession.swift
```

---

## 2. Configuration

### App Configuration

**File:** `Config/AppConfig.swift`

```swift
import Foundation

enum AppConfig {
    /// Point to your local or deployed API. For iOS simulator, use Mac host IP if needed.
    static var baseURL: URL = URL(string: "http://localhost:8000")!

    static let sseAssistPath = "/v1/assist/stream"
    static let usersUpsertPath = "/v1/users/upsert"
    static let householdsUpsertPath = "/v1/households/upsert"
    static let householdsGetPath = "/v1/households/by_user"
}
```

> **Note:** For real device testing, update `baseURL` to your Mac's LAN IP (e.g., `http://192.168.1.x:8000`)

---

## 3. Secure Storage

### Keychain Helper

**File:** `Services/Keychain.swift`

```swift
import Foundation
import Security

enum Keychain {
    static func set(_ value: Data, for key: String) -> Bool {
        let query: [String: Any] = [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrAccount as String: key,
            kSecValueData as String: value
        ]
        SecItemDelete(query as CFDictionary)
        return SecItemAdd(query as CFDictionary, nil) == errSecSuccess
    }

    static func get(_ key: String) -> Data? {
        let query: [String: Any] = [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrAccount as String: key,
            kSecReturnData as String: true,
            kSecMatchLimit as String: kSecMatchLimitOne
        ]
        var out: AnyObject?
        let status = SecItemCopyMatching(query as CFDictionary, &out)
        if status == errSecSuccess { return out as? Data }
        return nil
    }

    static func remove(_ key: String) {
        let query: [String: Any] = [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrAccount as String: key
        ]
        SecItemDelete(query as CFDictionary)
    }
}
```

---

## 4. App State Management

### Session State

**File:** `AppState/AppSession.swift`

```swift
import Foundation
import Combine

@MainActor
final class AppSession: ObservableObject {
    @Published var isAuthenticated: Bool = false
    @Published var userId: Int?
    @Published var jwt: String?

    static let shared = AppSession()

    private init() {
        if let data = Keychain.get("jwt"), let token = String(data: data, encoding: .utf8) {
            self.jwt = token
            self.isAuthenticated = true
        }
        if let data = Keychain.get("userId"), let s = String(data: data, encoding: .utf8), let id = Int(s) {
            self.userId = id
        }
    }

    func signIn(userId: Int, jwt: String) {
        self.userId = userId
        self.jwt = jwt
        self.isAuthenticated = true
        Keychain.set(Data("\(userId)".utf8), for: "userId")
        Keychain.set(Data(jwt.utf8), for: "jwt")
    }

    func signOut() {
        self.userId = nil
        self.jwt = nil
        self.isAuthenticated = false
        Keychain.remove("userId")
        Keychain.remove("jwt")
    }
}
```

---

## 5. Authentication Service

### Sign in with Apple

**File:** `Services/AuthService.swift`

```swift
import Foundation
import AuthenticationServices

struct UpsertUserIn: Codable {
    let apple_sub: String
}

struct UserOut: Codable {
    let id: Int
    let apple_sub: String
}

@MainActor
final class AuthService: NSObject, ASAuthorizationControllerDelegate, ASAuthorizationControllerPresentationContextProviding {
    private var continuation: CheckedContinuation<(userId: Int, jwt: String), Error>?

    func signInWithApple() async throws -> (userId: Int, jwt: String) {
        return try await withCheckedThrowingContinuation { cont in
            self.continuation = cont
            let provider = ASAuthorizationAppleIDProvider()
            let request = provider.createRequest()
            request.requestedScopes = [.fullName, .email]

            let controller = ASAuthorizationController(authorizationRequests: [request])
            controller.delegate = self
            controller.presentationContextProvider = self
            controller.performRequests()
        }
    }

    func presentationAnchor(for controller: ASAuthorizationController) -> ASPresentationAnchor {
        return UIApplication.shared.connectedScenes
            .compactMap { $0 as? UIWindowScene }
            .first?.keyWindow ?? UIWindow()
    }

    func authorizationController(controller: ASAuthorizationController, didCompleteWithAuthorization authorization: ASAuthorization) {
        Task {
            do {
                guard let credential = authorization.credential as? ASAuthorizationAppleIDCredential,
                      let user = credential.user as String? else {
                    throw NSError(domain: "auth", code: 1, userInfo: [NSLocalizedDescriptionKey: "Missing Apple credential"])
                }

                // In a real app, send identityToken to backend for verification.
                let appleSub = user

                // Upsert user on backend
                let input = UpsertUserIn(apple_sub: appleSub)
                let url = AppConfig.baseURL.appendingPathComponent(AppConfig.usersUpsertPath)
                var req = URLRequest(url: url)
                req.httpMethod = "POST"
                req.addValue("application/json", forHTTPHeaderField: "Content-Type")
                req.httpBody = try JSONEncoder().encode(input)

                let (data, resp) = try await URLSession.shared.data(for: req)
                guard (resp as? HTTPURLResponse)?.statusCode == 200 else {
                    throw NSError(domain: "auth", code: 2, userInfo: [NSLocalizedDescriptionKey: "Upsert failed"])
                }

                let u = try JSONDecoder().decode(UserOut.self, from: data)

                // For now, we fabricate a local JWT placeholder (your backend can mint a real JWT later).
                let fakeJWT = "local-demo-jwt-user-\(u.id)"

                continuation?.resume(returning: (userId: u.id, jwt: fakeJWT))
                continuation = nil
            } catch {
                continuation?.resume(throwing: error)
                continuation = nil
            }
        }
    }

    func authorizationController(controller: ASAuthorizationController, didCompleteWithError error: Error) {
        continuation?.resume(throwing: error)
        continuation = nil
    }
}
```

---

## 6. API Client

### Generic API Client

**File:** `Services/APIClient.swift`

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

---

## 7. SSE Client for Streaming

### Server-Sent Events Client

**File:** `Services/SSEClient.swift`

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
    case unknown(String, Data)

    static func == (lhs: SSEEvent, rhs: SSEEvent) -> Bool {
        switch (lhs, rhs) {
        case (.token(let a), .token(let b)): return a == b
        case (.refusal(let a), .refusal(let b)): return a == b
        case (.done(let a), .done(let b)): return a == b
        default: return false
        }
    }
}

final class SSEClient: NSObject, URLSessionDataDelegate {
    private var onEvent: ((SSEEvent) -> Void)?

    func postStream<T: Encodable>(path: String, body: T, jwt: String?, onEvent: @escaping (SSEEvent) -> Void) {
        self.onEvent = onEvent

        var req = URLRequest(url: AppConfig.baseURL.appendingPathComponent(path))
        req.httpMethod = "POST"
        req.addValue("application/json", forHTTPHeaderField: "Content-Type")
        req.addValue("text/event-stream", forHTTPHeaderField: "Accept")
        if let jwt {
            req.addValue("Bearer \(jwt)", forHTTPHeaderField: "Authorization")
        }
        req.httpBody = try? JSONEncoder().encode(body)

        let session = URLSession(configuration: .default, delegate: self, delegateQueue: nil)
        let task = session.dataTask(with: req)
        task.resume()
    }

    // Basic EventSource parsing: expect lines like: {"event": "...", "data": ...}
    func urlSession(_ session: URLSession, dataTask: URLSessionDataTask, didReceive data: Data) {
        guard let text = String(data: data, encoding: .utf8) else { return }

        // Split by newlines and look for JSON objects
        for line in text.split(separator: "\n") {
            let trimmed = line.trimmingCharacters(in: .whitespaces)
            guard let d = trimmed.data(using: .utf8) else { continue }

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
                default:
                    onEvent?(.unknown(ev, d))
                }
            }
        }
    }
}
```

---

## 8. Data Models

### User Models

**File:** `Models/UserModels.swift`

```swift
import Foundation

struct HouseholdPrefs: Codable {
    var adults: Int = 2
    var kidsAges: [Int] = []
    var allergies: [String] = []
    var cuisines: [String] = []
}
```

### Meals Models

**File:** `Models/MealsModels.swift`

```swift
import Foundation

struct GroceryItem: Identifiable, Hashable, Codable {
    let id = UUID()
    var name: String
    var aisle: String
}

struct GroceryAisleGroup: Identifiable, Hashable {
    let id = UUID()
    var aisle: String
    var items: [GroceryItem]
}

struct MealsFinalPayload: Codable {
    var query: String
    var plan_text: String
    var grocery: Grocery

    struct Grocery: Codable {
        var aisles: [String: [GroceryItem]]
    }
}
```

---

## 9. Authentication UI

### Sign In View

**File:** `Features/Auth/SignInWithAppleButtonView.swift`

```swift
import SwiftUI
import AuthenticationServices

struct SignInWithAppleButtonView: View {
    @StateObject private var session = AppSession.shared
    private let auth = AuthService()

    var body: some View {
        VStack(spacing: 24) {
            Spacer()

            Text("Parenting Assistant")
                .font(.largeTitle.bold())

            Text("Sign in to save your family profile and plans.")
                .foregroundStyle(.secondary)

            SignInWithAppleButton(.continue) { _ in } onCompletion: { _ in }
                .frame(height: 50)
                .onTapGesture {
                    Task {
                        do {
                            let result = try await auth.signInWithApple()
                            session.signIn(userId: result.userId, jwt: result.jwt)
                        } catch {
                            print("Sign in error", error.localizedDescription)
                        }
                    }
                }
                .padding(.horizontal, 24)

            Spacer()

            Text("We never share your data without consent.")
                .font(.footnote).foregroundStyle(.secondary)
        }
        .padding()
    }
}
```

---

## 10. Meals Feature

### Meal Plan Card

**File:** `Features/Meals/MealPlanCard.swift`

```swift
import SwiftUI

struct MealPlanCard: View {
    let text: String

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("Weekly Plan")
                .font(.headline)

            Text(text.isEmpty ? "No plan yet." : text)
                .font(.body)
                .lineLimit(nil)
        }
        .padding()
        .background(.thinMaterial, in: RoundedRectangle(cornerRadius: 16))
        .shadow(radius: 1)
    }
}
```

### Grocery List View

**File:** `Features/Meals/GroceryListView.swift`

```swift
import SwiftUI

struct GroceryListView: View {
    let groups: [GroceryAisleGroup]

    var body: some View {
        List {
            ForEach(groups) { g in
                Section(header: Text(g.aisle.capitalized)) {
                    ForEach(g.items) { it in
                        Text(it.name.capitalized)
                    }
                }
            }
        }
        .navigationTitle("Grocery List")
    }
}
```

### Meals View with Streaming

**File:** `Features/Meals/MealsView.swift`

```swift
import SwiftUI

struct AssistRequest: Codable {
    let user_id: Int
    let goal: String
    let mode: String
}

@MainActor
final class MealsVM: ObservableObject {
    @Published var planText: String = ""
    @Published var groups: [GroceryAisleGroup] = []
    @Published var streaming: Bool = false
    @Published var status: String = ""

    private let sse = SSEClient()

    func startPlanning(userId: Int, jwt: String?) {
        guard !streaming else { return }
        streaming = true
        planText = ""
        groups = []
        status = "Starting…"

        let body = AssistRequest(
            user_id: userId,
            goal: "Plan dinners next week kid-friendly, avoid nuts",
            mode: "meals"
        )

        sse.postStream(path: AppConfig.sseAssistPath, body: body, jwt: jwt) { [weak self] ev in
            Task { @MainActor in
                guard let self = self else { return }

                switch ev {
                case .token(let t):
                    self.status = t

                case .final(let data):
                    // decode into MealsFinalPayload
                    if let json = try? JSONSerialization.data(withJSONObject: data),
                       let payload = try? JSONDecoder().decode(MealsFinalPayload.self, from: json) {
                        self.planText = payload.plan_text

                        // Convert dict aisles -> groups
                        var out: [GroceryAisleGroup] = []
                        for (aisle, items) in payload.grocery.aisles {
                            out.append(GroceryAisleGroup(aisle: aisle, items: items))
                        }
                        self.groups = out.sorted { $0.aisle < $1.aisle }
                    }
                    self.streaming = false
                    self.status = "Done"

                case .refusal(let msg):
                    self.planText = "Refusal: \(msg)"
                    self.streaming = false
                    self.status = "Refused"

                case .done:
                    self.streaming = false

                case .context, .toolCall, .toolResult, .unknown:
                    break
                }
            }
        }
    }
}

struct MealsView: View {
    @StateObject private var vm = MealsVM()
    @StateObject private var session = AppSession.shared
    @State private var showList = false

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    HStack {
                        Text("Meals").font(.largeTitle.bold())
                        Spacer()

                        Button {
                            if let uid = session.userId {
                                vm.startPlanning(userId: uid, jwt: session.jwt)
                            }
                        } label: {
                            HStack {
                                Image(systemName: vm.streaming ? "bolt.fill" : "wand.and.stars")
                                Text(vm.streaming ? "Planning…" : "Plan Week")
                            }
                        }
                        .buttonStyle(.borderedProminent)
                        .disabled(vm.streaming || session.userId == nil)
                    }

                    if !vm.status.isEmpty {
                        Text(vm.status).font(.subheadline).foregroundStyle(.secondary)
                    }

                    MealPlanCard(text: vm.planText)

                    if !vm.groups.isEmpty {
                        Button {
                            showList = true
                        } label: {
                            Label("Open Grocery List", systemImage: "cart")
                        }
                        .buttonStyle(.bordered)
                    }
                }
                .padding()
            }
            .navigationDestination(isPresented: $showList) {
                GroceryListView(groups: vm.groups)
            }
        }
    }
}
```

---

## 11. Settings

### About View

**File:** `Features/Settings/AboutView.swift`

```swift
import SwiftUI

struct AboutView: View {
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
        }
        .navigationTitle("About")
    }
}
```

---

## 12. App Entry Point

### Main App

**File:** `ParentingAssistantApp.swift`

```swift
import SwiftUI

@main
struct ParentingAssistantApp: App {
    @StateObject private var session = AppSession.shared

    var body: some Scene {
        WindowGroup {
            Group {
                if session.isAuthenticated && session.userId != nil {
                    TabView {
                        MealsView()
                            .tabItem { Label("Meals", systemImage: "fork.knife") }

                        AboutView()
                            .tabItem { Label("Settings", systemImage: "gearshape") }
                    }
                } else {
                    SignInWithAppleButtonView()
                }
            }
        }
    }
}
```

---

## 13. Xcode Configuration

### Required Capabilities

1. **Sign in with Apple**

   - Go to **Signing & Capabilities** tab
   - Click **+ Capability**
   - Add **Sign in with Apple**

2. **Bundle Identifier**

   - Set to `com.yourcompany.ParentingAssistant`
   - Register with Apple Developer Program

3. **Info.plist**
   - No special keys required beyond defaults for Sign in with Apple

### Networking Configuration

**For Simulator:**

- Use `http://127.0.0.1:8000` or `http://localhost:8000`

**For Real Device:**

- Update `AppConfig.baseURL` to your Mac's LAN IP
- Example: `http://192.168.1.x:8000`
- Ensure your Mac and device are on the same network
- Consider App Transport Security settings for HTTP (development only)

---

## 14. Running the App

### Backend Setup

First, ensure your backend is running (from Step 5):

```bash
# In parenting-assistant-platform directory
docker compose up -d --build
docker compose exec api alembic upgrade head
docker compose exec api python -m scripts.seed_context
docker compose exec api python -m gateway.rag.ingest
```

Verify backend health:

```bash
curl -s http://localhost:8000/v1/health
```

### iOS App Setup

1. **Open in Xcode**

   - Open `ParentingAssistant.xcodeproj`
   - Select iOS Simulator (iPhone 15 Pro recommended)

2. **Build and Run**

   - Click the Play button or press `⌘R`
   - Wait for app to launch

3. **Test Authentication**

   - Tap "Sign in with Apple" button
   - Accept the authentication prompt
   - App should transition to tab view

4. **Test Meals Flow**
   - Navigate to **Meals** tab
   - Tap **Plan Week** button
   - Watch status updates stream in real-time
   - View the generated meal plan
   - Tap **Open Grocery List**
   - Browse consolidated groceries by aisle

### Expected Behavior

**Sign In Flow:**

1. Sign in with Apple button appears
2. User taps button
3. Apple authentication prompt shows
4. User authenticates
5. App creates user via `/v1/users/upsert`
6. App stores JWT and userId in Keychain
7. Tab view appears

**Meals Flow:**

1. User taps "Plan Week"
2. Status shows "Starting…"
3. Status updates to "Planning..." (token events)
4. Final plan text appears in card
5. Grocery list button becomes visible
6. Status shows "Done"
7. User taps grocery list
8. Items grouped by aisle display

---

## 15. Troubleshooting

### Authentication Issues

**Problem:** Sign in with Apple doesn't work

**Solutions:**

- Verify "Sign in with Apple" capability is enabled
- Check bundle identifier matches Apple Developer configuration
- Ensure you're running on device or simulator with Apple ID signed in
- Review Xcode console for authentication errors

### Network Connection Issues

**Problem:** Cannot reach backend API

**Solutions:**

- Verify backend is running: `curl http://localhost:8000/v1/health`
- Check `AppConfig.baseURL` matches your backend URL
- For device testing, use Mac's LAN IP, not localhost
- Verify firewall isn't blocking port 8000
- Check that docker compose is actually running the API

### SSE Streaming Issues

**Problem:** Streaming doesn't show updates

**Solutions:**

- Check Network tab in Xcode console for request details
- Verify JWT is being sent in Authorization header
- Ensure backend SSE endpoint returns proper event format
- Check that `userId` is set in session
- Review backend logs for errors

### Grocery List Not Showing

**Problem:** Plan appears but no grocery button

**Solutions:**

- Verify `final` event contains `grocery.aisles` data
- Check JSON decoding in `MealsVM.startPlanning`
- Ensure backend returns proper grocery structure
- Review `MealsFinalPayload` structure matches backend

---

## Summary

✅ SwiftUI iOS app with modern architecture  
✅ Sign in with Apple authentication  
✅ Secure Keychain storage for credentials  
✅ SSE client for real-time streaming  
✅ Meals UI with meal plan cards  
✅ Grocery list grouped by aisle  
✅ Reactive state management with Combine  
✅ Clean separation of concerns (MVVM-ish)  
✅ Tab-based navigation  
✅ About/Settings screen

## Architecture Highlights

### Authentication Flow

- **Apple Sign In**: Native iOS authentication
- **Backend Upsert**: Creates/retrieves user record
- **JWT Storage**: Secure Keychain persistence
- **Session State**: Reactive `@Published` properties

### Networking Layer

- **APIClient**: Generic REST API wrapper
- **SSEClient**: Server-Sent Events streaming
- **URLSession**: Native networking stack
- **JSON Encoding/Decoding**: Type-safe Codable models

### UI Architecture

- **SwiftUI**: Declarative UI framework
- **MVVM**: ViewModel pattern for business logic
- **ObservableObject**: Reactive state management
- **NavigationStack**: Modern navigation API

### Data Flow

```
User Action
    ↓
ViewModel
    ↓
SSEClient → Backend API
    ↓
Event Stream
    ↓
ViewModel (@Published)
    ↓
SwiftUI View (auto-update)
```

---

## Next Steps

**Step 7** (Step 6.1) will add:

- **Household Preferences screen** to edit kids' ages, allergies, cuisines
- **POST /households/upsert** integration
- **Chores & Routines tabs** with local notifications
- **Error toasts** with retry/backoff in SSEClient
- **Feature flags** for "AI Assist off / local heuristics"
- **Pull-to-refresh** on meals view
- **Loading skeletons** for better UX

---

## Development Tips

### Hot Reloading

- SwiftUI Previews for rapid iteration
- Use `#Preview` macro for component previews
- Test individual views in isolation

### Debugging

- Use `print()` statements in ViewModel
- Xcode Network debugging for API calls
- View Hierarchy debugger for layout issues
- Instruments for performance profiling

### Testing Strategy

- Unit tests for ViewModels
- Integration tests for API client
- UI tests for critical flows
- Manual testing on real devices

### Code Organization

- Keep ViewModels separate from Views
- Use enums for configuration constants
- Leverage Swift's type system
- Follow SwiftUI best practices
