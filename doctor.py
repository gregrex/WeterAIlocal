from __future__ import annotations

import argparse
from pathlib import Path

from rabbit_demo.cli_ui import emit_success, print_progress, run_cli_action
from rabbit_demo.contracts import DemoConfig
from rabbit_demo.health import run_doctor


def parse_args() -> argparse.Namespace:
    defaults = DemoConfig(project_root=Path("."))
    parser = argparse.ArgumentParser(description="Run WeterAIlocal preflight and release-health checks.")
    parser.add_argument("--project-root", default=".", help="Project root containing the data folders and output artifacts.")
    parser.add_argument("--source-dir", default="01_surowe_z_bing", help="Source image directory name.")
    parser.add_argument("--output-dir", default="04_wynik_eksportu", help="Output directory containing exported artifacts.")
    parser.add_argument(
        "--clean-samples-per-class",
        type=int,
        default=defaults.clean_samples_per_class,
        help="Minimum unique valid images required per category.",
    )
    parser.add_argument("--skip-source-dataset", action="store_true", help="Skip source dataset validation.")
    parser.add_argument("--skip-output-artifacts", action="store_true", help="Skip exported artifact validation.")
    parser.add_argument("--strict", action="store_true", help="Exit with code 2 when any warning or error is reported.")
    return parser.parse_args()


def main() -> int:
    def run() -> int:
        args = parse_args()
        project_root = Path(args.project_root).resolve()
        print_progress(f"Running environment doctor in {project_root}...")
        summary = run_doctor(
            project_root=project_root,
            source_dir_name=args.source_dir,
            output_dir_name=args.output_dir,
            clean_samples_per_class=args.clean_samples_per_class,
            check_dataset=not args.skip_source_dataset,
            check_artifacts=not args.skip_output_artifacts,
        )
        emit_success(
            "DOCTOR COMPLETE",
            summary,
            summary_lines=[
                f"Overall status: {summary.overall_status}",
                f"Checks: {len(summary.checks)}",
            ],
            next_step="python demo.py --project-root . --source-dir 01_surowe_z_bing_cleaned --export-format torchscript",
        )
        if args.strict and summary.overall_status != "ok":
            return 2
        return 0

    return run_cli_action(
        run,
        action="environment doctor",
        hint="Check project-root, dataset directory names, and optional manifest signing configuration.",
    )


if __name__ == "__main__":
    raise SystemExit(main())
