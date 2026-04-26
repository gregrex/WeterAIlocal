from __future__ import annotations

import argparse
from pathlib import Path

from rabbit_demo import predict_image
from rabbit_demo.cli_ui import emit_success, print_progress, run_cli_action


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run inference using the exported rabbit disease model.")
    parser.add_argument("image_path", help="Path to the image to classify.")
    parser.add_argument("--output-dir", default="04_wynik_eksportu", help="Directory containing exported artifacts.")
    parser.add_argument("--confidence-threshold", type=float, default=None, help="Override confidence threshold.")
    return parser.parse_args()


def main() -> int:
    def run() -> int:
        args = parse_args()
        output_dir = Path(args.output_dir).resolve()
        image_path = Path(args.image_path).resolve()
        print_progress(f"Running prediction for {image_path.name}...")
        result = predict_image(
            output_dir,
            image_path,
            confidence_threshold=args.confidence_threshold,
        )
        emit_success(
            "PREDICTION COMPLETE",
            result,
            summary_lines=[
                f"Image: {image_path}",
                f"Predicted label: {result['predicted_label']}",
                f"Raw predicted label: {result['raw_predicted_label']}",
                f"Confidence: {result['confidence']:.3f}",
            ],
        )
        return 0
    return run_cli_action(
        run,
        action="prediction",
        hint="Check that the image exists and that the output directory contains a valid exported model manifest.",
    )


if __name__ == "__main__":
    raise SystemExit(main())
