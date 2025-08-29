# VibePokingAgent Makefile

.PHONY: help install run test clean lint format

# Default target
help:
	@echo "VibePokingAgent - Available commands:"
	@echo "  install    - Install dependencies using uv"
	@echo "  run        - Run the main application"
	@echo "  clean      - Clean cache and temporary files"

# Install dependencies
install:
	uv sync

# Run the main application
run:
	uv run python -m src.main

# Clean cache and temporary files
clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -delete
	rm -rf .pytest_cache/
	rm -rf .coverage
	rm -rf htmlcov/

# Update dependencies
update:
	uv lock --upgrade

# Create virtual environment
venv:
	uv venv
