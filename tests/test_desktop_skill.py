from urllib.parse import parse_qs, urlparse

from sika.skills.base import SkillResult
from sika.skills.desktop import DesktopSkill


def test_unknown_command_is_not_handled():
    result = DesktopSkill().run("run an arbitrary shell command")

    assert result.handled is False
    assert result.message == ""


def test_unsafe_website_scheme_is_rejected(monkeypatch):
    opened = []
    monkeypatch.setattr(
        "sika.skills.desktop.webbrowser.open",
        lambda *args, **kwargs: opened.append(args),
    )

    result = DesktopSkill().run("open website javascript:alert(1)")

    assert result.handled is False
    assert opened == []


def test_embedded_website_credentials_are_rejected(monkeypatch):
    opened = []
    monkeypatch.setattr(
        "sika.skills.desktop.webbrowser.open",
        lambda *args, **kwargs: opened.append(args),
    )

    result = DesktopSkill().run("open website https://user:pass@example.com")

    assert result.handled is True
    assert "without embedded credentials" in result.message
    assert opened == []


def test_search_query_is_encoded_and_preserves_case(monkeypatch):
    opened = []

    def fake_open(url, **kwargs):
        opened.append(url)
        return True

    monkeypatch.setattr("sika.skills.desktop.webbrowser.open", fake_open)
    result = DesktopSkill().run("Hey SIKA, search for Python AsyncIO Guide")

    assert result.handled is True
    assert len(opened) == 1
    query = parse_qs(urlparse(opened[0]).query)["q"][0]
    assert query == "Python AsyncIO Guide"



def test_open_website_rejects_embedded_credentials(monkeypatch):
    opened = []
    monkeypatch.setattr(
        "sika.skills.desktop.webbrowser.open",
        lambda *args, **kwargs: opened.append(args),
    )

    result = DesktopSkill().run("open website https://user:password@example.com")

    assert result.handled
    assert "without embedded credentials" in result.message
    assert opened == []


def test_open_website_rejects_malformed_ipv6_address(monkeypatch):
    opened = []
    monkeypatch.setattr(
        "sika.skills.desktop.webbrowser.open",
        lambda *args, **kwargs: opened.append(args),
    )

    result = DesktopSkill().run("open website https://[not-an-ipv6-address]")

    assert result.handled
    assert "normal HTTP or HTTPS" in result.message
    assert opened == []


def test_open_website_rejects_backslash_authority_confusion(monkeypatch):
    opened = []
    monkeypatch.setattr(
        "sika.skills.desktop.webbrowser.open",
        lambda *args, **kwargs: opened.append(args),
    )

    result = DesktopSkill().run(r"open website https://example.com\@trusted.com")

    assert result.handled
    assert "normal HTTP or HTTPS" in result.message
    assert opened == []


def test_open_website_reports_browser_failure(monkeypatch):
    monkeypatch.setattr(
        "sika.skills.desktop.webbrowser.open",
        lambda *args, **kwargs: False,
    )

    result = DesktopSkill().run("open website https://github.com")

    assert result.handled
    assert "couldn't open" in result.message


def test_search_preserves_query_case_and_escapes_it(monkeypatch):
    opened = []

    def fake_open(url, **kwargs):
        opened.append(url)
        return True

    monkeypatch.setattr("sika.skills.desktop.webbrowser.open", fake_open)
    result = DesktopSkill().run("Hey SIKA, search for Python AsyncIO Guide")

    assert result.handled
    query = parse_qs(urlparse(opened[0]).query)["q"][0]
    assert query == "Python AsyncIO Guide"
    assert "Python AsyncIO Guide" in result.message


def test_save_note_writes_utf8_text_without_overwriting(tmp_path):
    skill = DesktopSkill(notes_dir=tmp_path)

    first = skill.run("create note Buy milk and bread")
    second = skill.run("create note Remember the meeting")

    assert first.handled and second.handled
    notes = sorted(tmp_path.glob("note-*.txt"))
    assert len(notes) == 2
    assert {note.read_text(encoding="utf-8") for note in notes} == {
        "Buy milk and bread\n",
        "Remember the meeting\n",
    }


def test_bangla_calculator_alias_is_recognized(monkeypatch):
    opened_apps = []

    def fake_open_app(app_name):
        opened_apps.append(app_name)
        return SkillResult(True, f"Opened {app_name}.")

    monkeypatch.setattr(DesktopSkill, "_open_app", staticmethod(fake_open_app))
    result = DesktopSkill().run("ক্যালকুলেটর খোলো")

    assert result.handled
    assert opened_apps == ["calculator"]
    assert result.message == "Opened calculator."


def test_windows_app_launch_uses_fixed_executable_and_no_shell(monkeypatch):
    calls = []

    def fake_popen(args, **kwargs):
        calls.append((args, kwargs))
        return object()

    monkeypatch.setattr("sika.skills.desktop.os.name", "nt")
    monkeypatch.setattr("sika.skills.desktop.subprocess.Popen", fake_popen)

    result = DesktopSkill().run("open notepad")

    assert result.handled
    assert calls == [(["notepad.exe"], {"shell": False, "close_fds": True})]
