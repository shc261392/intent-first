# make test / lint   quick checks, the same as the CI
# make check         everything, before a release: every supported Python, lint, build, install (needs uv)
# make dist          the files of a release, in dist/
PYTHON ?= python3
PYTHONS = 3.11 3.12 3.13 3.14 3.15

.PHONY: test lint check dist

test:
	$(PYTHON) -m unittest discover -s tests

lint:
	uvx ruff check src tests scripts examples
	uvx --from shellcheck-py shellcheck install.sh

check: lint
	@set -e; for v in $(PYTHONS); do echo "== Python $$v"; uv run --no-project --python $$v python -m unittest discover -s tests; done
	$(MAKE) dist
	uvx --from "$$(ls dist/*.whl)" intent-first --version

dist:
	rm -rf dist
	$(PYTHON) scripts/build_pyz.py
	uv build
	$(PYTHON) scripts/checksums.py
