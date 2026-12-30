# Contributing to CloudVault

Thank you for contributing to CloudVault!

## Guidelines

1. **Zero External API Keys**: CloudVault must remain 100% functional locally without external API keys or paid cloud services.
2. **Branching**: Create focused feature or documentation branches from `main` (e.g. `feature/<module>` or `docs/<topic>`).
3. **Code Quality**: Follow PEP 8, add type hints and docstrings, and place business logic in `services.py`.
4. **Testing**: Ensure `python -m pytest` passes with zero failures before opening a Pull Request.
5. **Security**: Never bypass path validation, permission checks, or file upload validation.
