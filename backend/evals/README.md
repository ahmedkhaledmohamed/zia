# Evals

We run:
- **RAG quality (recipes)** using RAGAS faithfulness & answer relevance.
- **End-to-end smoke** for meals/chores/routines modes.

Trigger locally: `make evals`

CI: runs on PR; fails if score regression > threshold.
