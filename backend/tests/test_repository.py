"""Tests for duplicate handling in SubmissionRepository."""

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from pymongo.errors import DuplicateKeyError

from app.db.repository import SUBMISSIONS, SubmissionRepository
from app.models import Submission

SHA = "a" * 64
NOW = datetime(2026, 12, 16, 12, 0, tzinfo=UTC)


def make_submission(**overrides: Any) -> Submission:
    data: dict[str, Any] = {
        "sha256": SHA,
        "filename": "cat.png",
        "mime": "image/png",
        "size": 1024,
        "created_at": NOW,
        "expires_at": NOW + timedelta(hours=24),
        "options": {"analyzers": ["lsb"], "password": None},
    }
    data.update(overrides)
    return Submission(**data)


class FakeCollection:
    def __init__(self, existing: dict[str, Any] | None = None) -> None:
        self.existing = existing
        self.last_query: dict[str, Any] | None = None

    async def insert_one(self, document: dict[str, Any]) -> None:
        raise DuplicateKeyError("duplicate key")

    async def find_one(self, query: dict[str, Any]) -> dict[str, Any] | None:
        self.last_query = query
        return self.existing


class FakeDatabase:
    def __init__(self, collection: FakeCollection) -> None:
        self._collection = collection

    def __getitem__(self, name: str) -> FakeCollection:
        assert name == SUBMISSIONS
        return self._collection


def test_add_returns_existing_on_duplicate_key() -> None:
    existing = make_submission()
    duplicate = make_submission()
    collection = FakeCollection(existing=existing.to_document())
    repo = SubmissionRepository(FakeDatabase(collection))  # type: ignore[arg-type]

    saved = asyncio.run(repo.add(duplicate))

    assert saved.id == existing.id
    assert collection.last_query == {
        "sha256": duplicate.sha256,
        "options_hash": duplicate.options_hash,
    }


def test_add_reraises_duplicate_key_when_missing() -> None:
    submission = make_submission()
    collection = FakeCollection(existing=None)
    repo = SubmissionRepository(FakeDatabase(collection))  # type: ignore[arg-type]

    with pytest.raises(DuplicateKeyError):
        asyncio.run(repo.add(submission))
