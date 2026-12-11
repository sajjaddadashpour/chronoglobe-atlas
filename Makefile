# Chronoglobe Atlas data layer.
# validate checks the repository. test runs the fixture suite. bundle writes dist/.
# consistency checks that records agree with each other (dates as intervals) and writes a report.

PYTHON ?= python3
ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))

.PHONY: validate test bundle consistency

validate:
	cd "$(ROOT)" && $(PYTHON) -m verify

test:
	cd "$(ROOT)" && $(PYTHON) -m pytest -q verify/tests

bundle:
	cd "$(ROOT)" && $(PYTHON) -m verify.bundle --output dist

consistency:
	cd "$(ROOT)" && $(PYTHON) -m verify.consistency --report consistency-report.md
