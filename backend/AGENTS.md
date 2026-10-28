# Backend

Run commands from `backend/` with Python 3.11+ and an activated virtual environment.

- Unit and HTTP/domain contracts: `PYTHONPATH=gateway python -m pytest gateway/tests -q`.
- Lint changed Python files using `ruff check`; compare legacy diagnostics against the base revision rather than hiding new findings.
- Vercel installs `api/requirements.txt`. Check application imports using that dependency set without test stubs; the larger developer installation can mask missing runtime dependencies.
- Shared examples live at `../contracts/fixtures/`. The meal workflow tests exercise the real orchestration and arithmetic with provider/persistence boundaries replaced.
- The existing Vercel project deploys this directory. Preserve `api/index.py`, its relative gateway lookup, and the daily cron path in `vercel.json`.
- `CRON_SECRET` is required for evaluations; do not enable paid evaluation jobs as part of a routine test run. Do not run production migration scripts as smoke tests.
