from __future__ import annotations

import argparse
from pathlib import Path

from rabbit_demo import clean_source_data
from rabbit_demo.cli_ui import emit_success, print_progress, run_cli_action


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Clean and deduplicate source image folders.")
    parser.add_argument("--project-root", default=".", help="Project root containing the source image folders.")
    parser.add_argument("--source-dir", default="01_surowe_z_bing", help="Source image directory name.")
    parser.add_argument(
        "--cleaned-dir",
        default="01_surowe_z_bing_cleaned",
        help="Destination directory for cleaned and deduplicated source images.",
    )
    return parser.parse_args()


def main() -> int:
    def run() -> int:
        args = parse_args()
        project_root = Path(args.project_root).resolve()
        print_progress(f"Cleaning source dataset in {project_root}...")
        summary = clean_source_data(
            project_root,
            source_dir_name=args.source_dir,
            cleaned_dir_name=args.cleaned_dir,
        )
        emit_success(
            "CLEANING COMPLETE",
            summary,
            summary_lines=[
                f"Cleaned dir: {summary.cleaned_dir}",
                f"Kept files: {summary.kept_files}",
                f"Invalid files removed: {summary.invalid_files}",
                f"Cross-category conflicts removed: {summary.removed_cross_category_conflicts}",
            ],
            next_step=f"python demo.py --project-root {project_root} --source-dir {summary.cleaned_dir}",
        )
        return 0
    return run_cli_action(
        run,
        action="dataset cleaning",
        hint="Run audit_data.py first and verify that the source dataset contains valid images in each category.",
    )


if __name__ == "__main__":
    raise SystemExit(main())
