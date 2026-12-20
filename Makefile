.PHONY: install test lint format run docker

install:
	python -m pip install "pytest>=7.4,<9" -r requirements-dev.txt
	python -m pip install -e .

test:
	python -m pytest -q

lint:
	ruff check .
	ruff format --check .

format:
	ruff check --fix .
	ruff format .

run:
	reliefmesh --help

docker:
	docker build -t humanitarian-needs-triage-agents .
	docker run --rm humanitarian-needs-triage-agents
