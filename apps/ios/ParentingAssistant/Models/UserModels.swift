import Foundation

struct HouseholdPrefs: Codable {
    var adults: Int = 2
    var kidsAges: [Int] = []
    var allergies: [String] = []
    var cuisines: [String] = []
}
