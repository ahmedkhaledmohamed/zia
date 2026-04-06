import XCTest
@testable import ParentingAssistant

@MainActor
final class VoiceInputServiceTests: XCTestCase {

    func testInitialStateIsIdle() {
        let service = VoiceInputService()
        XCTAssertEqual(service.state, .idle)
    }

    func testInitialTranscriptionIsEmpty() {
        let service = VoiceInputService()
        XCTAssertTrue(service.transcribedText.isEmpty)
    }

    func testResetClearsState() {
        let service = VoiceInputService()
        service.transcribedText = "hello world"
        service.reset()
        XCTAssertEqual(service.state, .idle)
        XCTAssertTrue(service.transcribedText.isEmpty)
    }

    func testAudioLevelStartsAtZero() {
        let service = VoiceInputService()
        XCTAssertEqual(service.audioLevel, 0.0)
    }

    func testVoiceStateEquatable() {
        XCTAssertEqual(VoiceInputService.VoiceState.idle, VoiceInputService.VoiceState.idle)
        XCTAssertEqual(VoiceInputService.VoiceState.listening, VoiceInputService.VoiceState.listening)
        XCTAssertNotEqual(VoiceInputService.VoiceState.idle, VoiceInputService.VoiceState.listening)
    }
}
