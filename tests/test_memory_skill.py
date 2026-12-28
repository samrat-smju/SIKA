"""Tests for the explicit remember and recall voice commands."""

from sika.memory import MemoryStore
from sika.skills.memory import MemorySkill


def test_remember_command_saves_memory(tmp_path):
    skill = MemorySkill(MemoryStore(tmp_path / "memory.sqlite3"))

    result = skill.run("Hey SIKA, remember my project: Windows desktop assistant")

    assert result.handled
    assert "Saved to SIKA memory" in result.message


def test_recall_command_returns_saved_memory(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite3")
    store.save("Project", "SIKA is a Windows desktop assistant")
    skill = MemorySkill(store)

    result = skill.run("recall Windows desktop")

    assert result.handled
    assert "SIKA is a Windows desktop assistant" in result.message


def test_unrelated_command_is_not_handled(tmp_path):
    skill = MemorySkill(MemoryStore(tmp_path / "memory.sqlite3"))

    result = skill.run("delete all my files")

    assert result.handled is False
