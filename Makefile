.PHONY: init
init:
	pip install -U pip
	pip install -e . --group dev

.PHONY: test
test:
	pytest tests/ -v

.PHONY: cov
cov:
	pytest tests/ --cov=whenever_sqlalchemy --cov-report=html --cov-report=term
	@echo "Coverage report: htmlcov/index.html"

.PHONY: format
format:
	ruff check --fix src/ tests/
	ruff format src/ tests/

.PHONY: typecheck
typecheck:
	mypy src/ tests/

.PHONY: lint
lint:
	ruff check src/ tests/

.PHONY: ci-lint
ci-lint: lint typecheck
	ruff format --check src/ tests/
	python -m build --sdist
	twine check dist/*

.PHONY: build
build:
	python -m build

.PHONY: clean
clean:
	rm -rf build/ dist/ src/**/__pycache__ **/__pycache__ *.egg-info **/*.egg-info \
		.mypy_cache/ .pytest_cache/ htmlcov/ .coverage*
