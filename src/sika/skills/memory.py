"""Explicit commands for saving and recalling local SIKA memories."""

from __future__ import annotations

import re

from ..memory import MemoryStore
from .base import SkillResult


class MemorySkill:
    name = "memory"
    description = "Save and recall user-requested facts in a local SQLite database."

    def __init__(self, store: MemoryStore | None = None) -> None:
        self.store = store or MemoryStore()

    def run(self, command: str) -> SkillResult:
        remember = re.fullmatch(
            r"\s*(?:hey\s+sika[, :]*\s*)?remember\s+(.+?):\s*(.+)\s*",
            command,
            flags=re.IGNORECASE | re.DOTALL,
        )
        if remember:
            title, content = remember.groups()
            try:
                self.store.save(title, content)
            except ValueError as exc:
                return SkillResult(True, str(exc))
            return SkillResult(True, f"Saved to SIKA memory: {title.strip()}.")

        recall = re.fullmatch(
            r"\s*(?:hey\s+sika[, :]*\s*)?(?:recall|remember what)\s+(.+?)\s*",
            command,
            flags=re.IGNORECASE | re.DOTALL,
        )
        if recall:
            query = recall.group(1).strip()
            memories = self.store.search(query, limit=5)
            if not memories:
                return SkillResult(True, f"I couldn't find a saved memory about {query}.")
            summary = " ".join(
                f"{item.title}: {item.content[:500]}" for item in memories
            )
            return SkillResult(True, f"I found {len(memories)} saved memories. {summary}")

        return SkillResult(False, "")
