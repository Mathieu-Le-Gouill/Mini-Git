.PHONY: install dev clean

install:
	pip install .

dev:
	pip install -e .

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -name "*.pyc" -delete
	rm -rf *.egg-info src/*.egg-info
