# CloudVault Testing Documentation

## Test Stack

- **Pytest** (`pytest` + `pytest-django`)
- **Django Test Framework**
- **Coverage.py** (`pytest --cov`)

## Running the Test Suite

Run all tests:

```bash
python -m pytest
```

Run a specific module's tests:

```bash
python -m pytest files/tests/
python -m pytest tests/test_security_penetration.py
```

Run with coverage:

```bash
python -m pytest --cov=. --cov-report=term-missing
```

## Test Categories

1. **Core & Validator Matrix**: Path traversal, filename validation, checksums, and storage path helpers.
2. **Module Unit & Service Tests**: Dedicated test suites inside every Django app (`authentication`, `files`, `folders`, `sharing`, `versioning`, `search`, `previews`, `recyclebin`, `collaboration`, `security`, `audit`, `notifications`, `backups`, `storage`, `analytics`, `administration`, `users`).
3. **End-to-End Workflows**: Full upload -> preview -> version -> share -> trash -> restore -> backup -> restore pipelines.
4. **Security & Penetration Tests**: Unauthenticated access, cross-user isolation, Zip-Slip, malicious filenames, and permission enforcement.
5. **Concurrency & Stress Tests**: Concurrent uploads, bulk operations, and large-file handling.
