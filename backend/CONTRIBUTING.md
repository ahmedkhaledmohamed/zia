# Contributing to Parenting Assistant Platform

Thank you for contributing! This document outlines our development workflow.

## 🔄 Git Workflow

We use a **branch-based workflow** with pull requests for all changes.

### Branch Strategy

- **`main`** - Production-ready code, protected branch
- **`develop`** - Integration branch for features, default branch for PRs
- **`feature/*`** - Feature branches (e.g., `feature/step-7-notifications`)
- **`fix/*`** - Bug fix branches (e.g., `fix/sse-parsing-error`)
- **`docs/*`** - Documentation updates (e.g., `docs/api-endpoints`)

### Development Process

#### 1. Create a Feature Branch

Always branch from `develop`:

```bash
git checkout develop
git pull origin develop
git checkout -b feature/your-feature-name
```

#### 2. Make Your Changes

- Write clear, focused commits
- Follow existing code style (ruff for Python)
- Add tests for new features
- Update documentation as needed

#### 3. Commit Conventions

Use conventional commit messages:

```
feat: add chores notification system
fix: resolve SSE stream parsing bug
docs: update API endpoint documentation
test: add unit tests for safety engine
refactor: simplify ModelRouter fallback logic
```

#### 4. Push Your Branch

```bash
git add .
git commit -m "feat: your feature description"
git push -u origin feature/your-feature-name
```

#### 5. Create a Pull Request

1. Go to GitHub repository
2. Click **"Compare & pull request"** button
3. Set base branch to **`develop`** (not `main`)
4. Fill out the PR template:
   - **Title**: Clear, descriptive summary
   - **Description**: What changed and why
   - **Testing**: How you tested the changes
   - **Screenshots**: If UI changes (for iOS)
5. Request review if needed
6. Ensure CI checks pass

#### 6. Code Review

- Address review comments
- Push new commits to the same branch
- PR updates automatically
- Once approved, squash and merge

#### 7. Merge to Main

Periodically, `develop` is merged to `main` via PR for releases.

## 🧪 Testing Requirements

### Backend (Platform)

Before creating a PR, ensure:

```bash
# All smoke tests pass
make smoke_meals
make smoke_chores
make smoke_routines

# Evals pass (if applicable)
make evals

# Pytest suite passes
make tests
```

### Frontend (iOS)

- App builds without errors
- Manual testing on simulator
- No Xcode warnings for your changes
- Sign in with Apple works
- SSE streaming works end-to-end

## 📝 Pull Request Template

Use this template for your PRs:

```markdown
## Description
Brief description of what this PR does.

## Type of Change
- [ ] Bug fix (non-breaking change which fixes an issue)
- [ ] New feature (non-breaking change which adds functionality)
- [ ] Breaking change (fix or feature that would cause existing functionality to not work as expected)
- [ ] Documentation update

## Changes
- Change 1
- Change 2
- Change 3

## Testing
Describe how you tested your changes:
- [ ] Tested locally with Docker Compose
- [ ] All smoke tests pass
- [ ] Manual testing on iOS simulator (if iOS changes)
- [ ] Verified SSE streaming works
- [ ] No regressions in existing features

## Screenshots (if applicable)
Add screenshots for UI changes.

## Checklist
- [ ] My code follows the project's code style
- [ ] I have performed a self-review of my code
- [ ] I have commented my code where necessary
- [ ] I have updated the documentation
- [ ] My changes generate no new warnings
- [ ] I have added tests that prove my fix is effective or that my feature works
- [ ] New and existing unit tests pass locally
- [ ] Any dependent changes have been merged and published
```

## 🚫 What NOT to Do

- ❌ Don't push directly to `main`
- ❌ Don't create PRs from `main`
- ❌ Don't merge without CI passing
- ❌ Don't include unrelated changes
- ❌ Don't commit secrets or API keys
- ❌ Don't commit large binary files

## 🔐 Secrets Management

- Never commit API keys, tokens, or secrets
- Use `.env` files (already in `.gitignore`)
- For CI, use GitHub Secrets
- Rotate any accidentally committed secrets immediately

## 📦 Dependencies

### Adding New Dependencies

**Backend (Python):**

1. Add to `gateway/pyproject.toml`
2. Rebuild containers: `make down && make up`
3. Document why the dependency is needed in PR

**Frontend (Swift):**

1. Add via Xcode: File → Add Package Dependencies
2. Or add to `Package.swift` if using SPM
3. Document in PR description

## 🐛 Reporting Issues

When reporting bugs:

1. Check existing issues first
2. Include steps to reproduce
3. Provide error messages/logs
4. Include environment info (OS, Docker version, etc.)
5. Add screenshots if relevant

## 💬 Questions?

- GitHub Discussions for general questions
- Issues for bug reports and feature requests
- PRs for code contributions

---

**Happy coding!** 🚀

Built with Claude Code 🤖
