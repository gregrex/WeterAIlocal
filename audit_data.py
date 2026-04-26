from __future__ import annotations

import argparse
from pathlib import Path

from rabbit_demo import audit_source_data
from rabbit_demo.cli_ui import emit_success, print_progress, run_cli_action


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit source image folders for production readiness work.")
    parser.add_argument("--project-root", default=".", help="Project root containing the source image folders.")
    parser.add_argument("--source-dir", default="01_surowe_z_bing", help="Source image directory name.")
    return parser.parse_args()


def main() -> int:
    def run() -> int:
        args = parse_args()
        project_root = Path(args.project_root).resolve()
        print_progress(f"Running dataset audit in {project_root}...")
        summary = audit_source_data(project_root, args.source_dir)
        emit_success(
            "AUDIT COMPLETE",
            summary,
            summary_lines=[
                f"Source dir: {summary.source_dir}",
                f"Valid files: {summary.valid_files}",
                f"Invalid files: {summary.invalid_files}",
                f"Duplicate files: {summary.duplicate_file_count}",
            ],
            next_step=f"python clean_data.py --project-root {project_root}",
        )
        return 0
    return run_cli_action(
        run,
        action="dataset audit",
        hint="Check that the source directory exists and contains readable image files.",
    )


if __name__ == "__main__":
    raise SystemExit(main())
