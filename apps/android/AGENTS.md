# Android

Keep the native Gradle/Kotlin/Compose project and use JDK 17. Dependency repositories are Google and Maven Central; do not use corporate Gradle initialization scripts or registries.

- From this directory, run `./gradlew -p model-tests test --no-daemon`. This isolated JVM project compiles the application's actual API models and reads the canonical fixtures in `contracts/fixtures/`.
- Full app build: `./gradlew :app:assembleDebug`. It requires the Android SDK and private Firebase configuration; do not fabricate production configuration or remove release requirements to make checks green.
- API quantities are JSON numbers or null. Grocery session items are an array; keep item units when checking or skipping ambiguous names.
- Kotlin contract tests do not establish feature parity with iOS. The existing UI still has incomplete meal/shopping behavior; keep those gaps explicit rather than expanding a structural migration into a feature rewrite.
- Keep `google-services.json`, keystores, signing properties and local SDK paths outside Git. Store publishing is separate from code merges.
