# 🗺️ ARCHITECTURE & DEPENDENCIES

> **RULE:** Read this before importing files.

## 1. CORE STRUCTURE

- **Entry Point:** `SerialSentinel_GUI/main.py` (Triggered by `Serial Sentinel.cmd`)
- **Dependency Map:**
  - `SerialSentinel_GUI/`: Presentation Layer (CustomTkinter) & Service Layer.
  - `SerialSentinel_MCP_Server/`: TypeScript MCP Server for AI integration.
  - `tests/`: Pytest suite (Unit, Integration, E2E).
  - `logs/`: Application logs.

## 2. KEY COMMANDS

- **Build/Run:** `Serial Sentinel.cmd`
- **Tests:** `pytest --cov=SerialSentinel_GUI --cov-report=html --cov-fail-under=90` (from `GEMINI.md`)
- **Type Check:** `mypy SerialSentinel_GUI/ --strict`
