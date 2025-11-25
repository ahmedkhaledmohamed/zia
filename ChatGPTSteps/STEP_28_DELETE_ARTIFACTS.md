# Step 28: Delete Artifacts (Backend + iOS)

In this step we let parents **delete saved artifacts** (meal plans and bedtime routines) from the app.  
This is a full vertical slice:

- Backend: `DELETE /v1/artifacts/{id}` (authenticated, user-scoped)
- Storage layer: `delete_artifact()` helper using `ai_artifacts` table
- iOS: `ArtifactsClient.deleteArtifact(id:)`
- iOS UI: **swipe-to-delete** in `SavedArtifactsView`

The goal is to make it feel like a normal iOS list you can clean up, while keeping the implementation simple and safe.

---

## 1. Backend API – `DELETE /v1/artifacts/{artifact_id}`

### 1.1 Storage Layer Helper

**File:** `gateway/gateway/store/artifacts.py`

Add a `delete_artifact()` helper that enforces **user ownership** and returns a boolean:

```python
def delete_artifact(artifact_id: int, user_id: int) -> bool:
    """Delete a specific artifact by ID for a given user.

    Hard-deletes the row. If we later want "undo" or audit,
    we can add a deleted_at column and switch to soft delete.
    """
    with conn().cursor() as cur:
        cur.execute(
            """
            DELETE FROM ai_artifacts
            WHERE id=%s AND user_id=%s
            """,
            (artifact_id, user_id),
        )
        return cur.rowcount > 0
```

Notes:

- This **does not** delete any other user’s artifact, even if an ID is guessed.
- If no row matches `(id, user_id)`, it returns `False` and the API will emit a 404.

### 1.2 Route Handler

**File:** `gateway/gateway/routes/artifacts.py`

Import the new helper:

```python
from gateway.store.artifacts import (
    create_artifact,
    list_artifacts,
    get_artifact,
    delete_artifact,  # NEW
)
```

Add the `DELETE` endpoint:

```python
@router.delete("/artifacts/{artifact_id}", status_code=204)
def api_delete_artifact(
    artifact_id: int,
    user_id: int = Depends(get_current_user),
):
    """Delete a specific artifact owned by the authenticated user.

    Returns 204 on success.
    Returns 404 if artifact does not exist or user is not authorized.
    """
    ok = delete_artifact(artifact_id=artifact_id, user_id=user_id)
    if not ok:
        raise HTTPException(
            status_code=404,
            detail="Artifact not found or access denied",
        )
```

### 1.3 OpenAPI / Behavior

- **Auth:** Same `get_current_user` dependency as `GET /v1/artifacts`.
- **Status codes:**
  - `204 No Content` on success
  - `404 Not Found` if no matching artifact for this user
  - `401`/`403` handled via existing auth dependency
- No response body on success (simple and standard for deletes).

No database schema changes are required – we are just deleting from `ai_artifacts`.

---

## 2. iOS Networking – `ArtifactsClient.deleteArtifact`

### 2.1 Add Delete Method

**File:** `ParentingAssistant/Services/ArtifactsClient.swift`

Add a new method to mirror the backend endpoint:

```swift
// MARK: - Delete Artifact

/// Delete a specific artifact by ID for the authenticated user.
/// - Parameter id: ID of the artifact to delete
/// - Throws: Error if not authenticated or deletion fails
func deleteArtifact(id: Int) async throws {
    guard userId != nil else {
        throw NSError(
            domain: "ArtifactsClient",
            code: 401,
            userInfo: [NSLocalizedDescriptionKey: "Not authenticated"]
        )
    }

    let apiClient = APIClient(jwt: jwt)
    let urlRequest = try apiClient.makeRequest(
        path: "/v1/artifacts/\(id)",
        method: "DELETE"
    )

    let (_, response) = try await URLSession.shared.data(for: urlRequest)

    guard let httpResponse = response as? HTTPURLResponse else {
        throw NSError(
            domain: "ArtifactsClient",
            code: 500,
            userInfo: [NSLocalizedDescriptionKey: "Invalid response"]
        )
    }

    // Treat 204 as success; other codes go through the shared handler
    try APIClient.handleHTTP(httpResponse, data: Data())
}
```

Notes:

- Uses same auth pattern as `saveArtifact` and `listArtifacts`.
- Reuses `APIClient.handleHTTP` to surface 4xx/5xx errors nicely.

---

## 3. iOS UI – Swipe-to-Delete in `SavedArtifactsView`

We want native-feeling deletion:

- Swipe left on a saved item → “Delete” action
- Immediate removal from the list with optimistic UI
- Error message if the delete fails

### 3.1 Switch to `List` for Swipe Support

`SavedArtifactsView` currently uses `ScrollView + VStack`.  
Change the main list section to a `List` so we can use `.swipeActions`:

**File:** `ParentingAssistant/Features/SavedArtifacts/SavedArtifactsView.swift`

Replace the `ScrollView` block with:

```swift
List {
    // Filter buttons section
    Section {
        HStack(spacing: DS.Spacing.sm) {
            FilterButton(
                title: "All",
                isSelected: selectedFilter == nil
            ) {
                selectedFilter = nil
                loadArtifacts()
            }

            FilterButton(
                title: "Meal Plans",
                isSelected: selectedFilter == .mealPlan
            ) {
                selectedFilter = .mealPlan
                loadArtifacts()
            }

            FilterButton(
                title: "Routines",
                isSelected: selectedFilter == .bedtimeRoutine
            ) {
                selectedFilter = .bedtimeRoutine
                loadArtifacts()
            }

            Spacer()
        }
        .listRowInsets(EdgeInsets())
        .padding(.horizontal, DS.Spacing.md)
        .padding(.top, DS.Spacing.sm)
    }

    // Artifact rows
    Section {
        ForEach(artifacts) { artifact in
            NavigationLink(destination: ArtifactDetailView(artifact: artifact)) {
                ArtifactCard(artifact: artifact)
            }
            .buttonStyle(PlainButtonStyle())
            .swipeActions(edge: .trailing, allowsFullSwipe: true) {
                Button(role: .destructive) {
                    Task {
                        await deleteArtifact(artifact)
                    }
                } label {
                    Label("Delete", systemName: "trash")
                }
            }
        }
    }
}
.listStyle(.plain)
```

### 3.2 Delete Helper on the View

Add a helper method to `SavedArtifactsView`:

```swift
private func deleteArtifact(_ artifact: Artifact) async {
    await MainActor.run {
        errorMessage = nil
    }

    do {
        try await artifactsClient.deleteArtifact(id: artifact.id)
        await MainActor.run {
            artifacts.removeAll { $0.id == artifact.id }
        }
    } catch {
        await MainActor.run {
            // Keep the item in the list and show a friendly message
            self.errorMessage = "Failed to delete item. Please try again."
        }
    }
}
```

Behavior:

- We **optimistically** update the list only after the backend confirms delete.
- On error, the item stays and an error banner is shown (reusing existing `errorMessage` overlay).

### 3.3 Empty State & Loading Behavior

The existing empty state and loading indicators remain unchanged:

- If all items are deleted, we naturally fall back to the “No saved items yet” UI.
- No extra handling needed beyond the updated `artifacts` array.

---

## 4. Testing & QA

### 4.1 Backend

Manual checks (local or DO):

```bash
# Create an artifact (assumes existing POST route)
curl -s -X POST "$BASE_URL/v1/artifacts" \
  -H "Authorization: Bearer <JWT>" \
  -H "Content-Type: application/json" \
  -d '{
    "artifact_type": "meal_plan",
    "title": "Test Plan",
    "payload": {"plan_text": "Sample plan"}
  }'

# List artifacts
curl -s -X GET "$BASE_URL/v1/artifacts" \
  -H "Authorization: Bearer <JWT>"

# Delete an artifact
curl -i -X DELETE "$BASE_URL/v1/artifacts/<id>" \
  -H "Authorization: Bearer <JWT>"
```

Expected:

- `DELETE` returns `204 No Content`.
- Subsequent `GET /v1/artifacts/<id>` returns `404`.
- `GET /v1/artifacts` no longer includes the deleted item.

### 4.2 iOS

Scenarios to test in the simulator:

1. **Happy path**
   - Sign in.
   - Save a meal plan and a bedtime routine.
   - Go to **Saved Items**.
   - Swipe left on an item → tap **Delete**.
   - Item disappears from the list.
   - Pull to refresh (or re-open screen) – item stays deleted.

2. **API failure**
   - Temporarily break backend (e.g., stop API or simulate 500).
   - Swipe to delete.
   - Item remains in the list.
   - Error banner appears: “Failed to delete item. Please try again.”

3. **Auth failure**
   - Sign out / expire JWT.
   - Attempt delete.
   - You should see an auth-related error surfaced via `errorMessage` just like list failures.

---

## 5. Definition of Done

- **Backend**
  - `delete_artifact(artifact_id, user_id)` implemented and tested.
  - `DELETE /v1/artifacts/{id}` returns:
    - `204` on success
    - `404` when not found / unauthorized
  - Auth uses existing `get_current_user`.

- **iOS**
  - `ArtifactsClient.deleteArtifact(id:)` added and uses the shared `APIClient`.
  - `SavedArtifactsView` uses a `List` with swipe-to-delete actions.
  - Deleted artifacts are removed from the list without full-screen reload.
  - Errors are surfaced with a friendly message, no crashes.

- **UX**
  - Deleting saved meal plans and routines feels like a standard iOS list interaction.
  - No visible flicker or layout jump when removing rows.

Once this step is complete, Step 29 can build on it to **open and re-use** saved artifacts more deeply in the assistant flow.


