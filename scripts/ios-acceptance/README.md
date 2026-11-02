# iOS simulator acceptance

From the repository root, with Python 3.11+ and `backend/api/requirements.txt` installed in an isolated virtual environment:

```sh
caffeinate -i make test-ios-ui PYTHON=/path/to/venv/bin/python
```

Requires macOS, Xcode, an installed iPhone simulator/runtime, XcodeGen, and Docker with a local Unix-socket context. Keep the Mac fully awake and cool during acceptance. The temporary `caffeinate -i` assertion prevents idle sleep only while the command runs; forced, lid and thermal sleep can still interrupt it. Recorded journey durations above 120 seconds fail acceptance even if XCTest reports a pass, and appear in the retained summary. Dependencies use public repositories. The runner creates its own PostgreSQL/Redis containers and simulator, applies migrations only to that disposable database, and cleans them up after success or failure.

The real backend, native screens, validation and persistence execute. One-shot local fault cases cover generation HTTP failure, premature stream EOF, a lost save response after a real commit, and failed regeneration preserving a saved plan. Save recovery checks artifact identity and payload, not only row count. Inference, retrieval and embeddings are explicitly synthetic: this does not measure production model quality, latency, fresh Apple authentication, push delivery, Siri execution, calendar export or store behavior. Account sign-out/deletion use synthetic users; deletion also verifies independent-user preservation. Never use this runner to test personal or production data.

The native project is copied into temporary storage before applying a DEBUG simulator bootstrap. Shipping source and signing settings are not edited. The simulator app rejects nonlocal API requests; the API rejects provider hosts outside its synthetic transport. Reset and deletion helpers verify the database container's run label and exact loopback port before use. Local environment files are not loaded.

Optional arguments go through `IOS_UI_ARGS`:

```sh
caffeinate -i make test-ios-ui PYTHON=/path/to/venv/bin/python \
  IOS_UI_ARGS='--only test40BedtimeGenerateSaveAndRun --only test50ChoresGenerateAndSave'
```

`--output` selects a new private artifact directory; the default is a fresh temporary directory. `--package-cache` can reuse an existing Xcode SourcePackages checkout. `--source-root` selects an explicit local Zia checkout for validation. `--runtime` selects a specific installed iOS runtime; the default is the newest. `--delay-notification-seconds` injects a bounded delay only in the copied test app for startup fault testing. Tests have 120-second execution limits and the UI process has a selected-case limit capped at 20 minutes. Any failed, missing or timed-out selected case produces a nonzero exit. A green screen-navigation check does not imply external-service acceptance.

Retain `summary.json` (source revision, harness digest, Xcode and runtime), phase logs and `acceptance.xcresult`; screenshots are exported on success. Generated signing keys and runtime configuration are removed during cleanup. Do not upload an entire artifact directory without reviewing its contents. A first-launch splash stall is an open product finding from the initial acceptance run and must remain a failure when reproduced.

Fast safety and syntax checks run in iOS CI when the harness or Makefile changes. They use the standard library and Swift parser; they do not provision services, run paid models, or launch the full simulator suite. The full suite remains an explicit local acceptance command.
