# Maya Project Maintenance Makefile
# Provides convenient commands for project maintenance tasks

.PHONY: help install dev-install clean test lint format docs deps security maintenance

# Default target
help:
	@echo "Maya Project Maintenance Commands"
	@echo "================================="
	@echo ""
	@echo "Setup Commands:"
	@echo "  install      Install project dependencies"
	@echo "  dev-install  Install development dependencies"
	@echo ""
	@echo "Code Quality:"
	@echo "  lint         Run linting checks"
	@echo "  format       Format code with black and isort"
	@echo "  quality      Run all code quality checks"
	@echo ""
	@echo "Testing:"
	@echo "  test         Run all tests"
	@echo "  test-unit    Run unit tests only"
	@echo "  test-integration  Run integration tests only"
	@echo "  test-performance  Run performance tests only"
	@echo ""
	@echo "Documentation:"
	@echo "  docs         Generate all documentation"
	@echo "  docs-api     Generate API documentation"
	@echo ""
	@echo "Dependencies:"
	@echo "  deps         Check dependency health"
	@echo "  deps-update  Update dependencies (dry run)"
	@echo "  deps-security  Check for security vulnerabilities"
	@echo ""
	@echo "Maintenance:"
	@echo "  maintenance  Run full project maintenance"
	@echo "  security     Run security audit"
	@echo "  clean        Clean temporary files"
	@echo ""
	@echo "Git Hooks:"
	@echo "  hooks-install  Install pre-commit hooks"
	@echo "  hooks-run      Run pre-commit hooks on all files"

# Installation
install:
	@echo "📦 Installing project dependencies..."
	pip install -e .

dev-install: install
	@echo "🛠️  Installing development dependencies..."
	pip install pre-commit safety bandit pip-audit black isort flake8 mypy autoflake pydocstyle
	pre-commit install

# Code Quality
lint:
	@echo "🔍 Running linting checks..."
	flake8 maya/ --max-line-length=100 --extend-ignore=E203,W503
	mypy maya/ --ignore-missing-imports --no-strict-optional

format:
	@echo "🎨 Formatting code..."
	black maya/ tests/ scripts/ --line-length=100
	isort maya/ tests/ scripts/ --profile=black --line-length=100
	autoflake --remove-all-unused-imports --remove-unused-variables --in-place --recursive maya/ tests/ scripts/

quality:
	@echo "✨ Running code quality checks..."
	python scripts/project_maintenance.py --code-quality-only

# Testing
test:
	@echo "🧪 Running all tests..."
	python scripts/project_maintenance.py --tests-only

test-unit:
	@echo "🧪 Running unit tests..."
	python -m maya.cli.commands.test unit

test-integration:
	@echo "🧪 Running integration tests..."
	python -m maya.cli.commands.test integration

test-performance:
	@echo "⚡ Running performance tests..."
	python -m maya.cli.commands.test performance

# Documentation
docs:
	@echo "📚 Generating all documentation..."
	python scripts/project_maintenance.py --docs-only

docs-api:
	@echo "📚 Generating API documentation..."
	python scripts/generate_docs.py --api-docs

# Dependencies
deps:
	@echo "📦 Checking dependency health..."
	python scripts/project_maintenance.py --dependencies-only

deps-update:
	@echo "📦 Checking for dependency updates (dry run)..."
	python scripts/update_dependencies.py --update --dry-run

deps-security:
	@echo "🔒 Checking for security vulnerabilities..."
	python scripts/update_dependencies.py --check-security

# Maintenance
maintenance:
	@echo "🚀 Running full project maintenance..."
	python scripts/project_maintenance.py

security:
	@echo "🔒 Running security audit..."
	bandit -r maya/ -f json -o bandit-report.json || true
	safety check --json || true
	@echo "📊 Security reports generated: bandit-report.json"

clean:
	@echo "🧹 Cleaning temporary files..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name "*.pyo" -delete 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -name ".DS_Store" -delete 2>/dev/null || true
	rm -f bandit-report.json safety-report.json pip-audit-report.json 2>/dev/null || true
	@echo "✅ Cleanup completed"

# Git Hooks
hooks-install:
	@echo "🪝 Installing pre-commit hooks..."
	pre-commit install

hooks-run:
	@echo "🪝 Running pre-commit hooks on all files..."
	pre-commit run --all-files

# CI/CD simulation
ci-local:
	@echo "🔄 Running local CI simulation..."
	make clean
	make hooks-run
	make test
	make docs
	make security
	@echo "✅ Local CI simulation completed"

# Quick development workflow
dev-check:
	@echo "⚡ Quick development checks..."
	make format
	make lint
	make test-unit
	@echo "✅ Development checks completed"

# Release preparation
release-prep:
	@echo "🚀 Preparing for release..."
	make maintenance
	make ci-local
	@echo "✅ Release preparation completed"