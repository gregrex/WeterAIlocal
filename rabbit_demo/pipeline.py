from __future__ import annotations

import json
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
    CATEGORIES,
    SPLITS,
    DatasetAuditSummary,
    DatasetCleaningSummary,
    DemoConfig,
    DemoSummary,
    TrainingMetrics,
)
from .reporting import write_demo_report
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

        with torch.no_grad():
            output = model(tensor.unsqueeze(0))
        probabilities = torch.softmax(output, dim=1).squeeze(0)
        predicted_index = int(output.argmax(dim=1).item())
        confidence = float(probabilities[predicted_index].item())
        predictions.append(
            {
                "file": str(sample_path.relative_to(config.project_root)),
                "expected": category,
                "predicted": classes[predicted_index],
                "confidence": confidence,
                "correct": classes[predicted_index] == category,
            }
        )

    return predictions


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
        export_path=str(export_path.relative_to(config.project_root)),
        report_path=str(report_path.relative_to(config.project_root)),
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
        sample_predictions=sample_predictions,
    )

    (config.output_root / "demo_summary.json").write_text(
        json.dumps(asdict(summary), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    write_demo_report(report_path, summary)
    return summary
