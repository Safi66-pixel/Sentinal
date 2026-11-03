PYTHON := .venv/bin/python

.PHONY: install test compile local-up local-up-reset local-down local-status local-logs kafka-up kafka-down

install:
	.venv/bin/python -m pip install -r requirements.txt

compile:
	$(PYTHON) -m compileall -q collector ingestion processing storage models alerting api dashboard experiments scripts tests

test:
	$(PYTHON) -m pytest tests -q

local-up:
	bash scripts/start_local.sh

local-up-reset:
	bash scripts/start_local.sh --reset-data

local-down:
	bash scripts/stop_local.sh

local-status:
	bash scripts/status_local.sh

local-logs:
	tail -n 50 runtime/api.log runtime/dashboard.log runtime/collector.log

kafka-up:
	docker compose up -d kafka

kafka-down:
	docker compose stop kafka
