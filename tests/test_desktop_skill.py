from urllib.parse import parse_qs, urlparse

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
