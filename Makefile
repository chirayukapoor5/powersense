.PHONY: setup calculate simulate firmware-test verify report web-build

setup:
	python3 -m venv .venv
	.venv/bin/python -m pip install -r requirements.txt
	npm ci --prefix web
	cd web && npx playwright install chromium

calculate simulate firmware-test verify report web-build:
	.venv/bin/python scripts/verify.py $@
