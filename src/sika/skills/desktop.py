"""Safe, allowlisted Windows desktop actions. No shell command execution."""

from __future__ import annotations

import os
import re
import subprocess
import webbrowser
from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus, urlsplit


from .base import SkillResult


APP_ALIASES: dict[str, tuple[str, ...]] = {
    "notepad": ("notepad", "open notepad", "নোটপ্যাড খোলো", "নোটপ্যাড চালু করো"),
    "calculator": (
        "calculator",
        "calc",
        "open calculator",
        "open calc",
        "ক্যালকুলেটর খোলো",
        "ক্যালকুলেটর চালু করো",
    ),
    "file explorer": (
        "file explorer",
        "explorer",
        "open file explorer",
        "ফাইল এক্সপ্লোরার খোলো",
    ),
}


class DesktopSkill:
    name = "desktop"
    description = "Open a small set of approved Windows applications and folders."

    def __init__(self, notes_dir: Path | None = None) -> None:
        self.notes_dir = notes_dir or (Path.home() / "Documents" / "SIKA Notes")

    def run(self, command: str) -> SkillResult:
        normalized = self._normalize(command)

        if normalized in {"what time is it", "tell me the time", "সময় বলো", "এখন কয়টা বাজে"}:
            now = datetime.now().astimezone().strftime("%I:%M %p")
            return SkillResult(True, f"It is {now}.")

        for app_name, aliases in APP_ALIASES.items():
            if normalized in aliases:
                return self._open_app(app_name)

        if normalized in {"open downloads", "open my downloads folder", "ডাউনলোডস খোলো"}:
            return self._open_folder(Path.home() / "Downloads", "Downloads")

        if normalized in {"open documents", "open my documents folder", "ডকুমেন্টস খোলো"}:
            return self._open_folder(Path.home() / "Documents", "Documents")

        if normalized in {"open desktop", "open my desktop", "ডেস্কটপ খোলো"}:
            return self._open_folder(Path.home() / "Desktop", "Desktop")

        search_command = self._strip_wake_phrase(command.strip())
        search_command = re.sub(r"\s+please$", "", search_command, flags=re.IGNORECASE)
        search = re.fullmatch(r"(?:search(?: the web)? for|google)\s+(.+)", search_command, re.IGNORECASE)
        if search:
            query = search.group(1).strip()
            if not query:
                return SkillResult(True, "Tell me what you would like me to search for.")
            search_url = "https://www.google.com/search?q=" + quote_plus(query)
            try:
                opened = webbrowser.open(search_url, new=2)
            except OSError:
                opened = False
            if not opened:
                return SkillResult(True, "I couldn't open the browser. Check that a default browser is installed.")
            return SkillResult(True, f"Searching the web for {query}.")

        original = self._strip_wake_phrase(command.strip())
        original = re.sub(r"\s+please$", "", original, flags=re.IGNORECASE)
        website = re.fullmatch(r"open website\s+(https?://\S+)", original, re.IGNORECASE)
        if website:
            return self._open_website(website.group(1))

        note = re.fullmatch(r"(?:create|save) note\s+(.+)", original, re.IGNORECASE | re.DOTALL)
        if note:
            return self._save_note(note.group(1).strip())

        return SkillResult(False, "")

    @staticmethod
    def _strip_wake_phrase(command: str) -> str:
        return re.sub(r"^(?:hey\s+)?sika[,:\s]+", "", command, flags=re.IGNORECASE).strip()

    @staticmethod
    def _normalize(command: str) -> str:
        value = DesktopSkill._strip_wake_phrase(command).lower()
        value = re.sub(r"[.!?]+$", "", value)
        value = re.sub(r"\s+please$", "", value)
        return re.sub(r"\s+", " ", value).strip()

    @staticmethod
    def _open_app(app_name: str) -> SkillResult:
        if os.name != "nt":
            return SkillResult(True, "This desktop shortcut is currently configured for Windows.")

        executables = {
            "notepad": ["notepad.exe"],
            "calculator": ["calc.exe"],
            "file explorer": ["explorer.exe"],
        }
        try:
            subprocess.Popen(executables[app_name], shell=False, close_fds=True)
        except OSError as exc:
            return SkillResult(True, f"I couldn't open {app_name}: {exc}")
        return SkillResult(True, f"Opened {app_name}.")

    @staticmethod
    def _open_folder(folder: Path, label: str) -> SkillResult:
        if not folder.exists():
            return SkillResult(True, f"Your {label} folder could not be found.")
        try:
            if os.name == "nt":
                os.startfile(str(folder))  # type: ignore[attr-defined]
            elif not webbrowser.open(folder.as_uri()):
                return SkillResult(True, f"I couldn't open {label}. Check that a file manager is available.")
        except OSError as exc:
            return SkillResult(True, f"I couldn't open {label}: {exc}")
        return SkillResult(True, f"Opened {label}.")

    @staticmethod
    def _open_website(raw_url: str) -> SkillResult:
        try:
            if (
                any(ord(char) < 32 or ord(char) == 127 for char in raw_url)
                or any(char.isspace() for char in raw_url)
                or "\\" in raw_url
            ):
                raise ValueError(
                    "Whitespace, control characters, and backslashes are not allowed in a website address."
                )
            parsed = urlsplit(raw_url)
            hostname = parsed.hostname
            # Accessing .port also validates malformed port syntax.
            _ = parsed.port
            if (
                parsed.scheme.lower() not in {"http", "https"}
                or not hostname
                or parsed.username is not None
                or parsed.password is not None
                or "\\" in hostname
                or any(char.isspace() for char in hostname)
            ):
                raise ValueError("Unsupported website address.")
        except ValueError:
            return SkillResult(
                True,
                "For safety, I can only open a normal HTTP or HTTPS website address "
                "without embedded credentials.",
            )

        try:
            opened = webbrowser.open(raw_url, new=2)
        except OSError:
            opened = False
        if not opened:
            return SkillResult(True, "I couldn't open the website. Check that a default browser is installed.")
        return SkillResult(True, f"Opening {hostname}.")

    def _save_note(self, text: str) -> SkillResult:
        if not text:
            return SkillResult(True, "Tell me what you want to save in the note.")
        try:
            self.notes_dir.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            target = self.notes_dir / f"note-{stamp}.txt"
            suffix = 1
            while True:
                try:
                    # Exclusive creation prevents an existing note from ever being overwritten.
                    with target.open("x", encoding="utf-8") as note_file:
                        note_file.write(text + "\n")
                    break
                except FileExistsError:
                    target = self.notes_dir / f"note-{stamp}-{suffix}.txt"
                    suffix += 1
        except OSError as exc:
            return SkillResult(True, f"I couldn't save that note: {exc}")
        return SkillResult(True, f"Saved your note in {self.notes_dir}.")
