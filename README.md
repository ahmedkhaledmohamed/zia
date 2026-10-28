# Zia

Zia is a family assistant with a FastAPI backend and native iOS and Android clients. This private monorepo is the source for active development. Each application keeps its own build system and release process.

## Choose the component

| Directory | Purpose | Local checks |
| --- | --- | --- |
| `backend/` | API, agents, recipes, persistence and evaluation tooling | `make test-backend` |
| `apps/ios/` | SwiftUI application and widgets | `make test-ios` |
| `apps/android/` | Kotlin/Compose application and widgets | `make test-android` |
| `contracts/` | Shared backend/client contract fixtures | Run the component checks after a contract change |
| `docs/` | Current architecture, priorities and migration record | Read the relevant document |

Start with the component's `AGENTS.md`. Current system boundaries are in [architecture](docs/architecture.md), active priorities in [product](docs/product.md), and preserved source revisions in [migration](docs/migration.md). Historical backend implementation notes remain under `backend/`; archived business prompts and legacy repositories are not current requirements.

## Run locally

Use Python 3.11+, Xcode for iOS, and JDK 17 for Android. Create and activate a Python virtual environment, then install the backend developer dependencies from public PyPI:

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install --index-url https://pypi.org/simple -e 'backend/gateway[dev]'
make test-backend
make test-ios
make test-android
```

The Android contract target compiles the actual API model source using Kotlin/JVM and does not need Android signing keys or Firebase configuration. It does not establish complete Android application or device behavior. The full Android app needs the Android SDK and its private Firebase configuration; native iOS compilation uses the existing Xcode project. See the component instructions for full build commands.

Normal tests use synthetic data and mocked provider/persistence I/O. Production environment files and credentials are unnecessary. Runtime environment examples live in `backend/.env.example`; keep real values outside Git.

## Contracts and releases

Edit canonical examples in `contracts/fixtures/`. `make contracts` prepares ignored resource copies for Swift tests. Backend tests validate their generated response against the same examples; Swift and Kotlin tests decode them using real application models.

CI is scoped to the changed component. Shared contract changes run all client contract checks and backend tests. Backend deployment uses the existing Vercel project with `backend` as its root directory. iOS and Android store releases remain separate, explicitly initiated operations; merging code does not publish a mobile app.
