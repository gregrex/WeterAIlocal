from __future__ import annotations

import json
import hashlib
import shutil
import uuid
import zipfile
from dataclasses import asdict
from pathlib import Path
from typing import Dict, List, Sequence

import torch
from torch import nn

from .artifacts import (
    ModelManifest,
    build_manifest_payload,
    load_exported_model as load_exported_model_from_artifacts,
    load_manifest as load_manifest_from_artifacts,
    predict_image as predict_image_from_artifacts,
)
from .contracts import (
    BusinessProcess,
    CATEGORIES,
    SPLITS,
    DatasetAuditSummary,
    DatasetCleaningSummary,
    DemoConfig,
    DemoSummary,
    TrainingMetrics,
)
from .reporting import write_demo_report, write_landing_page
from .registry import record_demo_run
from .data_prep import (
    audit_source_data as audit_source_data_from_module,
    clean_source_data as clean_source_data_from_module,
    compute_split_sizes as compute_split_sizes_from_module,
    image_path_to_tensor,
    prepare_demo_data as prepare_demo_data_from_module,
)
from .training import (
    determine_production_readiness as determine_production_readiness_from_module,
    train_model as train_model_from_module,
)


def compute_split_sizes(total: int, validation_split: float, test_split: float) -> Dict[str, int]:
    return compute_split_sizes_from_module(total, validation_split, test_split)


def prepare_demo_data(config: DemoConfig) -> tuple[Dict[str, int], Dict[str, Dict[str, int]]]:
    return prepare_demo_data_from_module(config, CATEGORIES, SPLITS)


def audit_source_data(project_root: Path, source_dir_name: str = "01_surowe_z_bing") -> DatasetAuditSummary:
    return audit_source_data_from_module(project_root, CATEGORIES, source_dir_name)


def clean_source_data(
    project_root: Path,
    source_dir_name: str = "01_surowe_z_bing",
    cleaned_dir_name: str = "01_surowe_z_bing_cleaned",
) -> DatasetCleaningSummary:
    return clean_source_data_from_module(project_root, CATEGORIES, source_dir_name, cleaned_dir_name)


def train_model(config: DemoConfig) -> tuple[nn.Module, List[str], str, TrainingMetrics]:
    return train_model_from_module(config, CATEGORIES)


def resolve_export_format(requested_format: str) -> str:
    if requested_format == "auto":
        try:
            import onnx  # noqa: F401
        except ModuleNotFoundError:
            return "torchscript"
        try:
            import onnxruntime  # noqa: F401
        except ModuleNotFoundError:
            return "torchscript"
        return "onnx"

    return requested_format


def determine_production_readiness(metrics: TrainingMetrics, config: DemoConfig) -> tuple[bool, List[str]]:
    return determine_production_readiness_from_module(metrics, config)


def export_artifacts(
    model: nn.Module,
    config: DemoConfig,
    classes: Sequence[str],
    metrics: TrainingMetrics,
    production_ready: bool,
    production_blockers: Sequence[str],
) -> tuple[Path, str]:
    export_format = resolve_export_format(config.export_format)
    config.output_root.mkdir(parents=True, exist_ok=True)

    if export_format == "onnx":
        try:
            import onnx  # noqa: F401
            import onnxruntime  # noqa: F401
        except ModuleNotFoundError as error:
            raise RuntimeError(
                "ONNX export requires both 'onnx' and 'onnxruntime' to keep export and inference consistent."
            ) from error

    metadata = {
        "classes": list(classes),
        "best_epoch": metrics.best_epoch,
        "train_loss": metrics.train_loss,
        "validation_loss": metrics.validation_loss,
        "train_accuracy": metrics.train_accuracy,
        "validation_accuracy": metrics.validation_accuracy,
        "test_accuracy": metrics.test_accuracy,
        "per_class_accuracy": metrics.per_class_accuracy,
        "confusion_matrix": metrics.confusion_matrix,
        "image_size": config.image_size,
        "export_format": export_format,
        "model_version": config.model_version,
        "dataset_version": config.dataset_version,
        "release_id": config.release_id,
        "training_duration_seconds": metrics.training_duration_seconds,
        "train_sample_count": metrics.train_sample_count,
        "validation_sample_count": metrics.validation_sample_count,
        "test_sample_count": metrics.test_sample_count,
        "model_parameter_count": metrics.model_parameter_count,
        "train_samples_per_second": metrics.train_samples_per_second,
        "torch_version": metrics.torch_version,
        "python_version": metrics.python_version,
        "platform": metrics.platform,
        "cpu_count": metrics.cpu_count,
        "cuda_available": metrics.cuda_available,
        "device_name": metrics.device_name,
        "gpu_peak_memory_allocated_mb": metrics.gpu_peak_memory_allocated_mb,
        "gpu_peak_memory_reserved_mb": metrics.gpu_peak_memory_reserved_mb,
        "production_ready": production_ready,
        "production_blockers": list(production_blockers),
        "prediction_confidence_threshold": config.prediction_confidence_threshold,
        "history": metrics.history,
    }

    (config.output_root / "classes.json").write_text(
        json.dumps(list(classes), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    sample_input = torch.randn(1, 3, config.image_size, config.image_size)
    model = model.cpu().eval()

    def write_manifest(export_path: Path) -> None:
        manifest_payload = build_manifest_payload(
            project_root=config.project_root,
            export_path=export_path,
            classes=list(classes),
            image_size=config.image_size,
            export_format=export_format,
            model_version=config.model_version,
            dataset_version=config.dataset_version,
            release_id=config.release_id,
            prediction_confidence_threshold=config.prediction_confidence_threshold,
            production_ready=production_ready,
            production_blockers=list(production_blockers),
        )
        (config.output_root / "model_manifest.json").write_text(
            json.dumps(manifest_payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    if export_format == "onnx":
        export_path = config.output_root / "rabbit_disease_demo.onnx"
        torch.onnx.export(
            model,
            sample_input,
            export_path,
            input_names=["input"],
            output_names=["output"],
            opset_version=13,
            dynamo=False,
        )
        metadata["export_artifact_size_bytes"] = export_path.stat().st_size
        (config.output_root / "metrics.json").write_text(
            json.dumps(metadata, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        write_manifest(export_path)
        return export_path, export_format

    export_path = config.output_root / "rabbit_disease_demo.pt"
    traced = torch.jit.trace(model, sample_input)
    traced.save(str(export_path))
    metadata["export_artifact_size_bytes"] = export_path.stat().st_size
    (config.output_root / "metrics.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    write_manifest(export_path)
    return export_path, export_format


def load_manifest(output_root: Path) -> ModelManifest:
    return load_manifest_from_artifacts(output_root)


def load_exported_model(output_root: Path) -> tuple[object, ModelManifest]:
    return load_exported_model_from_artifacts(output_root)


def predict_image(output_root: Path, image_path: Path, confidence_threshold: float | None = None) -> Dict[str, object]:
    return predict_image_from_artifacts(
        output_root=output_root,
        image_path=image_path,
        image_path_to_tensor=image_path_to_tensor,
        confidence_threshold=confidence_threshold,
    )


def predict_examples(model: nn.Module, config: DemoConfig, classes: Sequence[str]) -> List[Dict[str, object]]:
    predictions: List[Dict[str, object]] = []
    model = model.cpu().eval()

    for category in classes:
        sample_path = sorted((config.split_root("test") / category).glob("*"))[0]
        tensor = image_path_to_tensor(sample_path, config.image_size)
        flipped_tensor = torch.flip(tensor.unsqueeze(0), dims=[3])

        with torch.no_grad():
            output = model(torch.cat([tensor.unsqueeze(0), flipped_tensor], dim=0)).mean(dim=0, keepdim=True)
        probabilities = torch.softmax(output, dim=1).squeeze(0)
        predicted_index = int(output.argmax(dim=1).item())
        confidence = float(probabilities[predicted_index].item())
        predictions.append(
            {
                "file": sample_path.relative_to(config.project_root).as_posix(),
                "expected": category,
                "predicted": classes[predicted_index],
                "confidence": confidence,
                "correct": classes[predicted_index] == category,
            }
        )

    return predictions


def archive_release_bundle(config: DemoConfig) -> Path:
    archive_root = config.output_root / "releases" / config.release_id
    if archive_root.exists() or archive_root.is_symlink():
        raise FileExistsError(f"Release archive already exists and will not be overwritten: {archive_root}")
    archive_root.parent.mkdir(parents=True, exist_ok=True)
    staging_root = archive_root.parent / f".{archive_root.name}.staging-{uuid.uuid4().hex}"
    staging_root.mkdir()

    try:
        for item in config.output_root.iterdir():
            if item.is_symlink():
                raise ValueError("Release source contains a symbolic link and cannot be archived")
            if not item.is_file():
                continue
            shutil.copy2(item, staging_root / item.name)
        # The destination is immutable: never replace a prior release archive.
        staging_root.rename(archive_root)
    except Exception:
        shutil.rmtree(staging_root, ignore_errors=True)
        raise
    return archive_root


def package_release_bundle(archive_root: Path) -> Path:
    package_path = archive_root.parent / f"{archive_root.name}.zip"
    if package_path.exists() or package_path.is_symlink():
        raise FileExistsError(f"Release package already exists and will not be overwritten: {package_path}")
    files = sorted(path for path in archive_root.rglob("*") if path.is_file())
    if any(path.relative_to(archive_root).as_posix() == "bundle_integrity.json" for path in files):
        raise ValueError("Release archive uses the reserved bundle_integrity.json path")
    integrity = {
        "manifest_version": 1,
        "files": {
            path.relative_to(archive_root).as_posix(): {
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "size_bytes": path.stat().st_size,
            }
            for path in files
        },
    }
    created_package = False
    try:
        # Exclusive creation prevents a concurrent writer from replacing a prior ZIP.
        with package_path.open("xb") as package_file:
            created_package = True
            with zipfile.ZipFile(package_file, "w", compression=zipfile.ZIP_DEFLATED) as package:
                for path in files:
                    package.write(path, path.relative_to(archive_root).as_posix())
                package.writestr(
                    "bundle_integrity.json",
                    json.dumps(integrity, sort_keys=True, separators=(",", ":")),
                )
    except Exception:
        if created_package:
            package_path.unlink(missing_ok=True)
        raise
    return package_path


def verify_release_package(package_path: Path) -> dict[str, int]:
    """Verify ZIP file names, contents, and sizes against its embedded manifest."""
    with zipfile.ZipFile(package_path, "r") as package:
        entries = package.infolist()
        names = [entry.filename for entry in entries]
        if len(names) != len(set(names)):
            raise ValueError("Release package contains duplicate paths")
        for name in names:
            normalized = name.replace("\\", "/")
            candidate = Path(normalized)
            if candidate.is_absolute() or ".." in candidate.parts or normalized.startswith("/"):
                raise ValueError("Release package contains an unsafe path")
        if "bundle_integrity.json" not in names:
            raise ValueError("Release package integrity manifest is missing")
        try:
            manifest = json.loads(package.read("bundle_integrity.json"))
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise ValueError("Release package integrity manifest is invalid") from error
        if not isinstance(manifest, dict) or manifest.get("manifest_version") != 1:
            raise ValueError("Release package integrity manifest version is unsupported")
        expected = manifest.get("files")
        if not isinstance(expected, dict):
            raise ValueError("Release package integrity manifest files are invalid")
        if set(names) - {"bundle_integrity.json"} != set(expected):
            raise ValueError("Release package file list does not match its integrity manifest")
        total_bytes = 0
        for name, record in expected.items():
            if not isinstance(record, dict) or not isinstance(record.get("sha256"), str):
                raise ValueError("Release package integrity record is invalid")
            digest = hashlib.sha256()
            size = 0
            with package.open(name) as stream:
                while chunk := stream.read(1024 * 1024):
                    digest.update(chunk)
                    size += len(chunk)
            if digest.hexdigest() != record["sha256"] or size != record.get("size_bytes"):
                raise ValueError(f"Release package integrity check failed: {name}")
            total_bytes += size
        return {"files_verified": len(expected), "bytes_verified": total_bytes}


def _completed_process_counts(processes: Sequence[BusinessProcess], *, required: bool) -> tuple[int, int]:
    selected = [process for process in processes if process.required is required]
    completed = sum(1 for process in selected if process.status == "completed")
    return completed, len(selected)


def build_business_processes(summary: DemoSummary) -> List[BusinessProcess]:
    processes = [
        BusinessProcess(
            key="source-audit-and-curation",
            name="Source audit and curation",
            required=True,
            status="completed",
            summary=(
                f"Validated and selected {sum(summary.clean_counts.values())} curated source images across "
                f"{len(summary.classes)} categories from dataset {summary.dataset_version}."
            ),
            outputs=["02_przefiltrowane_ai", "03_gotowe_do_treningu"],
        ),
        BusinessProcess(
            key="training-and-evaluation",
            name="Training and evaluation",
            required=True,
            status="completed",
            summary=(
                f"Trained the release candidate on {summary.train_sample_count} train samples and evaluated "
                f"{summary.validation_sample_count + summary.test_sample_count} held-out samples."
            ),
            outputs=["04_wynik_eksportu/metrics.json"],
        ),
        BusinessProcess(
            key="release-quality-gates",
            name="Release quality gates",
            required=True,
            status="completed" if summary.production_ready else "blocked",
            summary=(
                "Release candidate met validation, test, and per-class quality gates."
                if summary.production_ready
                else "Release candidate was exported but still requires remediation before promotion."
            ),
            outputs=["04_wynik_eksportu/demo_summary.json", "04_wynik_eksportu/metrics.json"],
            blockers=list(summary.production_blockers),
        ),
        BusinessProcess(
            key="artifact-export-and-integrity",
            name="Artifact export and integrity",
            required=True,
            status="completed",
            summary="Exported the model artifact together with manifest, classes, metrics, and release summary.",
            outputs=[
                summary.export_path,
                "04_wynik_eksportu/model_manifest.json",
                "04_wynik_eksportu/classes.json",
                "04_wynik_eksportu/metrics.json",
                "04_wynik_eksportu/demo_summary.json",
            ],
        ),
        BusinessProcess(
            key="stakeholder-reporting",
            name="Stakeholder reporting",
            required=False,
            status="completed",
            summary="Generated static HTML assets for release review and customer-facing demo presentation.",
            outputs=[summary.report_path, summary.landing_page_path],
        ),
        BusinessProcess(
            key="prediction-preview",
            name="Prediction preview",
            required=False,
            status="completed",
            summary=f"Captured {len(summary.sample_predictions)} representative sample predictions for the release bundle.",
            outputs=[summary.report_path],
        ),
        BusinessProcess(
            key="release-archiving",
            name="Release archiving",
            required=False,
            status="completed" if summary.archived_bundle_path else "not_enabled",
            summary=(
                "Copied the generated bundle into the versioned release archive."
                if summary.archived_bundle_path
                else "Archive copy was intentionally skipped for this run."
            ),
            outputs=[summary.archived_bundle_path] if summary.archived_bundle_path else [],
        ),
        BusinessProcess(
            key="release-packaging",
            name="Release packaging",
            required=False,
            status="completed" if summary.release_package_path else "not_enabled",
            summary=(
                "Packaged the archived release bundle into a distributable ZIP artifact."
                if summary.release_package_path
                else "ZIP packaging was intentionally skipped for this run."
            ),
            outputs=[summary.release_package_path] if summary.release_package_path else [],
        ),
    ]
    return processes


def run_demo(config: DemoConfig) -> DemoSummary:
    clean_counts, split_counts = prepare_demo_data(config)
    model, classes, device, metrics = train_model(config)
    production_ready, production_blockers = determine_production_readiness(metrics, config)
    export_path, export_format = export_artifacts(
        model,
        config,
        classes,
        metrics,
        production_ready,
        production_blockers,
    )
    sample_predictions = predict_examples(model, config, classes)
    report_path = config.output_root / "demo_report.html"
    landing_page_path = config.output_root / "landing_page.html"

    summary = DemoSummary(
        device=device,
        classes=classes,
        clean_counts=clean_counts,
        split_counts=split_counts,
        best_epoch=metrics.best_epoch,
        train_accuracy=metrics.train_accuracy,
        validation_accuracy=metrics.validation_accuracy,
        test_accuracy=metrics.test_accuracy,
        per_class_accuracy=metrics.per_class_accuracy,
        confusion_matrix=metrics.confusion_matrix,
        export_path=export_path.relative_to(config.project_root).as_posix(),
        report_path=report_path.relative_to(config.project_root).as_posix(),
        landing_page_path=landing_page_path.relative_to(config.project_root).as_posix(),
        export_format=export_format,
        model_version=config.model_version,
        dataset_version=config.dataset_version,
        release_id=config.release_id,
        training_duration_seconds=metrics.training_duration_seconds,
        train_sample_count=metrics.train_sample_count,
        validation_sample_count=metrics.validation_sample_count,
        test_sample_count=metrics.test_sample_count,
        model_parameter_count=metrics.model_parameter_count,
        train_samples_per_second=metrics.train_samples_per_second,
        torch_version=metrics.torch_version,
        python_version=metrics.python_version,
        platform=metrics.platform,
        cpu_count=metrics.cpu_count,
        cuda_available=metrics.cuda_available,
        device_name=metrics.device_name,
        gpu_peak_memory_allocated_mb=metrics.gpu_peak_memory_allocated_mb,
        gpu_peak_memory_reserved_mb=metrics.gpu_peak_memory_reserved_mb,
        export_artifact_size_bytes=export_path.stat().st_size,
        production_ready=production_ready,
        production_blockers=production_blockers,
        history=metrics.history,
        sample_predictions=sample_predictions,
    )

    if config.archive_release_bundle or config.package_release_bundle:
        archived_bundle_path = archive_release_bundle(config)
        summary.archived_bundle_path = archived_bundle_path.relative_to(config.project_root).as_posix()
        if config.package_release_bundle:
            package_path = package_release_bundle(archived_bundle_path)
            summary.release_package_path = package_path.relative_to(config.project_root).as_posix()

    summary.business_processes = build_business_processes(summary)
    summary.required_processes_completed, summary.required_processes_total = _completed_process_counts(
        summary.business_processes,
        required=True,
    )
    summary.optional_processes_completed, summary.optional_processes_total = _completed_process_counts(
        summary.business_processes,
        required=False,
    )
    registry_db_path, registry_run_id = record_demo_run(config.project_root, config.output_root, summary)
    summary.registry_db_path = registry_db_path.relative_to(config.project_root).as_posix()
    summary.registry_run_id = registry_run_id

    (config.output_root / "demo_summary.json").write_text(
        json.dumps(asdict(summary), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    write_demo_report(report_path, summary)
    write_landing_page(landing_page_path, summary)

    if summary.archived_bundle_path:
        archived_bundle_path = config.project_root / summary.archived_bundle_path
        shutil.copy2(config.output_root / "demo_summary.json", archived_bundle_path / "demo_summary.json")
        shutil.copy2(report_path, archived_bundle_path / report_path.name)
        shutil.copy2(landing_page_path, archived_bundle_path / landing_page_path.name)
        shutil.copy2(registry_db_path, archived_bundle_path / registry_db_path.name)

    return summary
