from __future__ import annotations

import argparse
from pathlib import Path

from rabbit_demo.pipeline import DemoConfig, run_demo
from rabbit_demo.cli_ui import emit_success, print_progress, run_cli_action


def parse_args() -> argparse.Namespace:
    defaults = DemoConfig(project_root=Path("."))
    parser = argparse.ArgumentParser(description="Run the rabbit disease classifier demo pipeline.")
    parser.add_argument("--project-root", default=".", help="Project root containing the data folders.")
    parser.add_argument("--source-dir", default="01_surowe_z_bing", help="Source image directory used for dataset preparation.")
    parser.add_argument("--clean-samples-per-class", type=int, default=defaults.clean_samples_per_class)
    parser.add_argument("--train-images-per-class", type=int, default=defaults.train_images_per_class)
    parser.add_argument("--validation-split", type=float, default=defaults.validation_split)
    parser.add_argument("--test-split", type=float, default=defaults.test_split)
    parser.add_argument("--image-size", type=int, default=defaults.image_size)
    parser.add_argument("--batch-size", type=int, default=defaults.batch_size)
    parser.add_argument("--epochs", type=int, default=defaults.epochs)
    parser.add_argument("--learning-rate", type=float, default=defaults.learning_rate)
    parser.add_argument("--hidden-units", type=int, default=defaults.hidden_units)
    parser.add_argument("--weight-decay", type=float, default=defaults.weight_decay)
    parser.add_argument("--min-validation-accuracy", type=float, default=defaults.min_validation_accuracy)
    parser.add_argument("--min-test-accuracy", type=float, default=defaults.min_test_accuracy)
    parser.add_argument("--prediction-confidence-threshold", type=float, default=defaults.prediction_confidence_threshold)
    parser.add_argument("--seed", type=int, default=defaults.seed)
    parser.add_argument("--export-format", choices=("auto", "torchscript", "onnx"), default=defaults.export_format)
    parser.add_argument("--model-version", default=defaults.model_version)
    parser.add_argument("--dataset-version", default="auto")
    parser.add_argument("--release-id", default="auto")
    parser.add_argument("--archive-release", action="store_true", help="Copy the generated release bundle into output_dir\\releases\\<release_id>.")
    parser.add_argument("--package-release", action="store_true", help="Create a ZIP package for the archived release bundle under output_dir\\releases\\<release_id>.zip.")
    parser.add_argument("--fail-on-quality-gate", action="store_true", help="Exit with a non-zero code if the model is not production-ready.")
    return parser.parse_args()


def main() -> int:
    def run() -> int:
        args = parse_args()
        config = DemoConfig(
            project_root=Path(args.project_root).resolve(),
            source_dir_name=args.source_dir,
            clean_samples_per_class=args.clean_samples_per_class,
            train_images_per_class=args.train_images_per_class,
            validation_split=args.validation_split,
            test_split=args.test_split,
            image_size=args.image_size,
            batch_size=args.batch_size,
            epochs=args.epochs,
            learning_rate=args.learning_rate,
            hidden_units=args.hidden_units,
            weight_decay=args.weight_decay,
            min_validation_accuracy=args.min_validation_accuracy,
            min_test_accuracy=args.min_test_accuracy,
            prediction_confidence_threshold=args.prediction_confidence_threshold,
            seed=args.seed,
            export_format=args.export_format,
            model_version=args.model_version,
            dataset_version=args.dataset_version,
            release_id=args.release_id,
            archive_release_bundle=args.archive_release,
            package_release_bundle=args.package_release,
        )
        print_progress(
            f"Training demo model from {config.source_dir_name} with release {config.release_id}..."
        )
        summary = run_demo(config)
        emit_success(
            "DEMO COMPLETE",
            summary,
            summary_lines=[
                f"Export format: {summary.export_format}",
                f"Export path: {summary.export_path}",
                f"HTML report: {summary.report_path}",
                f"Landing page: {summary.landing_page_path}",
                f"Release id: {summary.release_id}",
                f"Validation accuracy: {summary.validation_accuracy:.3f}",
                f"Test accuracy: {summary.test_accuracy:.3f}",
                f"Production ready: {'yes' if summary.production_ready else 'no'}",
                f"Required processes: {summary.required_processes_completed}/{summary.required_processes_total} completed",
                f"Optional processes: {summary.optional_processes_completed}/{summary.optional_processes_total} completed",
                *([f"Release database: {summary.registry_db_path}"] if summary.registry_db_path else []),
                *([f"Registry run id: {summary.registry_run_id}"] if summary.registry_run_id else []),
                *([f"Archived bundle: {summary.archived_bundle_path}"] if summary.archived_bundle_path else []),
                *([f"Release package: {summary.release_package_path}"] if summary.release_package_path else []),
            ],
            next_step=f"python predict.py <image_path> --output-dir {config.output_root}",
        )
        if args.fail_on_quality_gate and not summary.production_ready:
            return 2
        return 0
    return run_cli_action(
        run,
        action="demo pipeline",
        hint="Check dataset readiness, CLI numeric arguments, and optional ONNX/signing environment configuration.",
    )


if __name__ == "__main__":
    raise SystemExit(main())
