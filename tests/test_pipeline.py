from __future__ import annotations

import json
import builtins
import hashlib
import sqlite3
import zipfile
import pytest
from pathlib import Path

from PIL import Image

from rabbit_demo.pipeline import (
    CATEGORIES,
    DemoConfig,
    audit_source_data,
    archive_release_bundle as archive_release_bundle_from_pipeline,
    clean_source_data,
    compute_split_sizes,
    load_exported_model,
    load_manifest,
    predict_image,
    package_release_bundle as package_release_bundle_from_pipeline,
    verify_release_package,
    prepare_demo_data,
    run_demo,
)
from rabbit_demo.registry import compare_demo_runs, list_demo_runs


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


def test_demo_config_rejects_directory_traversal_names(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="must not contain '\\.' or '\\.\\.' path segments"):
        DemoConfig(project_root=tmp_path, source_dir_name="..\\outside")


def test_audit_source_data_rejects_directory_traversal_names(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="must not contain '\\.' or '\\.\\.' path segments"):
        audit_source_data(tmp_path, "..\\outside")


def test_demo_config_rejects_overlapping_directories(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="avoid destructive directory overlap"):
        DemoConfig(project_root=tmp_path, clean_dir_name="01_surowe_z_bing")


def test_clean_source_data_rejects_overlapping_directories(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="avoid destructive directory overlap"):
        clean_source_data(tmp_path, cleaned_dir_name="01_surowe_z_bing")


def test_split_root_rejects_unknown_split_name(tmp_path: Path) -> None:
    config = DemoConfig(project_root=tmp_path)

    with pytest.raises(ValueError, match="split must be one of"):
        config.split_root("staging")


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


def test_prepare_demo_data_rejects_exact_duplicates_across_categories(tmp_path: Path) -> None:
    create_source_images(tmp_path, per_class=8)
    duplicate_source = tmp_path / "01_surowe_z_bing" / CATEGORIES[0] / "000.jpg"
    duplicate_target = tmp_path / "01_surowe_z_bing" / CATEGORIES[1] / "cross-category-duplicate.jpg"
    duplicate_target.write_bytes(duplicate_source.read_bytes())
    config = DemoConfig(
        project_root=tmp_path,
        clean_samples_per_class=5,
        train_images_per_class=6,
        image_size=16,
        epochs=1,
    )

    with pytest.raises(ValueError, match="identical image content appears in multiple source categories"):
        prepare_demo_data(config)

    assert not list(config.clean_root.glob("*/*"))
    assert not list(config.split_root("train").glob("*/*"))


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
    assert (tmp_path / "04_wynik_eksportu" / "landing_page.html").exists()
    assert (tmp_path / "04_wynik_eksportu" / "metrics.json").exists()
    assert (tmp_path / "04_wynik_eksportu" / "model_manifest.json").exists()
    artifact_path = tmp_path / "04_wynik_eksportu" / "rabbit_disease_demo.pt"
    report_path = tmp_path / "04_wynik_eksportu" / "demo_report.html"
    landing_page_path = tmp_path / "04_wynik_eksportu" / "landing_page.html"
    manifest = json.loads((tmp_path / "04_wynik_eksportu" / "model_manifest.json").read_text(encoding="utf-8"))
    assert manifest["manifest_version"] == 1
    assert manifest["artifact_path"] == "04_wynik_eksportu/rabbit_disease_demo.pt"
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
    assert summary.report_path == "04_wynik_eksportu/demo_report.html"
    assert summary.landing_page_path == "04_wynik_eksportu/landing_page.html"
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
    assert len(summary.history) == config.epochs
    metrics_payload = json.loads((tmp_path / "04_wynik_eksportu" / "metrics.json").read_text(encoding="utf-8"))
    assert summary.required_processes_total == 4
    assert summary.required_processes_completed == 3
    assert summary.optional_processes_total == 4
    assert summary.optional_processes_completed == 2
    assert summary.registry_db_path == "04_wynik_eksportu/release_registry.sqlite"
    assert summary.registry_run_id
    assert len(summary.business_processes) == 8
    assert any(process.key == "release-quality-gates" and process.status == "blocked" for process in summary.business_processes)
    assert any(process.key == "release-packaging" and process.status == "not_enabled" for process in summary.business_processes)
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
    landing_html = landing_page_path.read_text(encoding="utf-8")
    assert "WeterAIlocal release snapshot" in report_html
    assert "Required business processes" in report_html
    assert config.release_id in report_html
    assert "Sample predictions" in report_html
    assert "Audit, train and present rabbit disease AI locally" in landing_html
    assert "Business process coverage" in landing_html
    assert config.release_id in landing_html

    summary_payload = json.loads((tmp_path / "04_wynik_eksportu" / "demo_summary.json").read_text(encoding="utf-8"))
    assert summary_payload["required_processes_total"] == 4
    assert summary_payload["optional_processes_total"] == 4
    assert summary_payload["registry_db_path"] == "04_wynik_eksportu/release_registry.sqlite"
    assert summary_payload["registry_run_id"] == summary.registry_run_id
    assert any(process["key"] == "stakeholder-reporting" for process in summary_payload["business_processes"])
    with sqlite3.connect(tmp_path / "04_wynik_eksportu" / "release_registry.sqlite") as connection:
        run_row = connection.execute(
            "SELECT release_id, production_ready, required_processes_total, optional_processes_total FROM demo_runs WHERE run_id = ?",
            (summary.registry_run_id,),
        ).fetchone()
        process_count = connection.execute(
            "SELECT COUNT(*) FROM demo_run_processes WHERE run_id = ?",
            (summary.registry_run_id,),
        ).fetchone()[0]
    assert run_row == (config.release_id, 0, 4, 4)
    assert process_count == 8

    prediction = predict_image(
        tmp_path / "04_wynik_eksportu",
        tmp_path / "03_gotowe_do_treningu" / "test" / CATEGORIES[0] / "000.jpg",
        confidence_threshold=0.0,
    )
    assert prediction["raw_predicted_label"] in CATEGORIES
    assert prediction["predicted_label"] in list(CATEGORIES) + ["unknown"]


def test_run_demo_can_archive_release_bundle(tmp_path: Path) -> None:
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
        archive_release_bundle=True,
    )

    summary = run_demo(config)

    assert summary.archived_bundle_path == f"04_wynik_eksportu/releases/{config.release_id}"
    archive_root = tmp_path / "04_wynik_eksportu" / "releases" / config.release_id
    assert archive_root.is_dir()
    assert (archive_root / "rabbit_disease_demo.pt").exists()
    assert (archive_root / "demo_report.html").exists()
    assert (archive_root / "landing_page.html").exists()
    assert (archive_root / "release_registry.sqlite").exists()
    archived_summary = json.loads((archive_root / "demo_summary.json").read_text(encoding="utf-8"))
    assert archived_summary["archived_bundle_path"] == summary.archived_bundle_path
    assert archived_summary["optional_processes_completed"] == 3


def test_run_demo_can_package_release_bundle(tmp_path: Path) -> None:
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
        package_release_bundle=True,
    )

    summary = run_demo(config)

    assert summary.archived_bundle_path == f"04_wynik_eksportu/releases/{config.release_id}"
    assert summary.release_package_path == f"04_wynik_eksportu/releases/{config.release_id}.zip"
    assert (tmp_path / "04_wynik_eksportu" / "releases" / f"{config.release_id}.zip").is_file()
    archived_summary = json.loads(
        (tmp_path / "04_wynik_eksportu" / "releases" / config.release_id / "demo_summary.json").read_text(encoding="utf-8")
    )
    assert archived_summary["release_package_path"] == summary.release_package_path
    assert archived_summary["optional_processes_completed"] == 4


def test_archive_release_bundle_preserves_existing_release(tmp_path: Path) -> None:
    output_root = tmp_path / "04_wynik_eksportu"
    releases_root = output_root / "releases"
    archive_root = releases_root / "release-v1"
    archive_root.mkdir(parents=True)
    sentinel = archive_root / "prior-release.txt"
    sentinel.write_text("immutable prior release", encoding="utf-8")
    (output_root / "new-artifact.txt").write_text("new output", encoding="utf-8")
    config = DemoConfig(project_root=tmp_path, release_id="release-v1")

    with pytest.raises(FileExistsError, match="will not be overwritten"):
        archive_release_bundle_from_pipeline(config)

    assert sentinel.read_text(encoding="utf-8") == "immutable prior release"
    assert not (archive_root / "new-artifact.txt").exists()


def test_archive_release_bundle_rejects_symlink_input(tmp_path: Path) -> None:
    output_root = tmp_path / "04_wynik_eksportu"
    output_root.mkdir()
    outside_file = tmp_path / "outside.txt"
    outside_file.write_text("synthetic external payload", encoding="utf-8")
    try:
        (output_root / "linked-artifact.txt").symlink_to(outside_file)
    except (NotImplementedError, OSError) as exc:
        pytest.skip(f"symlink creation is unavailable on this platform: {exc}")

    config = DemoConfig(project_root=tmp_path, release_id="symlink-input")

    with pytest.raises(ValueError, match="symbolic link"):
        archive_release_bundle_from_pipeline(config)

    assert not (output_root / "releases" / config.release_id).exists()


def test_package_release_bundle_preserves_existing_zip(tmp_path: Path) -> None:
    archive_root = tmp_path / "release-v1"
    archive_root.mkdir()
    package_path = tmp_path / "release-v1.zip"
    package_path.write_bytes(b"prior package")

    with pytest.raises(FileExistsError, match="will not be overwritten"):
        package_release_bundle_from_pipeline(archive_root)

    assert package_path.read_bytes() == b"prior package"


def test_package_release_bundle_embeds_and_verifies_integrity_manifest(tmp_path: Path) -> None:
    archive_root = tmp_path / "release-v1"
    archive_root.mkdir()
    (archive_root / "model.bin").write_bytes(b"synthetic model bytes")
    package_path = package_release_bundle_from_pipeline(archive_root)

    assert verify_release_package(package_path) == {
        "files_verified": 1,
        "bytes_verified": len(b"synthetic model bytes"),
    }


def test_verify_release_package_rejects_tampered_file(tmp_path: Path) -> None:
    archive_root = tmp_path / "release-v1"
    archive_root.mkdir()
    (archive_root / "model.bin").write_bytes(b"original synthetic bytes")
    package_path = package_release_bundle_from_pipeline(archive_root)
    tampered_path = tmp_path / "tampered.zip"
    with zipfile.ZipFile(package_path) as source, zipfile.ZipFile(tampered_path, "w") as target:
        for entry in source.infolist():
            payload = source.read(entry.filename)
            if entry.filename == "model.bin":
                payload = b"changed synthetic bytes"
            target.writestr(entry, payload)

    with pytest.raises(ValueError, match="integrity check failed"):
        verify_release_package(tampered_path)


def test_release_registry_can_list_and_compare_runs(tmp_path: Path) -> None:
    create_source_images(tmp_path, per_class=10)
    clean_source_data(tmp_path)
    base_config = DemoConfig(
        project_root=tmp_path,
        source_dir_name="01_surowe_z_bing_cleaned",
        clean_samples_per_class=6,
        train_images_per_class=8,
        image_size=16,
        batch_size=4,
        epochs=1,
        hidden_units=32,
        export_format="torchscript",
        release_id="registry-baseline",
    )
    candidate_config = DemoConfig(
        project_root=tmp_path,
        source_dir_name="01_surowe_z_bing_cleaned",
        clean_samples_per_class=6,
        train_images_per_class=8,
        image_size=16,
        batch_size=4,
        epochs=1,
        hidden_units=32,
        export_format="torchscript",
        release_id="registry-candidate",
        archive_release_bundle=True,
    )

    baseline = run_demo(base_config)
    candidate = run_demo(candidate_config)

    history = list_demo_runs(tmp_path / "04_wynik_eksportu", limit=5)
    assert history["run_count"] >= 2
    assert history["runs"][0]["release_id"] == candidate.release_id
    assert history["runs"][1]["release_id"] == baseline.release_id

    comparison = compare_demo_runs(
        tmp_path / "04_wynik_eksportu",
        baseline_run_id=baseline.registry_run_id,
        candidate_run_id=candidate.registry_run_id,
    )
    assert comparison["baseline"]["release_id"] == baseline.release_id
    assert comparison["candidate"]["release_id"] == candidate.release_id
    assert comparison["delta"]["optional_processes_completed"] == 1
    assert any(change["process_key"] == "release-archiving" for change in comparison["changed_processes"])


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


def test_load_manifest_rejects_unsigned_manifest_when_signing_key_is_configured(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output_root = tmp_path / "04_wynik_eksportu"
    output_root.mkdir(parents=True, exist_ok=True)
    artifact_path = output_root / "rabbit_disease_demo.pt"
    artifact_path.write_bytes(b"synthetic-model-artifact")
    monkeypatch.setenv("WETERAI_MANIFEST_SIGNING_KEY", "synthetic-test-key")
    (output_root / "model_manifest.json").write_text(
        json.dumps(
            {
                "manifest_version": 1,
                "classes": list(CATEGORIES),
                "image_size": 16,
                "artifact_path": "04_wynik_eksportu/rabbit_disease_demo.pt",
                "artifact_sha256": hashlib.sha256(artifact_path.read_bytes()).hexdigest(),
                "artifact_size_bytes": artifact_path.stat().st_size,
                "export_format": "torchscript",
                "model_version": "0.1.0",
                "dataset_version": "synthetic-v1",
                "release_id": "synthetic-release",
                "prediction_confidence_threshold": 0.6,
                "production_ready": False,
                "production_blockers": ["synthetic test"],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="signature is required"):
        load_manifest(output_root)


def test_load_manifest_rejects_unsigned_manifest_marked_production_ready(tmp_path: Path) -> None:
    output_root = tmp_path / "04_wynik_eksportu"
    output_root.mkdir(parents=True, exist_ok=True)
    artifact_path = output_root / "rabbit_disease_demo.pt"
    artifact_path.write_bytes(b"synthetic-model-artifact")
    (output_root / "model_manifest.json").write_text(
        json.dumps(
            {
                "manifest_version": 1,
                "classes": list(CATEGORIES),
                "image_size": 16,
                "artifact_path": "04_wynik_eksportu/rabbit_disease_demo.pt",
                "artifact_sha256": hashlib.sha256(artifact_path.read_bytes()).hexdigest(),
                "artifact_size_bytes": artifact_path.stat().st_size,
                "export_format": "torchscript",
                "model_version": "0.1.0",
                "dataset_version": "synthetic-v1",
                "release_id": "synthetic-release",
                "prediction_confidence_threshold": 0.6,
                "production_ready": True,
                "production_blockers": [],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="production-ready manifest must include"):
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
