"""Tests for SIKA's local, persistent memory store."""

from __future__ import annotations

from sika.memory import MemoryStore


def test_memory_can_be_saved_and_recalled(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite3")

    memory_id = store.save("Project", "SIKA is a Windows desktop assistant.")
    results = store.search("Windows desktop")

    assert memory_id > 0
    assert len(results) == 1
    assert results[0].title == "Project"
    assert results[0].content == "SIKA is a Windows desktop assistant."


def test_saving_same_title_updates_existing_memory(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite3")

    first_id = store.save("Preference", "Dark theme")
    second_id = store.save("preference", "Dark and light themes")

    results = store.search("themes")
    assert second_id == first_id
    assert len(results) == 1
    assert results[0].content == "Dark and light themes"


def test_memory_delete_removes_only_selected_record(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite3")
    keep_id = store.save("Keep", "Keep this")
    remove_id = store.save("Remove", "Remove this")

    assert store.delete(remove_id) is True
    assert store.delete(remove_id) is False
    assert [item.id for item in store.list_recent()] == [keep_id]


def test_search_treats_wildcards_as_literal_text(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite3")
    store.save("Percent", "The value is 100% complete")

    assert len(store.search("%")) == 1
    assert store.search("_missing_") == []
