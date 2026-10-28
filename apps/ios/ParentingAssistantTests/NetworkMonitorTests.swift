import XCTest
@testable import ParentingAssistant

@MainActor
final class NetworkMonitorTests: XCTestCase {

    func testSharedInstanceExists() {
        XCTAssertNotNil(NetworkMonitor.shared)
    }

    func testInitialStateIsConnected() {
        XCTAssertTrue(NetworkMonitor.shared.isConnected)
    }

    func testSingletonIdentity() {
        let a = NetworkMonitor.shared
        let b = NetworkMonitor.shared
        XCTAssertTrue(a === b)
    }
}
