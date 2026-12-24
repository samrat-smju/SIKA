"""Small contract for SIKA's explicitly registered skills."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class SkillResult:
    handled: bool
    message: str
    should_speak: bool = True


class Skill(Protocol):
    name: str
    description: str

    def run(self, command: str) -> SkillResult:
        """Run a validated command or return handled=False."""
