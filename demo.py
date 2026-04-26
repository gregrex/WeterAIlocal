from __future__ import annotations

import argparse
from pathlib import Path

from rabbit_demo.pipeline import DemoConfig, run_demo
from rabbit_demo.cli_ui import emit_success, print_progress, run_cli_action


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the rabbit disease classifier demo pipeline.")
    parser.add_argument("--project-root", default=".", help="Project root containing the data folders.")
    parser.add_argument("--source-dir", default="01_surowe_z_bing", help="Source image directory used for dataset preparation.")
    parser.add_argument("--clean-samples-per-class", type=int, default=12)
    parser.add_argument("--train-images-per-class", type=int, default=48)
    parser.add_argument("--validation-split", type=float, default=0.2)
    parser.add_argument("--test-split", type=float, default=0.2)
    parser.add_argument("--image-size", type=int, default=48)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--epochs", type=int, default=6)
    parser.add_argument("--learning-rate", type=float, default=0.001)
    parser.add_argument("--hidden-units", type=int, default=128)
    parser.add_argument("--weight-decay", type=float, default=0.0001)
    parser.add_argument("--min-validation-accuracy", type=float, default=0.7)
    parser.add_argument("--min-test-accuracy", type=float, default=0.7)
    parser.add_argument("--prediction-confidence-threshold", type=float, default=0.6)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--export-format", choices=("auto", "torchscript", "onnx"), default="auto")
    parser.add_argument("--model-version", default="0.1.0")
    parser.add_argument("--dataset-version", default="auto")
    parser.add_argument("--release-id", default="auto")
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
                f"Release id: {summary.release_id}",
                f"Validation accuracy: {summary.validation_accuracy:.3f}",
                f"Test accuracy: {summary.test_accuracy:.3f}",
                f"Production ready: {'yes' if summary.production_ready else 'no'}",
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
