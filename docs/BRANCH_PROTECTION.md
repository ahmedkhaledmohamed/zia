# Branch Protection Setup

This document explains how to configure branch protection rules to prevent merging broken code.

## GitHub Branch Protection Rules

### For `main` branch

Go to **Settings → Branches → Add rule** and configure:

#### Branch name pattern
```
main
```

#### Required settings

- [x] **Require a pull request before merging**
  - [x] Require approvals: 1 (or more for larger teams)
  - [x] Dismiss stale pull request approvals when new commits are pushed

- [x] **Require status checks to pass before merging**
  - [x] Require branches to be up to date before merging
  - Status checks that must pass:
    - `Build & Syntax Check` (from CI workflow)
    - `Tests` (from CI workflow)
    - `Migration Check` (from CI workflow)

- [x] **Require conversation resolution before merging**

- [x] **Do not allow bypassing the above settings**

#### Optional settings

- [ ] Require signed commits (if your team uses GPG signing)
- [ ] Require linear history (prevents merge commits)
- [x] Include administrators (recommended for consistency)

---

## Quick Setup via GitHub CLI

```bash
# For parenting-assistant-platform
gh api repos/ParentingAssistant/parenting-assistant-platform/branches/main/protection \
  --method PUT \
  --field required_status_checks='{"strict":true,"contexts":["Build & Syntax Check","Tests","Migration Check"]}' \
  --field enforce_admins=true \
  --field required_pull_request_reviews='{"required_approving_review_count":1,"dismiss_stale_reviews":true}'

# For parenting-assistant-ios
gh api repos/ParentingAssistant/parenting-assistant-ios/branches/main/protection \
  --method PUT \
  --field required_status_checks='{"strict":true,"contexts":["Build & Test"]}' \
  --field enforce_admins=true \
  --field required_pull_request_reviews='{"required_approving_review_count":1,"dismiss_stale_reviews":true}'
```

---

## Required Status Checks

### Backend (parenting-assistant-platform)

| Check Name | Description | Required |
|------------|-------------|----------|
| `Lint & Type Check` | Ruff linting and formatting | Optional |
| `Build & Syntax Check` | Python imports and syntax | **Yes** |
| `Tests` | pytest suite | **Yes** |
| `Migration Check` | Alembic migrations apply | **Yes** |

### iOS (parenting-assistant-ios)

| Check Name | Description | Required |
|------------|-------------|----------|
| `Build & Test` | Xcode build and tests | **Yes** |
| `SwiftLint` | Swift code style | Optional |

---

## What This Prevents

1. **Merging code that doesn't compile** - Build check catches syntax errors
2. **Merging code that breaks tests** - Test check ensures existing functionality works
3. **Merging incompatible migrations** - Migration check ensures DB changes apply cleanly
4. **Accidental force pushes to main** - Branch protection blocks this
5. **Merging without review** - Requires at least one approval

---

## Troubleshooting

### CI is not running on my PR

1. Check that the workflow file exists in `.github/workflows/`
2. Verify the `on:` trigger includes `pull_request`
3. Check if paths filter is excluding your changes

### Status checks show as "Expected"

The checks haven't run yet. This happens when:
- It's a new branch with no previous CI runs
- The workflow file was just added

Push a new commit to trigger the workflow.

### I need to bypass protection (emergency)

Admins can temporarily disable protection:
1. Go to Settings → Branches → main
2. Uncheck "Include administrators"
3. Make your emergency fix
4. **Re-enable immediately after**

⚠️ Only use this for production emergencies!
