"""Integration tests for the FastAPI server."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from browser_agent_teams.config.settings import Settings
from browser_agent_teams.server.app import create_app


@pytest.fixture
def app(base_settings: Settings) -> FastAPI:
    return create_app(base_settings)


@pytest.mark.asyncio
async def test_health_endpoint(app: FastAPI) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_ready_endpoint(app: FastAPI) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        resp = await client.get("/ready")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_sessions_list_empty(app: FastAPI) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        resp = await client.get("/api/v1/sessions")
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_session_not_found(app: FastAPI) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        resp = await client.get("/api/v1/sessions/nonexistent-id")
    assert resp.status_code == 404
