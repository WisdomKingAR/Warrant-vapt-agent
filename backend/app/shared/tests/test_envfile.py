"""Env file loader tests."""

import os

from app.shared.envfile import load_env_files, parse_env_text


def test_parse_handles_comments_quotes_spaces_and_export():
    text = '# note\n\nA=1  \n  B = "two words"\nexport C=\'3\'\nBROKEN\nD=x=y\n'
    assert parse_env_text(text) == {"A": "1", "B": "two words", "C": "3", "D": "x=y"}


def test_shell_value_wins_and_file_fills_the_rest(tmp_path, monkeypatch):
    (tmp_path / "app.env").write_text("WARRANT_T1=from_file\nWARRANT_T2=from_file\n", encoding="utf-8")
    monkeypatch.setenv("WARRANT_T1", "from_shell")
    monkeypatch.delenv("WARRANT_T2", raising=False)
    assert load_env_files(tmp_path)
    assert os.environ["WARRANT_T1"] == "from_shell"
    assert os.environ["WARRANT_T2"] == "from_file"
    monkeypatch.delenv("WARRANT_T2", raising=False)


def test_missing_files_are_fine(tmp_path):
    assert load_env_files(tmp_path) == []
