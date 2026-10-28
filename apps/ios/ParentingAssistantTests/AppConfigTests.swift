import XCTest
@testable import ParentingAssistant

final class AppConfigTests: XCTestCase {

    func testBaseURLIsNotNil() {
        let url = AppConfig.baseURL
        XCTAssertNotNil(url)
        XCTAssertFalse(url.absoluteString.isEmpty)
    }

    func testBaseURLUsesHTTPS() {
        let url = AppConfig.baseURL
        XCTAssertEqual(url.scheme, "https", "Production base URL must use HTTPS")
    }
}
