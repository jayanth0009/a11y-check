.PHONY: test check report

test:
	python -m unittest discover -s tests -v

check:
	python -m a11ycheck examples/

report:
	python -m a11ycheck examples/ --format html --out report.html
