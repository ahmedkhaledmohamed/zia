# Step 29: View Artifact Details (Meals & Routines)

In this step we make saved artifacts actually **useful to read and reuse**, not just rows in a list.

- Parents can open any saved meal plan or bedtime routine and see a **rich, readable detail view**.
- The UI is tailored per artifact type (meals vs routines), not a generic JSON dump.
- The experience feels like a real, thoughtfully designed iOS screen: clear hierarchy, typography, spacing.

This builds directly on:

- Step 26–27: `GET /v1/artifacts`, `POST /v1/artifacts`
- Step 28: `DELETE /v1/artifacts/{id}` and swipe-to-delete in `SavedArtifactsView`

---

## 1. Backend Surface – Reuse `GET /v1/artifacts/{id}`

We **do not** add new tables or routes in this step.  
Instead we **formalize** how the existing payloads are shaped and consumed by the iOS app.

### 1.1 Existing API

**File:** `gateway/gateway/routes/artifacts.py`

- `GET /v1/artifacts` – list artifacts
- `GET /v1/artifacts/{artifact_id}` – fetch a single artifact

These already return:

```json
{
  "id": 123,
  "user_id": 1,
  "artifact_type": "meal_plan",
  "title": "Meal Plan - Nov 21, 2025",
  "payload": { ... },
  "created_at": "2025-11-21T10:15:30.123456+00:00"
}
```

### 1.2 Payload Conventions

We standardize payload shapes so the iOS app can render them cleanly:

- **Meal Plan (`artifact_type = "meal_plan"`)**
  - `plan_text: string` – full natural-language summary of the plan
  - `grocery: { aisles: { [aisle: string]: string[] } }` – structured grocery list by aisle
  - `meals: [{ title, description, metadata? }]` – optional structured meal cards

- **Bedtime Routine (`artifact_type = "bedtime_routine"`)**
  - `plan_text: string` – full natural-language description of the routine
  - `steps: [{ time_label, title, description }]` – ordered list of routine steps
  - `total_duration: number?` – optional total minutes (not required yet)

No schema changes; we’re just locking in conventions and assuming all new saves follow them (from MealPlannerView and BedtimeRoutineView).

---

## 2. iOS Models – Artifacts & Types

### 2.1 Artifact Model

**File:** `ParentingAssistant/Models/ArtifactsModels.swift`

We already have:

```swift
enum ArtifactType: String, Codable {
    case mealPlan = "meal_plan"
    case bedtimeRoutine = "bedtime_routine"
}

struct Artifact: Codable, Identifiable {
    let id: Int
    let userId: Int
    let artifactType: ArtifactType
    let title: String
    let payload: [String: AnyCodable]
    let createdAt: Date
}
```

This is enough for a **read-only** detail view:

- `title` → navigation bar title and card header
- `createdAt` → human-friendly date label
- `artifactType` → content-specific layout decisions
- `payload` → content; we’ll unpack into Swift dictionaries in the UI

No changes needed in this step – but we **document** the expected keys so future saves stay compatible.

---

## 3. Saved Items Flow – From Planner → Saved → Detail

The full UX flow after this step:

1. Parent generates a meal plan or bedtime routine.
2. Taps **Save Meal Plan** or **Save Routine** on the respective screen.
3. Opens the folder icon (`Saved Items`) from:
   - `MealPlannerView` toolbar
   - `BedtimeRoutineView` toolbar
4. Sees a list of saved artifacts in `SavedArtifactsView`.
5. Taps any row to open the **detail screen** for that artifact.

### 3.1 Entry Points to Saved Items

**File:** `MealPlannerView.swift`

- Toolbar button with `folder.fill` icon toggles `showSavedArtifacts = true`.
- Presents `SavedArtifactsView` in a `.sheet`.

**File:** `BedtimeRoutineView.swift`

- Same pattern: `folder.fill` toolbar button → `SavedArtifactsView` sheet.

### 3.2 Saved Artifacts List

**File:** `SavedArtifactsView.swift`

- Uses `ArtifactsClient.listArtifacts(type:limit:)` to load artifacts for the current user.
- Has filter chips:
  - **All** – no type filter
  - **Meal Plans** – `artifact_type=meal_plan`
  - **Routines** – `artifact_type=bedtime_routine`
- Each row is an `ArtifactCard` wrapped in a `NavigationLink` to detail:
  - Tap → pushes `ArtifactDetailView(artifact: artifact)`.
- Step 28 adds **swipe-to-delete** to keep the list tidy.

After this step, the **destination** of that `NavigationLink` is polished and type-aware.

---

## 4. Detail Screen – `ArtifactDetailView`

### 4.1 Layout Goals

We want the detail view to feel like a **first-class screen**, not a debug view:

- Clear artifact type badge (Meal Plan / Bedtime Routine).
- Human-readable date.
- Large, readable typography for the main content (`plan_text`).
- Additional structured sections depending on artifact type:
  - Grocery list for meal plans
  - Routine steps for routines

### 4.2 Meal Plan Details

For `artifact.artifactType == .mealPlan`, `ArtifactDetailView` should:

1. **Header**
   - Badge: “Meal Plan”
   - Date: formatted `createdAt` (`.long` date + `.short` time or `.medium` date, depending on design).

2. **Main Plan Text**
   - Render `plan_text` from `artifact.payload`.
   - Use body typography and generous line spacing.
   - Wrap in a card-style surface with rounded corners.

3. **Grocery List (Optional)**
   - If `payload["grocery"].aisles` is present:
     - Show a **“Grocery List”** section title.
     - For each aisle key:
       - Subheader (e.g., “Produce”, “Pantry”).
       - Bulleted items pulled from the nested array.
   - Keep the look consistent with the GroceryListSheet used in `MealPlannerView`.

4. **Future-friendly**
   - If we later add `meals` structured data to the payload:
     - We can show per-day/per-meal cards under the main text (not required for this step).

### 4.3 Bedtime Routine Details

For `artifact.artifactType == .bedtimeRoutine`, `ArtifactDetailView` should:

1. **Header**
   - Badge: “Bedtime Routine”
   - Date: formatted `createdAt`.

2. **Main Plan Text**
   - Render `plan_text` with the same visual treatment as meal plans.

3. **Routine Steps**
   - If `payload["steps"]` exists:
     - Show “Routine Steps” section title.
     - For each step:
       - Time label chip (e.g., “7:30 PM”).
       - Step title.
       - Description paragraph.
   - Layout should mirror `RoutineStepCard` from `BedtimeRoutineView` for consistency.

4. **Total Duration (Optional)**
   - If `payload["total_duration"]` is present:
     - Show a small summary chip (e.g., “~35 minutes”) near the top.

### 4.4 Implementation Notes

- Use `ScrollView` with a vertical `VStack` to support long content.
- Respect design system tokens:
  - `DS.Typography` for text styles
  - `DS.Colors` for text/background
  - `DS.Radius` for corner radii
- All payload access should be **defensive**:
  - Safely cast `plan_text`, `grocery`, and `steps` with optional binding.
  - If decoding fails, the screen should still show at least the title and date.

---

## 5. Error Handling & Edge Cases

Even though artifacts are local to one user, we still handle:

- **Malformed payloads**
  - If keys are missing or of unexpected types:
    - Show whatever is available (e.g., only `plan_text`).
    - Avoid crashes by using optional casts and defaults.

- **Deleted artifacts**
  - If a user deletes an artifact from another device:
    - A later attempt to open it (via deep link) should gracefully show an error (handled at the network layer via `getArtifact(id:)`).

- **Offline mode**
  - This step does not add offline caching; artifacts are always fetched from the backend.
  - However, once `SavedArtifactsView` has loaded them, in-memory state lets users navigate through details without extra network calls.

---

## 6. Testing & QA

### 6.1 Backend

Because we’re reusing existing routes, backend testing is mostly about **data shape**:

1. Generate and save a meal plan via the iOS app.
2. `GET /v1/artifacts` → confirm:
   - `artifact_type == "meal_plan"`
   - `payload.plan_text` is present
   - `payload.grocery.aisles` (if grocery list was available)
3. `GET /v1/artifacts/{id}` → confirm payload is identical.

Repeat the same for bedtime routines:

- Check `artifact_type == "bedtime_routine"`.
- `payload.plan_text` and `payload.steps` present.

### 6.2 iOS

Scenarios to test in the simulator:

1. **Meal Plan Detail**
   - Generate a meal plan with grocery list.
   - Save it.
   - Open **Saved Items → Meal Plans → [Artifact]**.
   - Verify:
     - Title + date visible.
     - Full plan text is shown.
     - Grocery list is grouped by aisle.

2. **Bedtime Routine Detail**
   - Generate a routine.
   - Save it.
   - Open **Saved Items → Routines → [Artifact]**.
   - Verify:
     - Title + date visible.
     - Full plan text is shown.
     - Each step shows time label, title, description.

3. **Mixed List**
   - Save both types.
   - Use filter chips to switch views.
   - Tap different artifact types and ensure detail view switches layouts correctly.

4. **Error Cases**
   - Temporarily corrupt payload in API response (e.g., remove `plan_text`) to ensure UI fails gracefully:
     - No crash.
     - At minimum, title and date still render.

---

## 7. Definition of Done

- **Backend**
  - `GET /v1/artifacts` and `GET /v1/artifacts/{id}` are stable and documented.
  - Meal/routine payload shapes are standardized and adhered to by saving clients.

- **iOS**
  - `SavedArtifactsView`:
    - Shows saved meal plans and routines with filters.
    - Tapping a row opens `ArtifactDetailView`.
  - `ArtifactDetailView`:
    - Renders full `plan_text` for both artifact types.
    - Shows grocery list for meal plans (when present).
    - Shows routine steps for bedtime routines (when present).
    - Handles missing/partial payloads without crashing.

- **UX**
  - Opening a saved meal plan or routine feels like a **purpose-built screen**, not a debug view.
  - Parents can confidently reuse saved plans because the details are easy to read and navigate.

With Step 29 complete, the Saved Items feature supports the full lifecycle:

- **Save → View → Delete**  

Step 30 will build on this by introducing **Household Profiles** and richer personalization for future artifacts.


