from __future__ import annotations

import argparse
from pathlib import Path

from rabbit_demo.cli_ui import emit_success, print_progress, run_cli_action
from rabbit_demo.registry import compare_demo_runs, list_demo_runs


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Inspect the SQLite history of WeterAIlocal demo runs.")
    parser.add_argument("--output-dir", default="04_wynik_eksportu", help="Output directory containing release_registry.sqlite.")
    parser.add_argument("--limit", type=int, default=10, help="Maximum number of recent runs to list.")
    parser.add_argument("--compare-latest", action="store_true", help="Compare the two newest runs in the registry.")
    parser.add_argument("--baseline-run-id", help="Explicit baseline run id for comparison.")
    parser.add_argument("--candidate-run-id", help="Explicit candidate run id for comparison.")
    return parser.parse_args()


def main() -> int:
    def run() -> int:
        args = parse_args()
        output_root = Path(args.output_dir).resolve()
        print_progress(f"Reading release history from {output_root}...")
        history = list_demo_runs(output_root, limit=args.limit)

        comparison = None
        if args.compare_latest or args.baseline_run_id or args.candidate_run_id:
            comparison = compare_demo_runs(
                output_root,
                baseline_run_id=args.baseline_run_id,
                candidate_run_id=args.candidate_run_id,
            )

        payload = {
            "history": history,
            "comparison": comparison,
        }
        emit_success(
            "HISTORY COMPLETE",
            payload,
            summary_lines=[
                f"Database: {history['database_path']}",
                f"Recent runs returned: {history['run_count']}",
                *(
                    [
                        f"Compared baseline {comparison['baseline']['run_id']} -> candidate {comparison['candidate']['run_id']}",
                    ]
                    if comparison
                    else []
                ),
            ],
        )
        return 0

    return run_cli_action(
        run,
        action="history inspection",
        hint="Run demo.py at least once to create release_registry.sqlite before inspecting history.",
    )


if __name__ == "__main__":
    raise SystemExit(main())
