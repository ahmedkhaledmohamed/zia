# API contract fixtures

`fixtures/meal_plan_contract.json` describes a canonical six-serving meal plan with recipe provenance and measured/unknown shopping amounts. `fixtures/grocery_session_contract.json` describes the matching persisted shopping response with an array of items, fractional numbers and an explicit null amount.

Backend HTTP workflow tests validate generated payloads against these examples. iOS model tests use ignored resource copies prepared by `scripts/prepare-contracts.py`; Android Kotlin/JVM tests load the canonical files directly. The native tests compile real application models rather than parallel test-only DTOs.

A fixture change is an API compatibility change: check the backend producer and both client consumers in one PR. Examples are synthetic and contain no household or production data. These fixtures cover the selected meal/shopping flow; they are not a complete OpenAPI or full-client conformance suite.
