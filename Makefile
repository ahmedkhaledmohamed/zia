PYTHON ?= python3

.PHONY: contracts test test-backend test-backend-persistence test-ios test-ios-ui test-android
contracts:
	python3 scripts/prepare-contracts.py

test-backend:
	cd backend && PYTHONPATH=gateway $(PYTHON) -m pytest gateway/tests -q

test-backend-persistence:
	@$(PYTHON) -c 'import os, sys; sys.exit(0 if os.getenv("ZIA_TEST_DATABASE_URL") else "Set ZIA_TEST_DATABASE_URL to a disposable local PostgreSQL database")'
	PYTHONPATH=backend/gateway $(PYTHON) -m unittest discover -s backend/gateway/integration_tests -v

test-ios: contracts
	cd apps/ios && swift test

test-ios-ui:
	$(PYTHON) scripts/ios-acceptance/run.py $(IOS_UI_ARGS)

test-android:
	cd apps/android && ./gradlew -p model-tests test --no-daemon

test: test-backend test-ios test-android
