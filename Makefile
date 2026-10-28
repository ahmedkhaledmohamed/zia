PYTHON ?= python3

.PHONY: contracts test test-backend test-ios test-android
contracts:
	python3 scripts/prepare-contracts.py

test-backend:
	cd backend && PYTHONPATH=gateway $(PYTHON) -m pytest gateway/tests -q

test-ios: contracts
	cd apps/ios && swift test

test-android:
	cd apps/android && ./gradlew -p model-tests test --no-daemon

test: test-backend test-ios test-android
