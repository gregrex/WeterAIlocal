from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

from rabbit_demo.contracts import CATEGORIES, HealthCheckResult
from rabbit_demo.health import run_doctor
from rabbit_demo.pipeline import DemoConfig, clean_source_data, run_demo


PROJECT_ROOT = Path(__file__).resolve().parent.parent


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


def test_run_doctor_reports_missing_source_dataset(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "rabbit_demo.health.check_optional_onnx_stack",
        lambda: HealthCheckResult(
            name="optional-onnx-stack",
            status="ok",
            summary="optional stack mocked as available",
        ),
    )

    summary = run_doctor(tmp_path, check_artifacts=False)

    assert summary.overall_status == "error"
    source_check = next(check for check in summary.checks if check.name == "source-dataset")
    assert source_check.status == "error"
    assert "does not exist" in source_check.summary


def test_run_doctor_rejects_invalid_directory_names(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "rabbit_demo.health.check_optional_onnx_stack",
        lambda: HealthCheckResult(
            name="optional-onnx-stack",
            status="ok",
            summary="optional stack mocked as available",
        ),
    )

    summary = run_doctor(
        tmp_path,
        source_dir_name="..\\outside",
        output_dir_name="..\\artifacts",
    )

    assert summary.overall_status == "error"
    source_check = next(check for check in summary.checks if check.name == "source-dataset")
    artifact_check = next(check for check in summary.checks if check.name == "export-artifacts")
    assert source_check.status == "error"
    assert artifact_check.status == "error"
    assert "must not contain '.' or '..' path segments" in source_check.summary
    assert "must not contain '.' or '..' path segments" in artifact_check.summary


def test_run_doctor_validates_dataset_and_exported_artifacts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    create_source_images(tmp_path, per_class=10)
    clean_source_data(tmp_path)
    config = DemoConfig(
        project_root=tmp_path,
        source_dir_name="01_surowe_z_bing_cleaned",
        clean_samples_per_class=6,
        train_images_per_class=8,
        image_size=16,
        batch_size=4,
        epochs=1,
        hidden_units=32,
        export_format="torchscript",
    )
    run_demo(config)
    monkeypatch.setattr(
        "rabbit_demo.health.check_optional_onnx_stack",
        lambda: HealthCheckResult(
            name="optional-onnx-stack",
            status="ok",
            summary="optional stack mocked as available",
        ),
    )

    summary = run_doctor(tmp_path, source_dir_name="01_surowe_z_bing_cleaned", clean_samples_per_class=6)

    assert summary.overall_status in {"ok", "warning"}
    artifact_check = next(check for check in summary.checks if check.name == "export-artifacts")
    assert artifact_check.status in {"ok", "warning"}
    assert artifact_check.details["export_format"] == "torchscript"


def test_doctor_cli_emits_machine_readable_summary(tmp_path: Path) -> None:
    completed = subprocess.run(
        [
            sys.executable,
            str(PROJECT_ROOT / "doctor.py"),
            "--project-root",
            str(tmp_path),
            "--skip-source-dataset",
            "--skip-output-artifacts",
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )

    lines = [line for line in completed.stdout.splitlines() if line.strip()]
    assert lines[0] == "DOCTOR COMPLETE"
    payload = json.loads("\n".join(lines[1:]))
    assert payload["overall_status"] in {"ok", "warning"}
    assert payload["checks"]
    assert "Running environment doctor" in completed.stderr
