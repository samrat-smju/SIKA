"""A small allowlist-based skill registry."""

from __future__ import annotations

from .base import SkillResult
from .desktop import DesktopSkill
from .memory import MemorySkill


class SkillRegistry:
    def __init__(self) -> None:
        self._skills = [MemorySkill(), DesktopSkill()]

    def dispatch(self, command: str) -> SkillResult:
        for skill in self._skills:
            result = skill.run(command)
            if result.handled:
                return result
        return SkillResult(False, "")
