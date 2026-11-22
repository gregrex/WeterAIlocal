from __future__ import annotations

import importlib
import importlib.metadata
import platform
import sys
from pathlib import Path
from typing import List

from .artifacts import load_manifest
from .contracts import CATEGORIES, DoctorSummary, HealthCheckResult, validate_relative_directory_name
from .data_prep import audit_source_data, validate_source_dataset


_STATUS_PRIORITY = {"ok": 0, "warning": 1, "error": 2}


def _module_available(module_name: str) -> bool:
    try:
        importlib.import_module(module_name)
    except ModuleNotFoundError:
        return False
    return True


def _overall_status(checks: List[HealthCheckResult]) -> str:
    worst = max((_STATUS_PRIORITY.get(check.status, 2) for check in checks), default=0)
    for status, priority in _STATUS_PRIORITY.items():
        if priority == worst:
            return status
    return "error"


def check_python_runtime() -> HealthCheckResult:
    version_text = platform.python_version()
    if sys.version_info < (3, 11):
        return HealthCheckResult(
            name="python-runtime",
            status="error",
            summary="Python 3.11+ is required.",
            details={"python_version": version_text},
        )
    return HealthCheckResult(
        name="python-runtime",
        status="ok",
        summary="Python runtime is supported.",
        details={"python_version": version_text},
    )


def check_core_dependencies() -> HealthCheckResult:
    dependencies = {}
    missing = []
    for distribution_name in ("Pillow", "torch", "torchvision"):
        try:
            dependencies[distribution_name] = importlib.metadata.version(distribution_name)
        except importlib.metadata.PackageNotFoundError:
            missing.append(distribution_name)

    if missing:
        return HealthCheckResult(
            name="core-dependencies",
            status="error",
            summary="Required Python packages are missing.",
            details={"missing": missing, "detected": dependencies},
        )

    return HealthCheckResult(
        name="core-dependencies",
        status="ok",
        summary="Required Python packages are installed.",
        details={"detected": dependencies},
    )


def check_optional_onnx_stack() -> HealthCheckResult:
    onnx_available = _module_available("onnx")
    onnxruntime_available = _module_available("onnxruntime")
    if onnx_available and onnxruntime_available:
        return HealthCheckResult(
            name="optional-onnx-stack",
            status="ok",
            summary="Optional ONNX export and inference stack is available.",
            details={"onnx": True, "onnxruntime": True},
        )
    return HealthCheckResult(
        name="optional-onnx-stack",
        status="ok",
        summary="ONNX support is unavailable; TorchScript remains the supported fallback path.",
        details={"onnx": onnx_available, "onnxruntime": onnxruntime_available},
    )


def check_source_dataset(project_root: Path, source_dir_name: str, clean_samples_per_class: int) -> HealthCheckResult:
    project_root = Path(project_root).resolve()
    try:
        source_dir_name = validate_relative_directory_name("source_dir_name", source_dir_name)
    except ValueError as error:
        return HealthCheckResult(
            name="source-dataset",
            status="error",
            summary=str(error),
            details={"source_dir_name": source_dir_name},
        )

    source_root = project_root / source_dir_name
    if not source_root.exists():
        return HealthCheckResult(
            name="source-dataset",
            status="error",
            summary="Configured source dataset directory does not exist.",
            details={"source_root": str(source_root)},
        )

    audit_summary = audit_source_data(project_root, CATEGORIES, source_dir_name)
    details = {
        "source_root": str(source_root),
        "total_files": audit_summary.total_files,
        "valid_files": audit_summary.valid_files,
        "invalid_files": audit_summary.invalid_files,
        "duplicate_file_count": audit_summary.duplicate_file_count,
        "category_counts": audit_summary.category_counts,
        "required_unique_valid_images_per_category": clean_samples_per_class,
    }

    try:
        from .contracts import DemoConfig

        validate_source_dataset(
            DemoConfig(
                project_root=project_root,
                source_dir_name=source_dir_name,
                clean_dir_name="__doctor_clean__",
                train_dir_name="__doctor_train__",
                output_dir_name="__doctor_output__",
                clean_samples_per_class=clean_samples_per_class,
            ),
            CATEGORIES,
        )
    except ValueError as error:
        return HealthCheckResult(
            name="source-dataset",
            status="error",
            summary=str(error),
            details=details,
        )

    if audit_summary.invalid_files or audit_summary.duplicate_file_count:
        return HealthCheckResult(
            name="source-dataset",
            status="warning",
            summary="Dataset is usable, but audit found invalid files or duplicate content.",
            details=details,
        )

    return HealthCheckResult(
        name="source-dataset",
        status="ok",
        summary="Dataset is complete and passes preflight validation.",
        details=details,
    )


def check_output_artifacts(project_root: Path, output_dir_name: str) -> HealthCheckResult:
    project_root = Path(project_root).resolve()
    try:
        output_dir_name = validate_relative_directory_name("output_dir_name", output_dir_name)
    except ValueError as error:
        return HealthCheckResult(
            name="export-artifacts",
            status="error",
            summary=str(error),
            details={"output_dir_name": output_dir_name},
        )

    output_root = project_root / output_dir_name
    manifest_path = output_root / "model_manifest.json"
    if not output_root.exists():
        return HealthCheckResult(
            name="export-artifacts",
            status="warning",
            summary="Output directory does not exist yet; run demo.py to generate release artifacts.",
            details={"output_root": str(output_root)},
        )
    if not manifest_path.is_file():
        return HealthCheckResult(
            name="export-artifacts",
            status="warning",
            summary="Output directory exists, but no exported model manifest is present yet.",
            details={"output_root": str(output_root)},
        )

    try:
        manifest = load_manifest(output_root)
    except (FileNotFoundError, RuntimeError, ValueError) as error:
        return HealthCheckResult(
            name="export-artifacts",
            status="error",
            summary=str(error),
            details={"output_root": str(output_root)},
        )

    if not manifest.production_ready:
        return HealthCheckResult(
            name="export-artifacts",
            status="warning",
            summary="Exported artifacts are valid, but the release is blocked by quality gates.",
            details={
                "output_root": str(output_root),
                "release_id": manifest.release_id,
                "model_version": manifest.model_version,
                "dataset_version": manifest.dataset_version,
                "export_format": manifest.export_format,
                "artifact_path": str(manifest.artifact_path),
                "production_ready": manifest.production_ready,
                "production_blockers": manifest.production_blockers,
            },
        )

    return HealthCheckResult(
        name="export-artifacts",
        status="ok",
        summary="Exported artifacts are present and the manifest validates successfully.",
        details={
            "output_root": str(output_root),
            "release_id": manifest.release_id,
            "model_version": manifest.model_version,
            "dataset_version": manifest.dataset_version,
            "export_format": manifest.export_format,
            "artifact_path": str(manifest.artifact_path),
            "production_ready": manifest.production_ready,
            "production_blockers": manifest.production_blockers,
        },
    )


def run_doctor(
    project_root: Path,
    *,
    source_dir_name: str = "01_surowe_z_bing",
    output_dir_name: str = "04_wynik_eksportu",
    clean_samples_per_class: int = 5,
    check_dataset: bool = True,
    check_artifacts: bool = True,
) -> DoctorSummary:
    checks = [
        check_python_runtime(),
        check_core_dependencies(),
        check_optional_onnx_stack(),
    ]
    if check_dataset:
        checks.append(check_source_dataset(project_root, source_dir_name, clean_samples_per_class))
    if check_artifacts:
        checks.append(check_output_artifacts(project_root, output_dir_name))
    return DoctorSummary(overall_status=_overall_status(checks), checks=checks)
