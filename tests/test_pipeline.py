from __future__ import annotations

import json
import builtins
import hashlib
import pytest
from pathlib import Path

from PIL import Image

from rabbit_demo.pipeline import (
    CATEGORIES,
    DemoConfig,
    audit_source_data,
    clean_source_data,
    compute_split_sizes,
    load_exported_model,
    load_manifest,
    predict_image,
    prepare_demo_data,
    run_demo,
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


def test_compute_split_sizes_preserves_minimum_train_count() -> None:
    split_sizes = compute_split_sizes(5, validation_split=0.2, test_split=0.2)
    assert split_sizes == {"train": 3, "validation": 1, "test": 1}


def test_demo_config_rejects_invalid_split_sum(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="validation_split \\+ test_split must be less than 1"):
        DemoConfig(project_root=tmp_path, validation_split=0.5, test_split=0.5)


def test_demo_config_defaults_dataset_version_to_source_dir(tmp_path: Path) -> None:
    config = DemoConfig(project_root=tmp_path, source_dir_name="sample_source")
    assert config.dataset_version == "sample_source"
    assert config.release_id == "0.1.0__sample_source"


def test_prepare_demo_data_creates_split_counts(tmp_path: Path) -> None:
    create_source_images(tmp_path, per_class=8)
    config = DemoConfig(
        project_root=tmp_path,
        clean_samples_per_class=5,
        train_images_per_class=6,
        image_size=16,
        epochs=1,
    )

    clean_counts, split_counts = prepare_demo_data(config)

    assert clean_counts == {category: 5 for category in CATEGORIES}
    assert split_counts == {
        category: {"train": 6, "validation": 1, "test": 1}
        for category in CATEGORIES
    }


def test_prepare_demo_data_rejects_missing_or_insufficient_source_categories(tmp_path: Path) -> None:
    category_dir = tmp_path / "01_surowe_z_bing" / CATEGORIES[0]
    category_dir.mkdir(parents=True, exist_ok=True)
    for image_index in range(4):
        image = Image.new("RGB", (32, 32), color=(image_index * 20, 40, 60))
        image.save(category_dir / f"{image_index:03d}.jpg")

    config = DemoConfig(project_root=tmp_path, clean_samples_per_class=5)

    with pytest.raises(ValueError, match="Source dataset validation failed"):
        prepare_demo_data(config)


def test_audit_source_data_reports_invalid_and_duplicate_files(tmp_path: Path) -> None:
    create_source_images(tmp_path, per_class=5)
    duplicate_source = tmp_path / "01_surowe_z_bing" / CATEGORIES[0] / "000.jpg"
    duplicate_target = tmp_path / "01_surowe_z_bing" / CATEGORIES[1] / "dup.jpg"
    duplicate_target.write_bytes(duplicate_source.read_bytes())
    invalid_file = tmp_path / "01_surowe_z_bing" / CATEGORIES[2] / "broken.png"
    invalid_file.write_bytes(b"not-an-image")

    summary = audit_source_data(tmp_path)

    assert summary.invalid_files == 1
    assert summary.duplicate_file_count >= 2
    assert any(len(group) >= 2 for group in summary.duplicate_groups)


def test_clean_source_data_creates_deduplicated_directory(tmp_path: Path) -> None:
    create_source_images(tmp_path, per_class=5)
    duplicate_source = tmp_path / "01_surowe_z_bing" / CATEGORIES[0] / "000.jpg"
    duplicate_target = tmp_path / "01_surowe_z_bing" / CATEGORIES[0] / "dup.jpg"
    duplicate_target.write_bytes(duplicate_source.read_bytes())
    cross_category_target = tmp_path / "01_surowe_z_bing" / CATEGORIES[1] / "cross.jpg"
    cross_category_target.write_bytes(duplicate_source.read_bytes())
    invalid_file = tmp_path / "01_surowe_z_bing" / CATEGORIES[2] / "broken.png"
    invalid_file.write_bytes(b"not-an-image")

    summary = clean_source_data(tmp_path)

    assert summary.invalid_files == 1
    assert summary.removed_cross_category_conflicts >= 2
    assert summary.category_counts[CATEGORIES[0]]["cross_category_removed"] >= 2
    assert (tmp_path / "01_surowe_z_bing_cleaned" / "cleaning_report.json").exists()
    assert not any((tmp_path / "01_surowe_z_bing_cleaned" / category / "cross.jpg").exists() for category in CATEGORIES)


def test_run_demo_writes_summary_and_artifacts(tmp_path: Path) -> None:
    create_source_images(tmp_path, per_class=10)
    clean_source_data(tmp_path)
    config = DemoConfig(
        project_root=tmp_path,
        source_dir_name="01_surowe_z_bing_cleaned",
        clean_samples_per_class=6,
        train_images_per_class=8,
        image_size=16,
        batch_size=4,
        epochs=2,
        hidden_units=32,
        export_format="torchscript",
    )

    summary = run_demo(config)

    assert summary.export_format == "torchscript"
    assert summary.best_epoch >= 1
    assert 0.0 <= summary.test_accuracy <= 1.0
    assert summary.production_ready is False
    assert summary.production_blockers
    assert (tmp_path / "04_wynik_eksportu" / "rabbit_disease_demo.pt").exists()
    assert (tmp_path / "04_wynik_eksportu" / "demo_summary.json").exists()
    assert (tmp_path / "04_wynik_eksportu" / "demo_report.html").exists()
    assert (tmp_path / "04_wynik_eksportu" / "metrics.json").exists()
    assert (tmp_path / "04_wynik_eksportu" / "model_manifest.json").exists()
    artifact_path = tmp_path / "04_wynik_eksportu" / "rabbit_disease_demo.pt"
    report_path = tmp_path / "04_wynik_eksportu" / "demo_report.html"
    manifest = json.loads((tmp_path / "04_wynik_eksportu" / "model_manifest.json").read_text(encoding="utf-8"))
    assert manifest["manifest_version"] == 1
    assert manifest["artifact_path"] == "04_wynik_eksportu\\rabbit_disease_demo.pt"
    assert manifest["artifact_sha256"] == hashlib.sha256(artifact_path.read_bytes()).hexdigest()
    assert manifest["artifact_size_bytes"] == artifact_path.stat().st_size
    assert "signature_algorithm" not in manifest
    assert "manifest_signature" not in manifest
    assert manifest["model_version"] == config.model_version
    assert manifest["dataset_version"] == config.dataset_version
    assert manifest["release_id"] == config.release_id
    assert summary.model_version == config.model_version
    assert summary.dataset_version == config.dataset_version
    assert summary.release_id == config.release_id
    assert summary.report_path == "04_wynik_eksportu\\demo_report.html"
    assert summary.training_duration_seconds >= 0.0
    assert summary.train_sample_count == len(CATEGORIES) * config.train_images_per_class
    assert summary.validation_sample_count == len(CATEGORIES)
    assert summary.test_sample_count == len(CATEGORIES)
    assert summary.model_parameter_count > 0
    assert summary.train_samples_per_second > 0.0
    assert summary.torch_version
    assert summary.python_version
    assert summary.platform
    assert summary.cpu_count >= 1
    assert isinstance(summary.cuda_available, bool)
    assert summary.device_name
    assert summary.gpu_peak_memory_allocated_mb >= 0.0
    assert summary.gpu_peak_memory_reserved_mb >= 0.0
    assert summary.export_artifact_size_bytes == artifact_path.stat().st_size
    metrics_payload = json.loads((tmp_path / "04_wynik_eksportu" / "metrics.json").read_text(encoding="utf-8"))
    assert metrics_payload["model_version"] == config.model_version
    assert metrics_payload["dataset_version"] == config.dataset_version
    assert metrics_payload["release_id"] == config.release_id
    assert metrics_payload["training_duration_seconds"] >= 0.0
    assert metrics_payload["train_sample_count"] == len(CATEGORIES) * config.train_images_per_class
    assert metrics_payload["validation_sample_count"] == len(CATEGORIES)
    assert metrics_payload["test_sample_count"] == len(CATEGORIES)
    assert metrics_payload["model_parameter_count"] > 0
    assert metrics_payload["train_samples_per_second"] > 0.0
    assert metrics_payload["torch_version"]
    assert metrics_payload["python_version"]
    assert metrics_payload["platform"]
    assert metrics_payload["cpu_count"] >= 1
    assert isinstance(metrics_payload["cuda_available"], bool)
    assert metrics_payload["device_name"]
    assert metrics_payload["gpu_peak_memory_allocated_mb"] >= 0.0
    assert metrics_payload["gpu_peak_memory_reserved_mb"] >= 0.0
    assert metrics_payload["export_artifact_size_bytes"] == artifact_path.stat().st_size
    assert len(metrics_payload["history"]) == config.epochs
    assert all(epoch_metrics["epoch_duration_seconds"] >= 0.0 for epoch_metrics in metrics_payload["history"])
    assert all(epoch_metrics["epoch_train_samples_per_second"] > 0.0 for epoch_metrics in metrics_payload["history"])
    assert all(epoch_metrics["epoch_gpu_peak_memory_allocated_mb"] >= 0.0 for epoch_metrics in metrics_payload["history"])
    assert all(epoch_metrics["epoch_gpu_peak_memory_reserved_mb"] >= 0.0 for epoch_metrics in metrics_payload["history"])
    assert len(summary.sample_predictions) == len(CATEGORIES)
    assert all("confidence" in item for item in summary.sample_predictions)
    assert all("correct" in item for item in summary.sample_predictions)
    report_html = report_path.read_text(encoding="utf-8")
    assert "Rabbit Demo Report" in report_html
    assert config.release_id in report_html
    assert "Sample predictions" in report_html

    prediction = predict_image(
        tmp_path / "04_wynik_eksportu",
        tmp_path / "03_gotowe_do_treningu" / "test" / CATEGORIES[0] / "000.jpg",
        confidence_threshold=0.0,
    )
    assert prediction["raw_predicted_label"] in CATEGORIES
    assert prediction["predicted_label"] in list(CATEGORIES) + ["unknown"]


def test_load_manifest_rejects_artifact_path_traversal(tmp_path: Path) -> None:
    output_root = tmp_path / "04_wynik_eksportu"
    output_root.mkdir(parents=True, exist_ok=True)
    (output_root / "model_manifest.json").write_text(
        json.dumps(
            {
                "manifest_version": 1,
                "classes": list(CATEGORIES),
                "image_size": 16,
                "artifact_path": "..\\outside.pt",
                "artifact_sha256": "a" * 64,
                "artifact_size_bytes": 1,
                "export_format": "torchscript",
                "model_version": "0.1.0",
                "dataset_version": "dataset-v1",
                "release_id": "release-v1",
                "prediction_confidence_threshold": 0.6,
                "production_ready": False,
                "production_blockers": ["test"],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="must not escape the project root"):
        load_manifest(output_root)


def test_run_demo_signs_manifest_when_signing_key_is_configured(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    create_source_images(tmp_path, per_class=10)
    clean_source_data(tmp_path)
    monkeypatch.setenv("WETERAI_MANIFEST_SIGNING_KEY", "demo-signing-secret")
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

    manifest = load_manifest(tmp_path / "04_wynik_eksportu")
    raw_manifest = json.loads((tmp_path / "04_wynik_eksportu" / "model_manifest.json").read_text(encoding="utf-8"))
    assert raw_manifest["signature_algorithm"] == "hmac-sha256"
    assert len(raw_manifest["manifest_signature"]) == 64
    assert manifest.signature_algorithm == "hmac-sha256"
    assert manifest.manifest_signature == raw_manifest["manifest_signature"]


def test_load_manifest_rejects_mismatched_extension(tmp_path: Path) -> None:
    output_root = tmp_path / "04_wynik_eksportu"
    output_root.mkdir(parents=True, exist_ok=True)
    (output_root / "rabbit_disease_demo.onnx").write_bytes(b"dummy")
    (output_root / "model_manifest.json").write_text(
        json.dumps(
            {
                "manifest_version": 1,
                "classes": list(CATEGORIES),
                "image_size": 16,
                "artifact_path": "04_wynik_eksportu\\rabbit_disease_demo.onnx",
                "artifact_sha256": hashlib.sha256((output_root / "rabbit_disease_demo.onnx").read_bytes()).hexdigest(),
                "artifact_size_bytes": (output_root / "rabbit_disease_demo.onnx").stat().st_size,
                "export_format": "torchscript",
                "model_version": "0.1.0",
                "dataset_version": "dataset-v1",
                "release_id": "release-v1",
                "prediction_confidence_threshold": 0.6,
                "production_ready": False,
                "production_blockers": ["test"],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="extension does not match"):
        load_manifest(output_root)


def test_predict_image_rejects_invalid_confidence_threshold(tmp_path: Path) -> None:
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

    with pytest.raises(ValueError, match="confidence_threshold must be between 0 and 1"):
        predict_image(
            tmp_path / "04_wynik_eksportu",
            tmp_path / "03_gotowe_do_treningu" / "test" / CATEGORIES[0] / "000.jpg",
            confidence_threshold=1.5,
        )


def test_load_exported_model_requires_onnxruntime_for_onnx_manifest(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    output_root = tmp_path / "04_wynik_eksportu"
    output_root.mkdir(parents=True, exist_ok=True)
    (output_root / "rabbit_disease_demo.onnx").write_bytes(b"dummy")
    (output_root / "model_manifest.json").write_text(
        json.dumps(
            {
                "manifest_version": 1,
                "classes": list(CATEGORIES),
                "image_size": 16,
                "artifact_path": "04_wynik_eksportu\\rabbit_disease_demo.onnx",
                "artifact_sha256": hashlib.sha256((output_root / "rabbit_disease_demo.onnx").read_bytes()).hexdigest(),
                "artifact_size_bytes": (output_root / "rabbit_disease_demo.onnx").stat().st_size,
                "export_format": "onnx",
                "model_version": "0.1.0",
                "dataset_version": "dataset-v1",
                "release_id": "release-v1",
                "prediction_confidence_threshold": 0.6,
                "production_ready": False,
                "production_blockers": ["test"],
            }
        ),
        encoding="utf-8",
    )

    original_import = builtins.__import__

    def fake_import(name: str, *args, **kwargs):
        if name == "onnxruntime":
            raise ModuleNotFoundError("mocked missing onnxruntime")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)

    with pytest.raises(RuntimeError, match="onnxruntime"):
        load_exported_model(output_root)


def test_load_manifest_rejects_signed_manifest_without_verification_key(tmp_path: Path) -> None:
    output_root = tmp_path / "04_wynik_eksportu"
    output_root.mkdir(parents=True, exist_ok=True)
    artifact_path = output_root / "rabbit_disease_demo.pt"
    artifact_path.write_bytes(b"dummy")
    manifest_payload = {
        "manifest_version": 1,
        "classes": list(CATEGORIES),
        "image_size": 16,
        "artifact_path": "04_wynik_eksportu\\rabbit_disease_demo.pt",
        "artifact_sha256": hashlib.sha256(artifact_path.read_bytes()).hexdigest(),
        "artifact_size_bytes": artifact_path.stat().st_size,
        "export_format": "torchscript",
        "model_version": "0.1.0",
        "dataset_version": "dataset-v1",
        "release_id": "release-v1",
        "prediction_confidence_threshold": 0.6,
        "production_ready": False,
        "production_blockers": ["test"],
        "signature_algorithm": "hmac-sha256",
        "manifest_signature": "0" * 64,
    }
    (output_root / "model_manifest.json").write_text(json.dumps(manifest_payload), encoding="utf-8")

    with pytest.raises(RuntimeError, match="WETERAI_MANIFEST_SIGNING_KEY"):
        load_manifest(output_root)


def test_load_manifest_rejects_invalid_signature(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    output_root = tmp_path / "04_wynik_eksportu"
    output_root.mkdir(parents=True, exist_ok=True)
    artifact_path = output_root / "rabbit_disease_demo.pt"
    artifact_path.write_bytes(b"dummy")
    monkeypatch.setenv("WETERAI_MANIFEST_SIGNING_KEY", "verification-secret")
    (output_root / "model_manifest.json").write_text(
        json.dumps(
            {
                "manifest_version": 1,
                "classes": list(CATEGORIES),
                "image_size": 16,
                "artifact_path": "04_wynik_eksportu\\rabbit_disease_demo.pt",
                "artifact_sha256": hashlib.sha256(artifact_path.read_bytes()).hexdigest(),
                "artifact_size_bytes": artifact_path.stat().st_size,
                "export_format": "torchscript",
                "model_version": "0.1.0",
                "dataset_version": "dataset-v1",
                "release_id": "release-v1",
                "prediction_confidence_threshold": 0.6,
                "production_ready": False,
                "production_blockers": ["test"],
                "signature_algorithm": "hmac-sha256",
                "manifest_signature": "0" * 64,
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="signature does not match"):
        load_manifest(output_root)


def test_load_manifest_rejects_unsupported_manifest_version(tmp_path: Path) -> None:
    output_root = tmp_path / "04_wynik_eksportu"
    output_root.mkdir(parents=True, exist_ok=True)
    artifact_path = output_root / "rabbit_disease_demo.pt"
    artifact_path.write_bytes(b"dummy")
    (output_root / "model_manifest.json").write_text(
        json.dumps(
            {
                "manifest_version": 2,
                "classes": list(CATEGORIES),
                "image_size": 16,
                "artifact_path": "04_wynik_eksportu\\rabbit_disease_demo.pt",
                "artifact_sha256": hashlib.sha256(artifact_path.read_bytes()).hexdigest(),
                "artifact_size_bytes": artifact_path.stat().st_size,
                "export_format": "torchscript",
                "model_version": "0.1.0",
                "dataset_version": "dataset-v1",
                "release_id": "release-v2",
                "prediction_confidence_threshold": 0.6,
                "production_ready": False,
                "production_blockers": ["test"],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="manifest_version"):
        load_manifest(output_root)


def test_load_manifest_rejects_checksum_mismatch(tmp_path: Path) -> None:
    output_root = tmp_path / "04_wynik_eksportu"
    output_root.mkdir(parents=True, exist_ok=True)
    artifact_path = output_root / "rabbit_disease_demo.pt"
    artifact_path.write_bytes(b"dummy")
    (output_root / "model_manifest.json").write_text(
        json.dumps(
            {
                "manifest_version": 1,
                "classes": list(CATEGORIES),
                "image_size": 16,
                "artifact_path": "04_wynik_eksportu\\rabbit_disease_demo.pt",
                "artifact_sha256": "0" * 64,
                "artifact_size_bytes": artifact_path.stat().st_size,
                "export_format": "torchscript",
                "model_version": "0.1.0",
                "dataset_version": "dataset-v1",
                "release_id": "release-v1",
                "prediction_confidence_threshold": 0.6,
                "production_ready": False,
                "production_blockers": ["test"],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="checksum does not match"):
        load_manifest(output_root)


def test_load_manifest_rejects_artifact_size_mismatch(tmp_path: Path) -> None:
    output_root = tmp_path / "04_wynik_eksportu"
    output_root.mkdir(parents=True, exist_ok=True)
    artifact_path = output_root / "rabbit_disease_demo.pt"
    artifact_path.write_bytes(b"dummy")
    (output_root / "model_manifest.json").write_text(
        json.dumps(
            {
                "manifest_version": 1,
                "classes": list(CATEGORIES),
                "image_size": 16,
                "artifact_path": "04_wynik_eksportu\\rabbit_disease_demo.pt",
                "artifact_sha256": hashlib.sha256(artifact_path.read_bytes()).hexdigest(),
                "artifact_size_bytes": artifact_path.stat().st_size + 1,
                "export_format": "torchscript",
                "model_version": "0.1.0",
                "dataset_version": "dataset-v1",
                "release_id": "release-v1",
                "prediction_confidence_threshold": 0.6,
                "production_ready": False,
                "production_blockers": ["test"],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="size does not match"):
        load_manifest(output_root)
