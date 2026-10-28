# Zia workspace instructions

Read `README.md`, then select the requested component before loading background. Use `backend/AGENTS.md`, `apps/ios/AGENTS.md` or `apps/android/AGENTS.md`; do not recursively inventory unrelated components for a narrow task.

- The backend, iOS and Android applications release independently. A shared repository is not a requirement to release them together.
- Cross-client API changes include the canonical fixtures under `contracts/fixtures/` and meaningful producer/consumer checks. Preserve fractional quantities, explicit unknown values, recipe provenance and household authorization.
- Keep each native toolchain. Use the commands in the root Makefile rather than introducing a monorepo framework.
- Follow session approvals and the branch/PR workflow. Preserve imported Git histories; never rewrite or flatten them to simplify the repository.
- Keep credentials, personal records, raw prompts, signing files and local environment values out of source and logs. Use public package registries, never corporate registries.
- Do not run paid model evaluations, production data mutations, migrations, store releases or deployment changes unless those actions are authorized.
- Treat old implementation reports under `backend/` and archived business documents as historical context. Source code, current tests, release evidence and `docs/` are the current entry points.
