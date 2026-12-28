# SIKA — Voice Desktop Assistant

SIKA is a Windows-first desktop voice assistant built with Python and PySide6. It supports push-to-talk voice input, spoken responses, a small allowlist of desktop actions, web search, note creation, and basic calculations.

## Features

- Draggable, always-on-top floating orb with animated activity states
- Push-to-talk desktop interface
- Speech recognition with bounded listening timeouts
- Asynchronous text-to-speech worker to keep the UI responsive
- Safe, allowlisted desktop actions; no arbitrary shell execution
- Web search and URL validation
- Local note creation without overwriting existing notes
- Private local SQLite memory with explicit `remember title: details` and `recall keyword` commands
- English and Bangla-friendly command handling

## Requirements

- Windows 10/11
- Python 3.11, 3.12, or 3.13
- A working microphone and speakers

## Quick start (Windows)

1. Download or clone this repository.
2. Open PowerShell in the project folder.
3. Run:

   ```powershell
   .\SETUP-WINDOWS.ps1
   ```

4. Start SIKA:

   ```powershell
   .\start-sika.bat
   ```

## Development and tests

Install development dependencies and run checks:

```powershell
python -m pip install -e ".[dev]"
python -m compileall -q src tests
ruff check .
pytest -q
```

The PySide6 UI smoke test is skipped in environments where PySide6 is unavailable. Actual microphone and Windows desktop integration should be tested on a Windows machine with audio hardware.

## Safety notes

SIKA uses a fixed allowlist for desktop actions and does not execute arbitrary spoken text as a shell command. Review any action before expanding the allowlist. Speech recognition may use an online provider depending on configuration; do not speak passwords or other sensitive information.

## Project status

The floating orb and local memory are being developed in the Windows-only feature branch. This remains an evolving desktop assistant: wake-word listening, AI provider connections, approval-gated file operations, expanded automation and a signed Windows installer are not yet complete. Audio device compatibility and the packaged application must be validated on the target Windows machine.
