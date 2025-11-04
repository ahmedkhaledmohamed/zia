# Step 7: Chores + Routines + Notifications + Robust SSE

This step extends the iOS app with Chores and Routines tabs, local notification scheduling, improved SSE error handling with retry logic, and feature flags for AI assist control.

## Overview

In this step, we'll:
- Add Chores planning tab with notification scheduling
- Add Routines design tab with step-by-step guidance
- Implement robust SSE client with cancel, retry, and backoff
- Add local notification support
- Create feature flags for AI assist toggle
- Improve error handling across all streaming flows

---

## 1. New Data Models

### Chores Models

**File:** `Models/ChoresModels.swift`

```swift
import Foundation

struct ChoreOccurrence: Identifiable, Codable, Hashable {
    let id = UUID()
    var name: String
    var at: Date
}

struct ChoresFinalPayload: Codable {
    var summary: String
    var occurrences: [ChoreOccurrence]
}
```

### Routines Models

**File:** `Models/RoutinesModels.swift`

```swift
import Foundation

struct RoutineStep: Identifiable, Codable, Hashable {
    let id = UUID()
    var title: String
    var duration_min: Int?
    var note: String?
}

struct RoutineFinalPayload: Codable {
    var age: Int
    var steps: [RoutineStep]
}
```

---

## 2. Enhanced SSE Client

### Improved SSE with Cancel, Retry & Error Handling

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
    case unknown(String, Data)
    
    static func == (lhs: SSEEvent, rhs: SSEEvent) -> Bool {
        switch (lhs, rhs) {
        case (.token(let a), .token(let b)): return a == b
        case (.refusal(let a), .refusal(let b)): return a == b
        case (.done(let a), .done(let b)): return a == b
        case (.error(let a), .error(let b)): return a == b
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
                } else if let http = resp as? HTTPURLResponse, http.statusCode >= 400 {
                    self.onEvent?(.error("HTTP \(http.statusCode)"))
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

### Key Improvements

- **Cancel support**: `cancel()` method stops streaming immediately
- **Retry logic**: Up to 3 attempts with exponential backoff (1s, 4s, 9s)
- **Error events**: New `.error()` case for network failures
- **HTTP errors**: Detects and reports 4xx/5xx status codes
- **Auto-cleanup**: Cancels on `done` event

---

## 3. Local Notifications Service

### Notification Helper

**File:** `Services/Notifications.swift`

```swift
import Foundation
import UserNotifications

enum Notifier {
    static func requestPermission() async -> Bool {
        let center = UNUserNotificationCenter.current()
        let granted = try? await center.requestAuthorization(options: [.alert, .sound, .badge])
        return granted ?? false
    }
    
    static func schedule(title: String, at date: Date, id: String? = nil) {
        let content = UNMutableNotificationContent()
        content.title = title
        content.sound = .default
        
        let comps = Calendar.current.dateComponents([.year,.month,.day,.hour,.minute], from: date)
        let trigger = UNCalendarNotificationTrigger(dateMatching: comps, repeats: false)
        let request = UNNotificationRequest(
            identifier: id ?? UUID().uuidString, 
            content: content, 
            trigger: trigger
        )
        
        UNUserNotificationCenter.current().add(request)
    }
}
```

### Features

- **Permission request**: Asks user for notification permissions
- **Scheduling**: Creates local notifications for specific dates/times
- **Calendar-based**: Uses `UNCalendarNotificationTrigger` for precision
- **Sound & badge**: Includes default notification sound

---

## 4. Chores Feature

### Chores View with Planning & Notifications

**File:** `Features/Chores/ChoresView.swift`

```swift
import SwiftUI

struct AssistChoresRequest: Codable { 
    let user_id: Int
    let goal: String
    let mode: String 
}

@MainActor
final class ChoresVM: ObservableObject {
    @Published var summary: String = ""
    @Published var items: [ChoreOccurrence] = []
    @Published var streaming = false
    @Published var status = ""
    
    private let sse = SSEClient()
    
    func plan(userId: Int, jwt: String?) {
        guard !streaming else { return }
        streaming = true
        status = "Planning…"
        summary = ""
        items = []
        
        let body = AssistChoresRequest(
            user_id: userId, 
            goal: "Set a 2-week tidy routine at 6pm weekdays", 
            mode: "chores"
        )
        
        sse.postStream(path: AppConfig.sseAssistPath, body: body, jwt: jwt) { [weak self] ev in
            Task { @MainActor in
                guard let self = self else { return }
                
                switch ev {
                case .token(let t): 
                    self.status = t
                    
                case .final(let data):
                    if let json = try? JSONSerialization.data(withJSONObject: data),
                       let payload = try? JSONDecoder().decode(ChoresFinalPayload.self, from: json) {
                        self.summary = payload.summary
                        self.items = payload.occurrences
                    }
                    self.streaming = false
                    self.status = "Done"
                    
                case .refusal(let msg):
                    self.summary = "Refusal: \(msg)"
                    self.streaming = false
                    self.status = "Refused"
                    
                case .error(let e):
                    self.status = "Error: \(e)"
                    self.streaming = false
                    
                case .done: 
                    self.streaming = false
                    
                default: 
                    break
                }
            }
        }
    }
    
    func scheduleAll() {
        for oc in items { 
            Notifier.schedule(title: oc.name, at: oc.at) 
        }
    }
}

struct ChoresView: View {
    @StateObject private var vm = ChoresVM()
    @StateObject private var session = AppSession.shared
    
    var body: some View {
        NavigationStack {
            List {
                if !vm.summary.isEmpty {
                    Section("Plan") { 
                        Text(vm.summary) 
                    }
                }
                
                Section("Occurrences") {
                    ForEach(vm.items) { it in
                        HStack {
                            Text(it.name)
                            Spacer()
                            Text(it.at.formatted(date: .abbreviated, time: .shortened))
                                .foregroundStyle(.secondary)
                        }
                    }
                }
            }
            .navigationTitle("Chores")
            .toolbar {
                ToolbarItemGroup(placement: .navigationBarTrailing) {
                    Button {
                        if let id = session.userId { 
                            vm.plan(userId: id, jwt: session.jwt) 
                        }
                    } label: { 
                        Label("Plan", systemImage: vm.streaming ? "bolt.fill" : "calendar.badge.plus") 
                    }
                    .disabled(vm.streaming || session.userId == nil)
                    
                    Button {
                        Task { 
                            _ = await Notifier.requestPermission()
                            vm.scheduleAll() 
                        }
                    } label: { 
                        Label("Notify", systemImage: "bell.badge") 
                    }
                    .disabled(vm.items.isEmpty)
                }
            }
        }
    }
}
```

### Features

- **Stream planning**: Calls `/v1/assist/stream` with `mode: "chores"`
- **Schedule notifications**: "Notify" button schedules all occurrences
- **Error handling**: Displays errors and retry attempts
- **Date formatting**: Shows dates in abbreviated format with time

---

## 5. Routines Feature

### Routines View with Step-by-Step Design

**File:** `Features/Routines/RoutinesView.swift`

```swift
import SwiftUI

struct AssistRoutineRequest: Codable { 
    let user_id: Int
    let goal: String
    let mode: String 
}

@MainActor
final class RoutinesVM: ObservableObject {
    @Published var steps: [RoutineStep] = []
    @Published var status = ""
    @Published var streaming = false
    
    private let sse = SSEClient()
    
    func design(userId: Int, jwt: String?) {
        guard !streaming else { return }
        streaming = true
        status = "Designing…"
        steps = []
        
        let body = AssistRoutineRequest(
            user_id: userId, 
            goal: "Bedtime in 20 minutes, calm and screen-free", 
            mode: "routines"
        )
        
        sse.postStream(path: AppConfig.sseAssistPath, body: body, jwt: jwt) { [weak self] ev in
            Task { @MainActor in
                guard let self = self else { return }
                
                switch ev {
                case .token(let t): 
                    self.status = t
                    
                case .final(let data):
                    if let json = try? JSONSerialization.data(withJSONObject: data),
                       let payload = try? JSONDecoder().decode(RoutineFinalPayload.self, from: json) {
                        self.steps = payload.steps
                    }
                    self.streaming = false
                    self.status = "Done"
                    
                case .refusal(let msg):
                    self.steps = []
                    self.status = "Refused: \(msg)"
                    self.streaming = false
                    
                case .error(let e):
                    self.status = "Error: \(e)"
                    self.streaming = false
                    
                case .done: 
                    self.streaming = false
                    
                default: 
                    break
                }
            }
        }
    }
}

struct RoutinesView: View {
    @StateObject private var vm = RoutinesVM()
    @StateObject private var session = AppSession.shared
    
    var body: some View {
        NavigationStack {
            List {
                Section("Steps") {
                    ForEach(vm.steps) { s in
                        VStack(alignment: .leading, spacing: 4) {
                            Text(s.title).font(.body)
                            
                            if let d = s.duration_min {
                                Text("\(d) min")
                                    .font(.caption)
                                    .foregroundStyle(.secondary)
                            }
                            
                            if let note = s.note, !note.isEmpty {
                                Text(note)
                                    .font(.caption2)
                                    .foregroundStyle(.secondary)
                            }
                        }
                        .padding(.vertical, 2)
                    }
                }
            }
            .navigationTitle("Routines")
            .toolbar {
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button {
                        if let id = session.userId { 
                            vm.design(userId: id, jwt: session.jwt) 
                        }
                    } label: { 
                        Label("Design", systemImage: vm.streaming ? "bolt.fill" : "sparkles") 
                    }
                    .disabled(vm.streaming || session.userId == nil)
                }
            }
        }
    }
}
```

### Features

- **Stream design**: Calls `/v1/assist/stream` with `mode: "routines"`
- **Step display**: Shows title, duration, and optional notes
- **Age-aware**: Backend considers kids' ages for appropriate routines
- **Error handling**: Graceful error display and recovery

---

## 6. Feature Flags

### Simple Local Feature Toggles

**File:** `Services/FeatureFlags.swift`

```swift
import Foundation

enum FeatureFlags {
    static var aiAssistEnabled: Bool {
        get { 
            UserDefaults.standard.object(forKey: "aiAssistEnabled") as? Bool ?? true 
        }
        set { 
            UserDefaults.standard.set(newValue, forKey: "aiAssistEnabled") 
        }
    }
}
```

### Updated Settings View

**File:** `Features/Settings/AboutView.swift` (Replace entire file)

```swift
import SwiftUI

struct AboutView: View {
    @State private var aiOn = FeatureFlags.aiAssistEnabled
    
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
        }
        .navigationTitle("About")
    }
}
```

---

## 7. Updated App Entry Point

### Add New Tabs & Request Notifications

**File:** `ParentingAssistantApp.swift` (Replace entire file)

```swift
import SwiftUI
import UserNotifications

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
                        
                        ChoresView()
                            .tabItem { Label("Chores", systemImage: "checklist") }
                        
                        RoutinesView()
                            .tabItem { Label("Routines", systemImage: "figure.walk") }
                        
                        AboutView()
                            .tabItem { Label("Settings", systemImage: "gearshape") }
                    }
                    .task { 
                        _ = await Notifier.requestPermission() 
                    }
                } else {
                    SignInWithAppleButtonView()
                }
            }
        }
    }
}
```

### Changes

- **Four tabs**: Meals, Chores, Routines, Settings
- **Notification permission**: Requested on app launch via `.task`
- **Async permission**: Runs once when authenticated view appears

---

## 8. Running & Testing

### Backend Setup

Ensure backend is running (from Step 5):

```bash
cd ../parenting-assistant-platform
docker compose up -d --build
docker compose exec api alembic upgrade head
docker compose exec api python -m scripts.seed_context
docker compose exec api python -m gateway.rag.ingest
```

Verify backend:
```bash
curl http://localhost:8000/v1/health
# Should return: {"status":"ok"}
```

### Run iOS App

1. Open in Xcode:
```bash
cd /Users/ahmedm/Developer/ParentingAssistant/parenting-assistant-ios
open ParentingAssistant.xcodeproj
```

2. Select **iPhone 15 Pro** simulator
3. Press **⌘R** to build and run

### Test Each Tab

#### Meals Tab
1. Tap **"Plan Week"**
2. Watch status updates stream
3. View meal plan in card
4. Tap **"Open Grocery List"**
5. Browse items by aisle

#### Chores Tab
1. Tap **"Plan"** button (calendar icon)
2. Watch "Planning…" → "Done" status
3. View 2-week schedule summary
4. See list of occurrences with dates/times
5. Tap **"Notify"** button (bell icon)
6. Grant notification permissions (first time)
7. Notifications scheduled for each occurrence

#### Routines Tab
1. Tap **"Design"** button (sparkles icon)
2. Watch "Designing…" status
3. View step-by-step bedtime routine
4. Each step shows:
   - Title
   - Duration (if applicable)
   - Optional notes

#### Settings Tab
1. Scroll to **Features** section
2. Toggle **"AI Assist Enabled"**
3. Setting persists across app launches
4. (Future: wire to use local heuristics when off)

---

## 9. Expected Behavior

### Chores Flow

**Request:**
```json
{
  "user_id": 1,
  "goal": "Set a 2-week tidy routine at 6pm weekdays",
  "mode": "chores"
}
```

**Response events:**
1. `context` - User profile
2. `token` - "Planning chores..."
3. `tool_result` - Schedule_chores result
4. `final` - Summary + occurrences array
5. `done` - Completion

**Final payload:**
```json
{
  "summary": "2-week weekday tidy routine at 6pm",
  "occurrences": [
    {"name": "Daily tidy", "at": "2025-11-05T18:00:00Z"},
    {"name": "Daily tidy", "at": "2025-11-06T18:00:00Z"},
    ...
  ]
}
```

### Routines Flow

**Request:**
```json
{
  "user_id": 1,
  "goal": "Bedtime in 20 minutes, calm and screen-free",
  "mode": "routines"
}
```

**Response events:**
1. `context` - User profile with kids' ages
2. `token` - "Designing routine..."
3. `final` - Age + steps array
4. `done` - Completion

**Final payload:**
```json
{
  "age": 4,
  "steps": [
    {"title": "1. Put on pajamas", "duration_min": 3},
    {"title": "2. Brush teeth", "duration_min": 2},
    {"title": "3. Read story", "duration_min": 10},
    {"title": "4. Lights out, quiet time", "duration_min": 5}
  ]
}
```

---

## 10. Troubleshooting

### Notifications Not Appearing

**Problem:** Scheduled notifications don't show up

**Solutions:**
- Check notification permissions in iOS Settings → ParentingAssistant
- Ensure dates are in the future (not past)
- Verify notification scheduling succeeded (no errors in console)
- Test with dates 1-2 minutes in future for quick verification

### SSE Streaming Errors

**Problem:** "Error: The Internet connection appears to be offline"

**Solutions:**
- Check backend is running: `curl http://localhost:8000/v1/health`
- Verify `AppConfig.baseURL` is correct
- Check network permissions (Info.plist allows local networking)
- SSE client will retry up to 3 times with exponential backoff

### "Refused" Responses

**Problem:** Backend returns refusal event

**Solutions:**
- Check backend safety policies (Step 4)
- Goal may trigger content filters (e.g., medical advice)
- Try different goal wording
- Review backend logs: `docker compose logs -f api`

### Feature Flag Not Persisting

**Problem:** AI toggle resets on app restart

**Solutions:**
- Check UserDefaults is writing: `defaults read com.yourcompany.ParentingAssistant`
- Verify bundle identifier matches
- Toggle should persist automatically via UserDefaults

---

## Summary

✅ Chores tab with planning and notification scheduling  
✅ Routines tab with step-by-step design  
✅ Enhanced SSE client with cancel, retry, and error handling  
✅ Local notification support with permission requests  
✅ Feature flags for AI assist control  
✅ Four-tab navigation (Meals, Chores, Routines, Settings)  
✅ Improved error handling across all flows  
✅ Status updates during streaming  

## Architecture Highlights

### SSE Improvements
- **Cancellation**: Stop streaming mid-flight
- **Retry logic**: Exponential backoff (1s, 4s, 9s delays)
- **Error events**: Network failures surfaced to UI
- **Auto-cleanup**: Cancels on completion

### Notification System
- **Permission flow**: Async permission request on launch
- **Calendar triggers**: Precise date/time scheduling
- **Batch scheduling**: Schedule all chores at once
- **System integration**: Uses iOS UserNotifications framework

### Feature Flags
- **Simple storage**: UserDefaults-backed
- **Reactive UI**: Toggle immediately updates
- **Persistent**: Survives app restarts
- **Extensible**: Easy to add more flags

### Tab Architecture
```
TabView
├── Meals (existing)
├── Chores (new)
│   ├── Plan streaming
│   └── Notification scheduling
├── Routines (new)
│   └── Design streaming
└── Settings (updated)
    └── Feature flag toggle
```

---

## Data Flow

### Chores Planning
```
User taps "Plan"
    ↓
ChoresVM.plan()
    ↓
SSEClient.postStream()
    ↓
Backend /v1/assist/stream (mode: chores)
    ↓
Events stream (token → final → done)
    ↓
ChoresVM updates @Published properties
    ↓
SwiftUI view auto-updates
    ↓
User taps "Notify"
    ↓
Notifier.scheduleAll()
    ↓
iOS schedules local notifications
```

### Routines Design
```
User taps "Design"
    ↓
RoutinesVM.design()
    ↓
SSEClient.postStream()
    ↓
Backend /v1/assist/stream (mode: routines)
    ↓
Events stream (token → final → done)
    ↓
RoutinesVM updates @Published steps
    ↓
SwiftUI List displays steps
```

---

## Error Handling

### Network Errors
- **Detection**: URLSession completion handler catches errors
- **User feedback**: Status shows "Error: ..." message
- **Retry**: Up to 3 attempts with exponential backoff
- **Cancellation**: User can stop streaming if needed

### Backend Errors
- **HTTP 4xx/5xx**: Detected and surfaced as error events
- **Refusal events**: Safety policies trigger refusal messages
- **Timeout**: URLSession default timeout applies (60s)

### User Experience
- **Loading states**: Streaming flag controls button disabled state
- **Status messages**: Real-time updates during streaming
- **Error display**: Clear error messages in UI
- **Graceful degradation**: App remains functional after errors

---

## Next Steps

**Step 7.1** (Optional) will add:
- **Local heuristics**: Non-LLM fallback when AI is disabled
- **Offline support**: Cached meal plans and routines
- **Pull-to-refresh**: Refresh data on all tabs
- **Skeleton loaders**: Better loading UX
- **Error toasts**: Temporary error notifications
- **Household preferences**: Edit family profile in app

---

## Testing Checklist

After running the app:

- [ ] Sign in with Apple works
- [ ] Four tabs visible (Meals, Chores, Routines, Settings)
- [ ] Meals: Plan Week streams and shows grocery list
- [ ] Chores: Plan button streams 2-week schedule
- [ ] Chores: Notify button schedules local notifications
- [ ] Routines: Design button streams bedtime steps
- [ ] Settings: AI toggle persists across restarts
- [ ] Error handling: Network errors show retry attempts
- [ ] Notification permission requested on first launch

---

## Development Notes

### Notification Testing

Test notifications quickly:
```swift
// In ChoresView, temporarily modify schedule time:
var testDate = Date().addingTimeInterval(60) // 1 minute from now
Notifier.schedule(title: "Test Chore", at: testDate)
```

### Backend Debugging

Check backend is handling modes correctly:
```bash
# Test chores endpoint
curl -N -X POST localhost:8000/v1/assist/stream \
  -H 'content-type: application/json' \
  -d '{"user_id":1,"goal":"2-week tidy routine","mode":"chores"}'

# Test routines endpoint  
curl -N -X POST localhost:8000/v1/assist/stream \
  -H 'content-type: application/json' \
  -d '{"user_id":1,"goal":"bedtime routine","mode":"routines"}'
```

### SSE Client Testing

Test retry logic by stopping backend mid-stream:
1. Start streaming in app
2. Stop backend: `docker compose stop api`
3. Observe retry attempts in app (status shows errors)
4. Restart backend: `docker compose start api`
5. Next retry should succeed

---

**Project Status:** ✅ Fully functional iOS app with Meals, Chores, and Routines!

Built with Claude Code 🤖

