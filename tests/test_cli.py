from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from PIL import Image


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CATEGORIES = (
    "myksomatoza",
    "odgniecenia",
    "swierzbowiec_uszny",
    "wady_zgryzu",
    "zdrowy",
)


def create_source_images(root: Path, per_class: int = 8) -> None:
    for class_index, category in enumerate(CATEGORIES):
        category_dir = root / "01_surowe_z_bing" / category
        category_dir.mkdir(parents=True, exist_ok=True)
        for image_index in range(per_class):
            image = Image.new(
                "RGB",
                (32, 32),
                color=((class_index * 40) % 255, (image_index * 25) % 255, (class_index * 70) % 255),
            )
            image.save(category_dir / f"{image_index:03d}.jpg")


def run_cli(script_name: str, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(PROJECT_ROOT / script_name), *args],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=check,
    )


def parse_cli_output(completed: subprocess.CompletedProcess[str]) -> tuple[str, dict]:
    lines = [line for line in completed.stdout.splitlines() if line.strip()]
    return lines[0], json.loads("\n".join(lines[1:]))


def test_cli_scripts_complete_end_to_end(tmp_path: Path) -> None:
    create_source_images(tmp_path, per_class=10)

    audit_completed = run_cli(
        "audit_data.py",
        "--project-root",
        str(tmp_path),
    )
    audit_header, audit_payload = parse_cli_output(audit_completed)
    assert audit_header == "AUDIT COMPLETE"
    assert audit_payload["invalid_files"] == 0
    assert "Running dataset audit" in audit_completed.stderr
    assert "Next:" in audit_completed.stderr

    clean_completed = run_cli(
        "clean_data.py",
        "--project-root",
        str(tmp_path),
    )
    clean_header, clean_payload = parse_cli_output(clean_completed)
    assert clean_header == "CLEANING COMPLETE"
    assert clean_payload["cleaned_dir"] == "01_surowe_z_bing_cleaned"
    assert "Cleaning source dataset" in clean_completed.stderr

    demo_completed = run_cli(
        "demo.py",
        "--project-root",
        str(tmp_path),
        "--source-dir",
        "01_surowe_z_bing_cleaned",
        "--clean-samples-per-class",
        "6",
        "--train-images-per-class",
        "8",
        "--image-size",
        "16",
        "--batch-size",
        "4",
        "--epochs",
        "1",
        "--hidden-units",
        "32",
        "--export-format",
        "torchscript",
        "--archive-release",
        "--package-release",
    )
    demo_header, demo_payload = parse_cli_output(demo_completed)
    assert demo_header == "DEMO COMPLETE"
    assert demo_payload["export_format"] == "torchscript"
    assert demo_payload["archived_bundle_path"] == "04_wynik_eksportu/releases/0.1.0__01_surowe_z_bing_cleaned"
    assert demo_payload["release_package_path"] == "04_wynik_eksportu/releases/0.1.0__01_surowe_z_bing_cleaned.zip"
    assert demo_payload["required_processes_total"] == 4
    assert demo_payload["optional_processes_completed"] == 4
    assert demo_payload["registry_db_path"] == "04_wynik_eksportu/release_registry.sqlite"
    assert demo_payload["registry_run_id"]
    assert "Training demo model" in demo_completed.stderr
    assert "Production ready:" in demo_completed.stderr
    assert "Required processes:" in demo_completed.stderr
    assert "Optional processes:" in demo_completed.stderr
    assert "Release database:" in demo_completed.stderr
    assert "HTML report:" in demo_completed.stderr
    assert "Archived bundle:" in demo_completed.stderr
    assert "Release package:" in demo_completed.stderr

    history_completed = run_cli(
        "history.py",
        "--output-dir",
        str(tmp_path / "04_wynik_eksportu"),
    )
    history_header, history_payload = parse_cli_output(history_completed)
    assert history_header == "HISTORY COMPLETE"
    assert history_payload["history"]["run_count"] >= 1
    assert history_payload["history"]["runs"][0]["release_id"] == demo_payload["release_id"]
    assert history_payload["comparison"] is None
    assert "Reading release history" in history_completed.stderr
    assert "Database:" in history_completed.stderr

    predict_completed = run_cli(
        "predict.py",
        str(tmp_path / "03_gotowe_do_treningu" / "test" / CATEGORIES[0] / "000.jpg"),
        "--output-dir",
        str(tmp_path / "04_wynik_eksportu"),
    )
    predict_header, predict_payload = parse_cli_output(predict_completed)
    assert predict_header == "PREDICTION COMPLETE"
    assert predict_payload["raw_predicted_label"] in CATEGORIES
    assert "Predicted label:" in predict_completed.stderr


def test_predict_cli_returns_friendly_error_for_missing_image(tmp_path: Path) -> None:
    completed = run_cli(
        "predict.py",
        str(tmp_path / "missing.jpg"),
        "--output-dir",
        str(tmp_path / "04_wynik_eksportu"),
        check=False,
    )

    assert completed.returncode == 1
    assert completed.stdout.strip() == ""
    assert "ERROR: prediction failed." in completed.stderr
    assert "Hint:" in completed.stderr
    assert "Traceback" not in completed.stderr


def test_demo_cli_can_fail_quality_gate_with_real_exit_code(tmp_path: Path) -> None:
    create_source_images(tmp_path, per_class=10)
    clean_completed = run_cli(
        "clean_data.py",
        "--project-root",
        str(tmp_path),
    )
    assert clean_completed.returncode == 0

    completed = run_cli(
        "demo.py",
        "--project-root",
        str(tmp_path),
        "--source-dir",
        "01_surowe_z_bing_cleaned",
        "--clean-samples-per-class",
        "6",
        "--train-images-per-class",
        "8",
        "--image-size",
        "16",
        "--batch-size",
        "4",
        "--epochs",
        "1",
        "--hidden-units",
        "32",
        "--export-format",
        "torchscript",
        "--fail-on-quality-gate",
        check=False,
    )

    header, payload = parse_cli_output(completed)
    assert completed.returncode == 2
    assert header == "DEMO COMPLETE"
    assert payload["production_ready"] is False
    assert "Production ready: no" in completed.stderr
