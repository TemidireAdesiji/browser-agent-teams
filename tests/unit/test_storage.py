"""Unit tests for session storage backends."""

from __future__ import annotations

from pathlib import Path

import pytest

from browser_agent_teams.context.session import (
    SessionState,
)
from browser_agent_teams.exceptions import SessionNotFoundError
from browser_agent_teams.storage.filesystem import FilesystemStore
from browser_agent_teams.storage.memory import MemoryStore


def _make_state(task: str = "test task") -> SessionState:
    s = SessionState(task=task, agent_name="CodeExecutor")
    s.mark_running()
    return s


class TestMemoryStore:
    @pytest.mark.asyncio
    async def test_save_and_load(self) -> None:
        store = MemoryStore()
        state = _make_state()
        await store.save(state)
        loaded = await store.load(state.session_id)
        assert loaded.session_id == state.session_id

    @pytest.mark.asyncio
    async def test_load_missing_raises(self) -> None:
        store = MemoryStore()
        with pytest.raises(SessionNotFoundError):
            await store.load("nonexistent-id")

    @pytest.mark.asyncio
    async def test_delete(self) -> None:
        store = MemoryStore()
        state = _make_state()
        await store.save(state)
        await store.delete(state.session_id)
        with pytest.raises(SessionNotFoundError):
            await store.load(state.session_id)

    @pytest.mark.asyncio
    async def test_list_sessions(self) -> None:
        store = MemoryStore()
        s1 = _make_state("task1")
        s2 = _make_state("task2")
        await store.save(s1)
        await store.save(s2)
        ids = await store.list_sessions()
        assert s1.session_id in ids
        assert s2.session_id in ids

    @pytest.mark.asyncio
    async def test_delete_nonexistent_no_error(self) -> None:
        store = MemoryStore()
        # Should not raise
        await store.delete("does-not-exist")


class TestFilesystemStore:
    @pytest.mark.asyncio
    async def test_save_and_load(self, tmp_path: Path) -> None:
        store = FilesystemStore(tmp_path)
        state = _make_state("fs test")
        await store.save(state)
        loaded = await store.load(state.session_id)
        assert loaded.task == "fs test"

    @pytest.mark.asyncio
    async def test_load_missing_raises(self, tmp_path: Path) -> None:
        store = FilesystemStore(tmp_path)
        with pytest.raises(SessionNotFoundError):
            await store.load("nonexistent")

    @pytest.mark.asyncio
    async def test_persists_to_file(self, tmp_path: Path) -> None:
        store = FilesystemStore(tmp_path)
        state = _make_state()
        await store.save(state)
        expected = tmp_path / f"{state.session_id}.json"
        assert expected.exists()

    @pytest.mark.asyncio
    async def test_list_sessions(self, tmp_path: Path) -> None:
        store = FilesystemStore(tmp_path)
        s1 = _make_state()
        s2 = _make_state()
        await store.save(s1)
        await store.save(s2)
        ids = await store.list_sessions()
        assert len(ids) == 2
