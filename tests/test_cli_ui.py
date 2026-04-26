from __future__ import annotations

import pytest

from rabbit_demo.cli_ui import run_cli_action


def test_run_cli_action_formats_expected_errors(capsys: pytest.CaptureFixture[str]) -> None:
    def fail() -> int:
        raise ValueError("bad input")

    exit_code = run_cli_action(
        fail,
        action="demo pipeline",
        hint="Use valid CLI arguments.",
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "ERROR: demo pipeline failed." in captured.err
    assert "Reason: bad input" in captured.err
    assert "Hint: Use valid CLI arguments." in captured.err


def test_run_cli_action_preserves_unexpected_errors() -> None:
    def fail() -> int:
        raise TypeError("unexpected programmer error")

    with pytest.raises(TypeError, match="unexpected programmer error"):
        run_cli_action(fail, action="demo pipeline")
