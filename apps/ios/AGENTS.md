# iOS

The existing `ParentingAssistant.xcodeproj` and `ParentingAssistant` scheme are the native application. Keep bundle identifiers and store release settings intact during structural changes.

- From the repository root, run `make contracts` before model tests. Generated fixture resources are ignored; edit `contracts/fixtures/`, not the generated copies.
- From this directory, `swift test` compiles the actual Foundation models and contract tests without a simulator.
- Unsigned SDK build: `xcodebuild -project ParentingAssistant.xcodeproj -scheme ParentingAssistant -destination 'generic/platform=iOS Simulator' CODE_SIGNING_ALLOWED=NO build`.
- Run SwiftLint for changed Swift files. An SDK build is not a device or authenticated user-journey test.
- Structured plans are authoritative. Preserve saved artifact IDs and numeric/null quantities through serialization.
- TestFlight and App Store publishing are separate from code merges. Read the machine's authorized iOS deployment instructions before an explicitly requested release; never use interactive Xcode account login or commit signing credentials.
