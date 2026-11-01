import XCTest
#if canImport(ZiaModels)
@testable import ZiaModels
#else
@testable import ParentingAssistant
#endif

final class APIDateCodingTests: XCTestCase {
    private func decoder() -> JSONDecoder {
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = APIDateCoding.decodingStrategy
        return decoder
    }

    private func fixture() throws -> [String: Any] {
        #if SWIFT_PACKAGE
        let url = try XCTUnwrap(Bundle.module.url(forResource: "api_timestamp_contract", withExtension: "json",
                                                  subdirectory: "Fixtures"))
        #else
        let url = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
            .appendingPathComponent("Fixtures/api_timestamp_contract.json")
        #endif
        return try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [String: Any])
    }

    func testActualArtifactModelAcceptsBackendMicrosecondsAndOffset() throws {
        let packet = try fixture()
        let artifact = try decoder().decode(Artifact.self,
            from: JSONSerialization.data(withJSONObject: try XCTUnwrap(packet["artifact"])))
        XCTAssertEqual(artifact.id, 12)
        XCTAssertEqual(artifact.createdAt.timeIntervalSince1970,
                       try XCTUnwrap(packet["epoch_seconds"] as? Double), accuracy: 0.001)
    }

    func testWholeSecondsAndFractionalSecondsReferToTheSameClock() throws {
        let packet = try fixture()
        let fractional = try decoder().decode(Date.self,
            from: JSONSerialization.data(withJSONObject: packet["equivalent_utc"] as Any, options: .fragmentsAllowed))
        let whole = try decoder().decode(Date.self,
            from: JSONSerialization.data(withJSONObject: packet["whole_seconds"] as Any, options: .fragmentsAllowed))
        XCTAssertEqual(fractional.timeIntervalSince(whole), 0.123456, accuracy: 0.001)
    }

    func testInvalidTimestampsDoNotBecomeInventedDates() throws {
        for value in ["not-a-date", "2026-11-01", "", "2026-11-01T10:30:45"] {
            let data = try JSONSerialization.data(withJSONObject: value, options: .fragmentsAllowed)
            XCTAssertThrowsError(try decoder().decode(Date.self, from: data))
        }
    }
}
