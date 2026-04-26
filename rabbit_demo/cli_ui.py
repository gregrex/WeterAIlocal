from __future__ import annotations

import json
import sys
from dataclasses import asdict, is_dataclass
from typing import Any, Callable, Iterable


HANDLED_CLI_EXCEPTIONS = (
    FileNotFoundError,
    ValueError,
    RuntimeError,
    ModuleNotFoundError,
)


def print_progress(message: str) -> None:
    print(message, file=sys.stderr)


def emit_success(
    header: str,
    payload: Any,
    *,
    summary_lines: Iterable[str] | None = None,
    next_step: str | None = None,
) -> None:
    serializable_payload = asdict(payload) if is_dataclass(payload) else payload
    print(header)
    print(json.dumps(serializable_payload, indent=2, ensure_ascii=False))

    details = list(summary_lines or [])
    if not details and next_step is None:
        return

    print(f"{header}:", file=sys.stderr)
    for line in details:
        print(f"- {line}", file=sys.stderr)
    if next_step is not None:
        print(f"- Next: {next_step}", file=sys.stderr)


def exit_with_error(error: Exception, *, action: str, hint: str | None = None) -> int:
    print(f"ERROR: {action} failed.", file=sys.stderr)
    print(f"Reason: {error}", file=sys.stderr)
    if hint:
        print(f"Hint: {hint}", file=sys.stderr)
    return 1


def run_cli_action(
    callback: Callable[[], int],
    *,
    action: str,
    hint: str | None = None,
) -> int:
    try:
        return callback()
    except HANDLED_CLI_EXCEPTIONS as error:
        return exit_with_error(error, action=action, hint=hint)
