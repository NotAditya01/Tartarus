"""MongoDB connection handling.

The whole backend shares one async client. It is opened once during
application startup, pinged to prove the server is really reachable,
and closed again on shutdown.
"""

import logging
from urllib.parse import urlsplit

from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

from app.config import settings

logger = logging.getLogger(__name__)

_client: AsyncMongoClient | None = None


def _safe_target(url: str) -> str:
    """Describe a MongoDB URL without leaking a username or password."""
    parts = urlsplit(url)
    host = parts.hostname or "localhost"
    port = parts.port or 27017
    return f"{host}:{port}"


def get_client() -> AsyncMongoClient:
    """Return the shared client.

    Raises:
        RuntimeError: if the application lifespan has not connected yet.
    """
    if _client is None:
        raise RuntimeError("MongoDB is not connected")
    return _client


def get_database() -> AsyncDatabase:
    """Return the database this service uses."""
    return get_client()[settings.mongodb_database]


async def connect() -> None:
    """Open the client and verify the server answers a ping."""
    global _client
    if _client is not None:
        return

    client = AsyncMongoClient(
        settings.mongodb_url,
        serverSelectionTimeoutMS=5000,
        tz_aware=True,
    )
    try:
        await client.admin.command("ping")
    except Exception:
        await client.close()
        raise

    _client = client
    logger.info(
        "Connected to MongoDB at %s (database=%s)",
        _safe_target(settings.mongodb_url),
        settings.mongodb_database,
    )


async def disconnect() -> None:
    """Close the shared client and release its sockets."""
    global _client
    if _client is None:
        return

    client, _client = _client, None
    await client.close()
    logger.info("MongoDB connection closed")
