import Foundation
import SwiftUI

/// View model for managing pantry items
@MainActor
final class PantryVM: ObservableObject {
    @Published var pantryItems: [PantryItem] = []
    @Published var isLoading = false
    @Published var lastUpdated: Date?
    @Published var errorMessage: String?

    private let profileClient = ProfileClient()

    // MARK: - Load Pantry

    /// Load pantry items from backend
    func loadPantry() async {
        #if DEBUG
        print("PantryVM: Loading pantry...")
        #endif
        isLoading = true
        errorMessage = nil

        do {
            let pantry = try await profileClient.fetchPantry()
            self.pantryItems = pantry.items
            self.lastUpdated = pantry.lastUpdated
            #if DEBUG
            print("PantryVM: Loaded \(pantryItems.count) items from backend")
            #endif
        } catch {
            #if DEBUG
            print("PantryVM: Error loading pantry: \(error)")
            #endif
            self.errorMessage = "Failed to load pantry: \(error.localizedDescription)"
            // Load empty state on error
            self.pantryItems = []
        }

        isLoading = false
    }

    // MARK: - Add Item

    /// Add a new item to the pantry
    func addItem(_ item: PantryItem) async {
        #if DEBUG
        print("PantryVM: Adding item: \(item.name)")
        #endif

        // Optimistic update
        pantryItems.append(item)
        #if DEBUG
        print("PantryVM: Items after append: \(pantryItems.count)")
        #endif

        do {
            // Create updated pantry
            let pantry = Pantry(items: pantryItems, lastUpdated: Date())

            // Save to backend
            let updatedPantry = try await profileClient.updatePantry(pantry)
            self.pantryItems = updatedPantry.items
            self.lastUpdated = updatedPantry.lastUpdated
            #if DEBUG
            print("PantryVM: Items after backend update: \(pantryItems.count)")
            #endif
        } catch {
            // Revert on error
            #if DEBUG
            print("PantryVM: Error adding item: \(error)")
            #endif
            pantryItems.removeLast()
            self.errorMessage = "Failed to add item: \(error.localizedDescription)"
        }
    }

    // MARK: - Update Item

    /// Update an existing pantry item
    func updateItem(_ updatedItem: PantryItem) async {
        guard let index = pantryItems.firstIndex(where: { $0.id == updatedItem.id }) else {
            return
        }

        // Optimistic update
        let oldItem = pantryItems[index]
        pantryItems[index] = updatedItem

        do {
            // Create updated pantry
            let pantry = Pantry(items: pantryItems, lastUpdated: Date())

            // Save to backend
            let updatedPantry = try await profileClient.updatePantry(pantry)
            self.pantryItems = updatedPantry.items
            self.lastUpdated = updatedPantry.lastUpdated
        } catch {
            // Revert on error
            pantryItems[index] = oldItem
            self.errorMessage = "Failed to update item: \(error.localizedDescription)"
        }
    }

    // MARK: - Delete Items

    /// Delete items at the specified offsets
    func deleteItems(at offsets: IndexSet) async {
        // Store removed items for potential revert
        let removedItems = offsets.map { pantryItems[$0] }

        // Optimistic delete
        pantryItems.remove(atOffsets: offsets)

        do {
            // Create updated pantry
            let pantry = Pantry(items: pantryItems, lastUpdated: Date())

            // Save to backend
            let updatedPantry = try await profileClient.updatePantry(pantry)
            self.pantryItems = updatedPantry.items
            self.lastUpdated = updatedPantry.lastUpdated
        } catch {
            // Revert on error - re-insert at original positions
            for (offset, item) in zip(offsets, removedItems) {
                pantryItems.insert(item, at: min(offset, pantryItems.count))
            }
            self.errorMessage = "Failed to delete items: \(error.localizedDescription)"
        }
    }

    // MARK: - Check Item in Pantry

    /// Check if an item exists in the pantry (fuzzy match)
    func hasItem(named itemName: String) -> Bool {
        let normalizedSearchName = normalize(itemName)

        for item in pantryItems {
            let normalizedPantryName = normalize(item.name)

            // Exact match
            if normalizedSearchName == normalizedPantryName {
                return true
            }

            // Contains match
            if normalizedSearchName.contains(normalizedPantryName) ||
               normalizedPantryName.contains(normalizedSearchName) {
                return true
            }

            // Singular/plural match
            if normalizedSearchName.dropLast() == normalizedPantryName.dropLast() {
                return true
            }
        }

        return false
    }

    /// Normalize item name for comparison
    private func normalize(_ name: String) -> String {
        // Convert to lowercase and trim
        var normalized = name.lowercased().trimmingCharacters(in: .whitespacesAndNewlines)

        // Remove common words
        let wordsToRemove = ["fresh", "frozen", "organic", "whole", "sliced", "diced", "chopped"]
        for word in wordsToRemove {
            normalized = normalized.replacingOccurrences(of: "\\b\(word)\\b", with: "", options: .regularExpression)
        }

        // Clean up multiple spaces
        normalized = normalized.replacingOccurrences(of: "\\s+", with: " ", options: .regularExpression)

        return normalized.trimmingCharacters(in: .whitespacesAndNewlines)
    }
}