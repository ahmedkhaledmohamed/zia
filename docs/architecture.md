# Zia component boundaries

The FastAPI application in `backend/gateway/gateway/main.py` exposes versioned HTTP endpoints. Vercel starts it through `backend/api/index.py`. The backend owns household-scoped persistence, planning agents, recipe validation, serving arithmetic, saved artifacts and grocery sessions. Its database and provider credentials remain in the service environment.

The iOS SwiftUI application and Android Compose application are independent native clients. They own presentation, local state, platform authentication integration and widgets. Shared examples describe their HTTP boundary; they do not make the native clients share application code.

Meal planning selects validated recipe IDs and derives structured meals and groceries from those recipes. Saved-plan shopping reloads the household-authorized artifact, rechecks current exclusions and optionally subtracts current pantry stock. Measured amounts remain fractional; unknown totals remain unknown. Ingredient filtering does not certify product labels or cross-contact safety.

Backend deployment uses the existing `parenting-assistant-api` Vercel project and the `backend` root directory. Mobile applications keep their own release processes and versions. Backend API compatibility must allow already-distributed clients to continue operating while new mobile releases await store approval.

Current verification covers backend tests with provider/persistence test doubles, clean-runtime imports and native model checks. Full authenticated device journeys, live provider quality and production database behavior beyond health checks require separately scoped verification.
