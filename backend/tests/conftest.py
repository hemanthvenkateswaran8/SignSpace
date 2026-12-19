"""Test fixtures. Environment variables are set before the app is imported."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

_TEST_DB = Path(tempfile.gettempdir()) / "signspace_backend_test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB}"
os.environ["ENVIRONMENT"] = "test"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture()
def client() -> TestClient:
    _TEST_DB.unlink(missing_ok=True)
    with TestClient(app) as test_client:
        yield test_client
    _TEST_DB.unlink(missing_ok=True)
