# this_file: tests/test_dialognano.py

from __future__ import annotations

import subprocess
import sys

import pytest

from playwrightauthor import dialognano, notice

REAL_SHOW_NOTICE = notice.show_notice  # conftest replaces it for each test


def test_notify_when_called_then_names_window_command_and_task(monkeypatch) -> None:
    monkeypatch.setattr(sys, "argv", ["/usr/local/bin/pypitrust"])
    assert dialognano.notify_interactive_task(
        task="Complete sign-in or captcha if prompted.",
        profile="google-primary",
        service="Gemini",
        port=9333,
    )
    message, title, port, _ = notice.show_notice.call_args.args
    assert title == "pypitrust needs you in Google Chrome for Testing"
    assert "Go to the “Google Chrome for Testing” window." in message
    assert "Site: Gemini" in message
    assert "google-primary" in message
    assert "Complete sign-in or captcha if prompted." in message
    assert port == 9333


@pytest.mark.parametrize(
    ("engine", "shown"),
    [
        ("cloak", "Chromium (CloakBrowser)"),
        ("chromium", "Google Chrome for Testing"),
        ("firefox", "Nightly (Playwright Firefox)"),
    ],
)
def test_notify_when_other_engine_then_uses_name_in_dock(engine, shown) -> None:
    dialognano.notify_interactive_task(
        task="t", profile="p", engine=engine, profile_dir="/data/p"
    )
    message, title, _, profile_dir = notice.show_notice.call_args.args
    assert shown in message and shown in title
    assert profile_dir == "/data/p"


@pytest.mark.parametrize(("platform", "closes"), [("darwin", True), ("linux", False)])
def test_notify_when_platform_differs_then_closing_promise_is_true(
    monkeypatch, platform, closes
) -> None:
    monkeypatch.setattr(sys, "platform", platform)
    dialognano.notify_interactive_task(task="t", profile="p")
    message = notice.show_notice.call_args.args[0]
    assert ("It closes after the command ends." in message) is closes


def test_notify_when_suppressed_then_shows_nothing() -> None:
    assert dialognano.notify_interactive_task(task="t", profile="p", suppress=True)
    notice.show_notice.assert_not_called()


@pytest.mark.parametrize(
    ("argv0", "expected"),
    [
        ("/usr/bin/pypitrust", "pypitrust"),
        ("/lib/playwrightauthor/__main__.py", "playwrightauthor"),
        ("-c", "A Python script"),
        ("", "A Python script"),
    ],
)
def test_requester_when_started_differently_then_readable(
    monkeypatch, argv0, expected
) -> None:
    monkeypatch.setattr(sys, "argv", [argv0])
    assert notice.requester() == expected


def test_show_notice_when_called_then_does_not_wait(monkeypatch, capsys) -> None:
    started = []
    monkeypatch.setattr(
        subprocess, "Popen", lambda cmd, **kw: started.append((cmd, kw))
    )
    assert REAL_SHOW_NOTICE("body", "title", 9333) is True
    command, options = started[0]
    assert "body" in command and "title" in command
    assert options["start_new_session"] is True
    assert "title\nbody" in capsys.readouterr().err


def test_show_notice_when_no_program_then_goes_on(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise OSError("missing")

    monkeypatch.setattr(subprocess, "Popen", fail)
    assert REAL_SHOW_NOTICE("body", "title") is True


@pytest.mark.parametrize("platform", ["win32", "linux"])
def test_notice_command_when_not_macos_then_runs_helper(monkeypatch, platform) -> None:
    monkeypatch.setattr(sys, "platform", platform)
    command = notice.notice_command("body", "title", 1)
    assert command[0] == sys.executable
    assert command[1].endswith("dialognano.py")
    assert command[2:] == ["body", "title"]
