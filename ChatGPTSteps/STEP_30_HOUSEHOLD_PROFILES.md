# Step 30: Household Profiles & Structured Memory

In this step we turn “Saved Items” and generic profiles into a **real household model**:

- Parents can define **who lives in the home** (adults, kids, ages).
- They can capture **allergies, dietary restrictions, and cuisines** for better meal plans.
- We store **bedtime constraints and schedule preferences** for better routines.
- The backend exposes this via a typed profile API, and the agents start to rely on it.

This step focuses on **data model + API contracts** and a simple iOS UI Surface.  
Step 31 will wire this deeply into the planning agent prompts and RAG context.

---

## 1. Backend Data Model – `user_profiles`

The production DB already has a `user_profiles` table and memory layer:

- `user_profiles` (via `gateway/store/profile.py`)
  - `household: jsonb`
  - `pantry: jsonb`
  - `schedule: jsonb`
  - `preferences: jsonb`
- `user_memories` for long-term memories (already implemented).

For this step we **standardize the shape** of `household`, `preferences`, and `schedule` so the assistant can trust them.

### 1.1 Household Schema (JSON)

We’ll use a **single JSON object** per user with this structure:

```json
{
  "adults": [
    {
      "name": "Alex",
      "role": "parent"  // or "caregiver"
    }
  ],
  "kids": [
    {
      "name": "Liam",
      "age_years": 4,
      "bedtime": "20:00"   // optional, "HH:MM" 24h
    }
  ],
  "notes": "Grandma helps on Tuesdays"
}
```

Notes:

- Names are optional but recommended; the system can still work with just ages.
- `bedtime` is a **preference**, not a rule; agents can suggest earlier/later based on age.

### 1.2 Dietary Preferences Schema

Stored under `preferences.diet`:

```json
{
  "diet": {
    "allergies": ["peanuts", "eggs"],
    "avoid_ingredients": ["mushrooms"],
    "preferred_cuisines": ["mediterranean", "mexican"],
    "diet_style": "flexitarian"  // e.g., vegetarian, vegan, halal, kosher, etc.
  }
}
```

This maps cleanly to the **meal planner tools** (`fetch_recipes`, grocery planning) in later steps.

### 1.3 Bedtime & Schedule Preferences Schema

Stored under `schedule.bedtime` and `schedule.routine`:

```json
{
  "schedule": {
    "bedtime": {
      "weekday": "20:00",
      "weekend": "20:30",
      "wind_down_minutes": 30
    },
    "routine": {
      "target_duration_minutes": 30,
      "no_screens_after_minutes": 60
    }
  }
}
```

Future agents can:

- Use `bedtime.weekday` as a target for routine planning.
- Respect `no_screens_after_minutes` when suggesting activities.

---

## 2. Backend API – Profile & Household Endpoints

We reuse the **memory router** for profiles:

**File:** `gateway/gateway/routes/memory.py`

Existing endpoints:

- `GET /v1/memory/profile` → `get_or_create_profile(user_id)`
- `PATCH /v1/memory/profile` → `update_profile(user_id, patch)`

### 2.1 ProfilePatch Contract

`ProfilePatch` already supports:

```python
class ProfilePatch(BaseModel):
    consent_ai: Optional[bool] = None
    consent_analytics: Optional[bool] = None
    household: Optional[Dict[str, Any]] = None
    pantry: Optional[Dict[str, Any]] = None
    schedule: Optional[Dict[str, Any]] = None
    preferences: Optional[Dict[str, Any]] = None
```

For this step we **document** the expected payload structure so the iOS client knows exactly what to send.

### 2.2 Example API Payloads

**Create or update household profile:**

```http
PATCH /v1/memory/profile
Authorization: Bearer <JWT>
Content-Type: application/json
```

```json
{
  "household": {
    "adults": [
      {"name": "Alex", "role": "parent"}
    ],
    "kids": [
      {"name": "Liam", "age_years": 4},
      {"name": "Mia", "age_years": 1}
    ]
  },
  "preferences": {
    "diet": {
      "allergies": ["peanuts"],
      "preferred_cuisines": ["italian", "japanese"]
    }
  },
  "schedule": {
    "bedtime": {
      "weekday": "20:00",
      "weekend": "20:30"
    }
  }
}
```

**Read full profile:**

```http
GET /v1/memory/profile
Authorization: Bearer <JWT>
```

Response:

```json
{
  "user_id": 1,
  "consent_ai": true,
  "consent_analytics": true,
  "household": { ... },
  "pantry": { ... },
  "schedule": { ... },
  "preferences": { ... }
}
```

No new backend code is required in this step; we are **formalizing the contract** and planning the iOS client.

---

## 3. iOS Data Model – Household Profile Types

We add lightweight Swift model types to mirror the JSON structure.  
These live in a new `ProfileModels.swift` file.

### 3.1 Swift Models

**File:** `ParentingAssistant/Models/ProfileModels.swift`

```swift
struct HouseholdProfile: Codable {
    var adults: [Adult] = []
    var kids: [Kid] = []
    var notes: String?
}

struct Adult: Codable, Identifiable {
    var id: UUID = UUID()
    var name: String
    var role: String  // "parent", "caregiver", etc.
}

struct Kid: Codable, Identifiable {
    var id: UUID = UUID()
    var name: String
    var ageYears: Int
    var bedtime: String?

    enum CodingKeys: String, CodingKey {
        case name
        case ageYears = "age_years"
        case bedtime
    }
}

struct DietPreferences: Codable {
    var allergies: [String] = []
    var avoidIngredients: [String] = []
    var preferredCuisines: [String] = []
    var dietStyle: String?

    enum CodingKeys: String, CodingKey {
        case allergies
        case avoidIngredients = "avoid_ingredients"
        case preferredCuisines = "preferred_cuisines"
        case dietStyle = "diet_style"
    }
}

struct SchedulePreferences: Codable {
    var weekdayBedtime: String?
    var weekendBedtime: String?
    var windDownMinutes: Int?
    var targetRoutineMinutes: Int?
    var noScreensAfterMinutes: Int?
}
```

### 3.2 Profile DTO

For talking to `/v1/memory/profile`, we can use a higher-level wrapper:

```swift
struct UserProfileDTO: Codable {
    var userId: Int
    var consentAI: Bool
    var consentAnalytics: Bool
    var household: HouseholdProfile
    var pantry: [String: AnyCodable]?
    var schedule: [String: AnyCodable]?
    var preferences: [String: AnyCodable]?

    enum CodingKeys: String, CodingKey {
        case userId = "user_id"
        case consentAI = "consent_ai"
        case consentAnalytics = "consent_analytics"
        case household
        case pantry
        case schedule
        case preferences
    }
}
```

This lets us:

- Decode the whole profile from the backend.
- Work with strong Swift types for household.
- Keep `pantry`, `schedule`, and `preferences` as flexible `AnyCodable` dictionaries where needed.

---

## 4. iOS Networking – `ProfileClient`

We add a dedicated service for profile APIs.

**File:** `ParentingAssistant/Services/ProfileClient.swift`

### 4.1 Client Interface

```swift
@MainActor
final class ProfileClient: ObservableObject {
    private var jwt: String? { AppSession.shared.jwt }
    private var userId: Int? { AppSession.shared.userId }

    func fetchProfile() async throws -> UserProfileDTO {
        guard userId != nil else {
            throw NSError(
                domain: "ProfileClient",
                code: 401,
                userInfo: [NSLocalizedDescriptionKey: "Not authenticated"]
            )
        }

        let apiClient = APIClient(jwt: jwt)
        let request = try apiClient.makeRequest(
            path: "/v1/memory/profile",
            method: "GET"
        )

        let (data, response) = try await URLSession.shared.data(for: request)
        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "ProfileClient", code: 500,
                          userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        try APIClient.handleHTTP(httpResponse, data: data)

        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        return try decoder.decode(UserProfileDTO.self, from: data)
    }

    func updateHousehold(
        household: HouseholdProfile,
        diet: DietPreferences?,
        schedulePrefs: SchedulePreferences?
    ) async throws -> UserProfileDTO {
        guard userId != nil else {
            throw NSError(
                domain: "ProfileClient",
                code: 401,
                userInfo: [NSLocalizedDescriptionKey: "Not authenticated"]
            )
        }

        var payload: [String: AnyCodable] = [
            "household": AnyCodable(household)
        ]

        if let diet = diet {
            payload["preferences"] = AnyCodable([
                "diet": diet
            ])
        }

        if let schedulePrefs = schedulePrefs {
            payload["schedule"] = AnyCodable([
                "bedtime": [
                    "weekday": schedulePrefs.weekdayBedtime as Any,
                    "weekend": schedulePrefs.weekendBedtime as Any,
                    "wind_down_minutes": schedulePrefs.windDownMinutes as Any
                ].compactMapValues { $0 }
            ])
        }

        let apiClient = APIClient(jwt: jwt)
        let request = try apiClient.makeRequest(
            path: "/v1/memory/profile",
            method: "PATCH",
            body: payload
        )

        let (data, response) = try await URLSession.shared.data(for: request)
        guard let httpResponse = response as? HTTPURLResponse else {
            throw NSError(domain: "ProfileClient", code: 500,
                          userInfo: [NSLocalizedDescriptionKey: "Invalid response"])
        }

        try APIClient.handleHTTP(httpResponse, data: data)

        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        return try decoder.decode(UserProfileDTO.self, from: data)
    }
}
```

This gives us:

- A single source of truth for profile calls.
- A simple method to **update household + diet + bedtime** in one shot.

---

## 5. iOS UI – Household Profile Screen

We add a new screen where parents can enter and edit their household info.

**File:** `ParentingAssistant/Features/Profile/HouseholdProfileView.swift`

### 5.1 UX Goals

- Simple, friendly form:
  - Household members
  - Allergies & diet
  - Bedtime preferences
- Minimal cognitive load:
  - Defaults to a single child row if empty
  - Uses pickers and chips where possible
- Clear save affordance with optimistic updates.

### 5.2 Layout Sketch

Sections:

1. **Kids**
   - For each kid:
     - Name text field
     - Age picker (1–18 years)
     - Optional bedtime text field or picker (e.g., 7:30 PM).
   - “Add child” button at the bottom.

2. **Diet & Allergies**
   - Free-text chips for allergies:
     - TextField + “Add” button → chips (`peanuts`, `eggs`, etc.).
   - Preferred cuisines:
     - Horizontal chip group (`Italian`, `Mexican`, `Indian`, `Japanese`, etc.).
   - An optional text field for “Other notes”.

3. **Bedtime Preferences**
   - Weekday bedtime picker (e.g., 7:30 PM).
   - Weekend bedtime picker (optional).
   - “Wind-down time” stepper (e.g., 20–60 minutes).

4. **Save Button**
   - Primary button at the bottom:
     - “Save Household Profile”
   - Shows loading spinner and success toast / inline success text.

### 5.3 State & Binding

- `@StateObject private var profileClient = ProfileClient()`
- `@State private var household = HouseholdProfile()`
- `@State private var diet = DietPreferences()`
- `@State private var schedulePrefs = SchedulePreferences()`
- `@State private var isSaving = false`
- `@State private var errorMessage: String?`
- `@State private var successMessage: String?`

On `onAppear`:

1. Call `profileClient.fetchProfile()`.
2. Map backend `household`, `preferences.diet`, and `schedule.bedtime` to Swift models.
3. Populate form fields.

On Save:

1. Disable controls and show spinner.
2. Call `updateHousehold(household:diet:schedulePrefs:)`.
3. On success: update local state, show success message, re-enable.
4. On error: show friendly error message.

This view is reachable from the existing `ProfileView` (e.g., via “Household & Preferences” row).

---

## 6. Agent & Context Usage (Preview for Step 31)

We **do not** deeply modify agents in this step, but we prepare for Step 31:

- Meal planner agent will soon read:
  - `household.kids[*].age_years`
  - `preferences.diet` fields
- Bedtime routine agent will soon read:
  - `household.kids[*].age_years`
  - `schedule.bedtime` and `schedule.routine`

The context builder (`gateway/gateway/context/builder.py`) will be updated in Step 31 to:

- Load the profile via `get_or_create_profile`.
- Shape a **compact, structured context object** to pass to planner prompts.

---

## 7. Testing & Definition of Done

### 7.1 Backend

- Manually call:
  - `GET /v1/memory/profile` for a new user → returns default empty structures.
  - `PATCH /v1/memory/profile` with example payload → verify DB row updated.
  - `GET /v1/memory/profile` again → see new structured data echoed back.

### 7.2 iOS

Scenarios in simulator:

1. **First-time setup**
   - Sign in with a new account.
   - Open Household Profile screen.
   - Add 1–2 kids, set allergies and bedtime.
   - Save and reopen the screen – data persists correctly.

2. **Edit flow**
   - Change a child’s age and allergies.
   - Save and verify changes persist.

3. **Error handling**
   - Simulate API outage → Save shows clear error, leaves form values intact.

### 7.3 Definition of Done

- **Backend**
  - `user_profiles` table is the canonical store for household, diet, and schedule data.
  - `GET /v1/memory/profile` and `PATCH /v1/memory/profile` are documented and stable.

- **iOS**
  - New `HouseholdProfileView` allows editing:
    - Kids (name, age, optional bedtime)
    - Allergies and preferred cuisines
    - Bedtime preferences
  - `ProfileClient` and profile models are wired to the backend.
  - Data round-trips correctly between app and API.

- **UX**
  - Parents can set up their household once and trust that the assistant “knows their family”.

With Step 30 complete, Step 31 will plug these profiles into the **planning agents**, so every meal plan and routine can be truly personalized.


