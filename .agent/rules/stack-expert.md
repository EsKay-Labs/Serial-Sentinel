---
trigger: always_on
---

# 🧠 STACK EXPERT (BEST PRACTICES)

> **RULE:** Consult this for syntax and library usage.
> **SOURCE:** GEMINI.md (Constitutional Standards)

## 1. PYTHON STANDARDS (FORTRESS MODE)

### Style & Formatting
- **Type Hints:** 100% Coverage Required (Strict Mode). No Any.
- **Docstrings:** Google Style required for ALL public APIs.
- **Line Length:** Max 88 chars (Black).
- **Imports:** Structured (Future -> StdLib -> ThirdParty -> Local).

### Code Organization
- **File Size:** Max 400 lines (Target 200-300).
- **Class Size:** Max 300 lines (Methods < 50 lines).
- **Complexity:** Max 10 Cyclomatic Complexity per function.

### Error Handling
- Use custom exception hierarchy (SerialSentinelError).
- Log with context (logger.error(..., exc_info=True)).
- **FORBIDDEN:** Bare xcept:, silent failures.

### Recommended Pattern: Dependency Injection
`python
class SerialSentinelApp:
    def __init__(self, serial_manager: SerialManager):
        self._serial = serial_manager # Injected, not instantiated inside
` 

## 2. UI/UX (CustomTkinter)
- Use Grid layout with weights (No pack without expansion).
- Use ThemeManager for colors (No hardcoded hex codes).
- Accessibility: Keyboard nav, focus indicators, WCAG AA contrast.
