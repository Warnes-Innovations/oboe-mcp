# Copyright (C) 2026 Gregory R. Warnes
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# This file is part of Oboe MCP.
# For commercial licensing, contact greg@warnes-innovations.com

"""Tests for the OBOE_SESSIONS_DIR / --sessions-dir session-directory override."""

import json

import pytest

from oboe_mcp.cli import main
from oboe_mcp.locking import LOCK_FILENAME
from oboe_mcp.server import oboe_create, oboe_list_sessions
from oboe_mcp.session import oboe_sessions_dir, resolve_session_file

ITEMS = [{"title": "A", "urgency": 3, "importance": 3, "effort": 3, "dependencies": 1}]


def test_default_is_unchanged(tmp_path):
    assert oboe_sessions_dir(tmp_path) == (tmp_path / ".github" / "oboe_sessions").resolve()


def test_env_overrides_base_dir(tmp_path, monkeypatch):
    target = tmp_path / "elsewhere"
    monkeypatch.setenv("OBOE_SESSIONS_DIR", str(target))
    assert oboe_sessions_dir(tmp_path / "proj") == target.resolve()
    assert oboe_sessions_dir(None) == target.resolve()
    assert resolve_session_file("session_20260101_000000.json") == (
        target / "session_20260101_000000.json"
    ).resolve()


@pytest.mark.parametrize("value", ["", "   "])
def test_blank_env_is_unset(tmp_path, monkeypatch, value):
    monkeypatch.setenv("OBOE_SESSIONS_DIR", value)
    assert oboe_sessions_dir(tmp_path) == (tmp_path / ".github" / "oboe_sessions").resolve()


def test_env_expands_home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("OBOE_SESSIONS_DIR", "~/sess")
    assert oboe_sessions_dir(None) == (tmp_path / "sess").resolve()


def test_cli_flag_beats_env(tmp_path, monkeypatch):
    env_dir, flag_dir, proj = tmp_path / "env", tmp_path / "flag", tmp_path / "proj"
    proj.mkdir()
    monkeypatch.setenv("OBOE_SESSIONS_DIR", str(env_dir))
    items = tmp_path / "items.json"
    items.write_text(json.dumps(ITEMS))
    rc = main(["--base-dir", str(proj), "--sessions-dir", str(flag_dir),
               "create", "--title", "T", "--input-file", str(items)])
    assert rc == 0
    assert list(flag_dir.glob("session_*.json"))
    assert not env_dir.exists()
    assert not (proj / ".github").exists()


def test_cli_env_create_and_list(tmp_path, monkeypatch, capsys):
    target, proj = tmp_path / "sess", tmp_path / "proj"
    proj.mkdir()
    monkeypatch.setenv("OBOE_SESSIONS_DIR", str(target))
    items = tmp_path / "items.json"
    items.write_text(json.dumps(ITEMS))
    assert main(["--base-dir", str(proj), "create", "--title", "Relocated",
                 "--input-file", str(items)]) == 0
    capsys.readouterr()
    assert main(["--base-dir", str(proj), "sessions"]) == 0
    assert "Relocated" in capsys.readouterr().out
    assert not (proj / ".github").exists()


def test_server_tools_and_lock_file_use_override(tmp_path, monkeypatch):
    target, proj = tmp_path / "sess", tmp_path / "proj"
    proj.mkdir()
    monkeypatch.setenv("OBOE_SESSIONS_DIR", str(target))
    data = json.loads(oboe_create(
        base_dir=str(proj), title="S", description="d", items=ITEMS,
        session_file="session_20260314_120000.json",
    ))
    assert (target / "session_20260314_120000.json").exists()
    assert (target / "index.json").exists()
    assert (target / LOCK_FILENAME).exists()
    assert not (proj / ".github").exists()
    listed = json.loads(oboe_list_sessions(base_dir=str(proj)))
    assert listed["total"] == 1
    assert data["session_file"]


def test_empty_cli_flag_is_rejected_and_keeps_env(tmp_path, monkeypatch, capsys):
    env_dir = tmp_path / "env"
    monkeypatch.setenv("OBOE_SESSIONS_DIR", str(env_dir))
    rc = main(["--base-dir", str(tmp_path), "--sessions-dir", "  ", "sessions"])
    assert rc == 1
    assert "--sessions-dir must not be empty" in capsys.readouterr().err
    assert not (tmp_path / ".github").exists()
    assert not env_dir.exists()


def test_unusable_override_is_a_clean_error(tmp_path, monkeypatch, capsys):
    blocker = tmp_path / "blocker"
    blocker.write_text("x")
    monkeypatch.setenv("OBOE_SESSIONS_DIR", str(blocker / "sub"))
    rc = main(["--base-dir", str(tmp_path), "create", "--title", "t", "--items", "[]"])
    assert rc == 1
    assert "❌" in capsys.readouterr().err


def test_hidden_default_sessions_are_reported(tmp_path, monkeypatch, capsys):
    default = tmp_path / ".github" / "oboe_sessions"
    default.mkdir(parents=True)
    (default / "session_20260101_000000.json").write_text("{}")
    monkeypatch.setenv("OBOE_SESSIONS_DIR", str(tmp_path / "elsewhere"))
    (tmp_path / "elsewhere").mkdir()
    main(["--base-dir", str(tmp_path), "sessions"])
    err = capsys.readouterr().err
    assert "1 session(s)" in err and "not shown" in err


def test_trim_validates_base_dir_under_override(tmp_path, monkeypatch):
    from oboe_mcp.server import oboe_trim_sessions
    monkeypatch.setenv("OBOE_SESSIONS_DIR", str(tmp_path / "s"))
    out = oboe_trim_sessions(base_dir=str(tmp_path / "missing"), dry_run=True)
    assert out.startswith("ERROR")


def test_hidden_default_sessions_reported_for_fresh_override(tmp_path, monkeypatch, capsys):
    default = tmp_path / ".github" / "oboe_sessions"
    default.mkdir(parents=True)
    (default / "session_20260101_000000.json").write_text("{}")
    fresh = tmp_path / "not-yet-created"
    monkeypatch.setenv("OBOE_SESSIONS_DIR", str(fresh))
    assert main(["--base-dir", str(tmp_path), "sessions"]) == 0
    captured = capsys.readouterr()
    assert "1 session(s)" in captured.err
    assert str(fresh) in captured.out
