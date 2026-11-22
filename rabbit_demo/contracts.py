from __future__ import annotations

from dataclasses import dataclass, field
import os
import platform
from pathlib import Path
import re
from typing import Dict, List, Sequence


CATEGORIES: Sequence[str] = (
    "myksomatoza",
    "odgniecenia",
    "swierzbowiec_uszny",
    "wady_zgryzu",
    "zdrowy",
)
SPLITS: Sequence[str] = ("train", "validation", "test")


def normalize_release_token(value: str) -> str:
    normalized = re.sub(r"[^A-Za-z0-9._-]+", "-", value.strip())
    normalized = normalized.strip("-._")
    if not normalized:
        raise ValueError("release token must contain at least one alphanumeric character")
    return normalized


def _normalize_relative_directory(value: str) -> str:
    normalized = value.replace("/", "\\").strip().strip("\\")
    return normalized


def validate_relative_directory_name(field_name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")

    normalized = _normalize_relative_directory(value)
    if not normalized:
        raise ValueError(f"{field_name} must not point to the project root")

    candidate = Path(normalized)
    if candidate.is_absolute():
        raise ValueError(f"{field_name} must be a relative path inside the project root")
    if any(part in {"..", "."} for part in candidate.parts):
        raise ValueError(f"{field_name} must not contain '.' or '..' path segments")
    return normalized


def validate_distinct_relative_directories(field_values: Dict[str, str]) -> Dict[str, str]:
    normalized_values = {
        field_name: validate_relative_directory_name(field_name, value)
        for field_name, value in field_values.items()
    }

    seen_directories: Dict[str, str] = {}
    for field_name, normalized in normalized_values.items():
        normalized_key = _normalize_relative_directory(normalized).lower()
        previous = seen_directories.get(normalized_key)
        if previous is not None:
            raise ValueError(f"{field_name} must differ from {previous} to avoid destructive directory overlap")
        seen_directories[normalized_key] = field_name
    return normalized_values


@dataclass(slots=True)
class DemoConfig:
    project_root: Path
    source_dir_name: str = "01_surowe_z_bing"
    clean_dir_name: str = "02_przefiltrowane_ai"
    train_dir_name: str = "03_gotowe_do_treningu"
    output_dir_name: str = "04_wynik_eksportu"
    clean_samples_per_class: int = 159
    train_images_per_class: int = 320
    validation_split: float = 0.1
    test_split: float = 0.1
    image_size: int = 224
    batch_size: int = 16
    epochs: int = 12
    learning_rate: float = 0.001
    hidden_units: int = 128
    seed: int = 42
    export_format: str = "auto"
    weight_decay: float = 0.0001
    min_validation_accuracy: float = 0.7
    min_test_accuracy: float = 0.7
    prediction_confidence_threshold: float = 0.6
    model_version: str = "0.1.0"
    dataset_version: str = "auto"
    release_id: str = "auto"
    archive_release_bundle: bool = False
    package_release_bundle: bool = False

    def __post_init__(self) -> None:
        self.project_root = Path(self.project_root).resolve()
        if self.dataset_version == "auto":
            self.dataset_version = self.source_dir_name
        if self.release_id == "auto":
            self.release_id = f"{normalize_release_token(self.model_version)}__{normalize_release_token(self.dataset_version)}"
        self.validate()

    def validate(self) -> None:
        integer_fields = {
            "clean_samples_per_class": self.clean_samples_per_class,
            "train_images_per_class": self.train_images_per_class,
            "image_size": self.image_size,
            "batch_size": self.batch_size,
            "epochs": self.epochs,
            "hidden_units": self.hidden_units,
            "seed": self.seed,
        }
        for field_name, value in integer_fields.items():
            if value <= 0:
                raise ValueError(f"{field_name} must be greater than zero")

        if self.clean_samples_per_class < 5:
            raise ValueError("clean_samples_per_class must be at least 5 to create train, validation, and test splits")
        if self.train_images_per_class < 1:
            raise ValueError("train_images_per_class must be at least 1")
        if self.learning_rate <= 0:
            raise ValueError("learning_rate must be greater than zero")
        if self.weight_decay < 0:
            raise ValueError("weight_decay cannot be negative")
        if self.validation_split <= 0 or self.test_split <= 0:
            raise ValueError("validation_split and test_split must be greater than zero")
        if self.validation_split + self.test_split >= 1:
            raise ValueError("validation_split + test_split must be less than 1")
        if self.export_format not in {"auto", "torchscript", "onnx"}:
            raise ValueError("export_format must be one of: auto, torchscript, onnx")
        for metric_name, value in {
            "min_validation_accuracy": self.min_validation_accuracy,
            "min_test_accuracy": self.min_test_accuracy,
            "prediction_confidence_threshold": self.prediction_confidence_threshold,
        }.items():
            if not 0 <= value <= 1:
                raise ValueError(f"{metric_name} must be between 0 and 1")
        normalized_directories = validate_distinct_relative_directories(
            {
            "source_dir_name": self.source_dir_name,
            "clean_dir_name": self.clean_dir_name,
            "train_dir_name": self.train_dir_name,
            "output_dir_name": self.output_dir_name,
            }
        )
        for field_name, value in normalized_directories.items():
            setattr(self, field_name, value)
        for field_name, value in {
            "model_version": self.model_version,
            "dataset_version": self.dataset_version,
            "release_id": self.release_id,
        }.items():
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")
            if any(character in value for character in "\\/\r\n\t"):
                raise ValueError(f"{field_name} must not contain path separators or control characters")

    @property
    def source_root(self) -> Path:
        return self.project_root / self.source_dir_name

    @property
    def clean_root(self) -> Path:
        return self.project_root / self.clean_dir_name

    @property
    def train_root(self) -> Path:
        return self.project_root / self.train_dir_name

    @property
    def output_root(self) -> Path:
        return self.project_root / self.output_dir_name

    def split_root(self, split: str) -> Path:
        if split not in SPLITS:
            raise ValueError(f"split must be one of: {', '.join(SPLITS)}")
        return self.train_root / split


@dataclass(slots=True)
class TrainingMetrics:
    best_epoch: int
    train_loss: float
    validation_loss: float
    train_accuracy: float
    validation_accuracy: float
    test_accuracy: float
    per_class_accuracy: Dict[str, float]
    confusion_matrix: Dict[str, Dict[str, int]]
    training_duration_seconds: float
    train_sample_count: int
    validation_sample_count: int
    test_sample_count: int
    model_parameter_count: int
    train_samples_per_second: float
    torch_version: str
    python_version: str
    platform: str
    cpu_count: int
    cuda_available: bool
    device_name: str
    gpu_peak_memory_allocated_mb: float
    gpu_peak_memory_reserved_mb: float
    history: List[Dict[str, float]] = field(default_factory=list)


@dataclass(slots=True)
class BusinessProcess:
    key: str
    name: str
    required: bool
    status: str
    summary: str
    outputs: List[str] = field(default_factory=list)
    blockers: List[str] = field(default_factory=list)


@dataclass(slots=True)
class DemoSummary:
    device: str
    classes: List[str]
    clean_counts: Dict[str, int]
    split_counts: Dict[str, Dict[str, int]]
    best_epoch: int
    train_accuracy: float
    validation_accuracy: float
    test_accuracy: float
    per_class_accuracy: Dict[str, float]
    confusion_matrix: Dict[str, Dict[str, int]]
    export_path: str
    report_path: str
    landing_page_path: str
    export_format: str
    model_version: str
    dataset_version: str
    release_id: str
    training_duration_seconds: float
    train_sample_count: int
    validation_sample_count: int
    test_sample_count: int
    model_parameter_count: int
    train_samples_per_second: float
    torch_version: str
    python_version: str
    platform: str
    cpu_count: int
    cuda_available: bool
    device_name: str
    gpu_peak_memory_allocated_mb: float
    gpu_peak_memory_reserved_mb: float
    export_artifact_size_bytes: int
    production_ready: bool
    production_blockers: List[str]
    history: List[Dict[str, float]]
    sample_predictions: List[Dict[str, object]]
    business_processes: List[BusinessProcess] = field(default_factory=list)
    required_processes_completed: int = 0
    required_processes_total: int = 0
    optional_processes_completed: int = 0
    optional_processes_total: int = 0
    registry_db_path: str | None = None
    registry_run_id: str | None = None
    archived_bundle_path: str | None = None
    release_package_path: str | None = None


@dataclass(slots=True)
class DatasetAuditSummary:
    source_dir: str
    category_counts: Dict[str, Dict[str, int]]
    total_files: int
    valid_files: int
    invalid_files: int
    duplicate_file_count: int
    duplicate_groups: List[List[str]]


@dataclass(slots=True)
class DatasetCleaningSummary:
    source_dir: str
    cleaned_dir: str
    category_counts: Dict[str, Dict[str, int]]
    total_valid_files: int
    kept_files: int
    invalid_files: int
    removed_duplicate_files: int
    removed_cross_category_conflicts: int
    cross_category_conflict_groups: List[List[str]]


@dataclass(slots=True)
class HealthCheckResult:
    name: str
    status: str
    summary: str
    details: Dict[str, object] = field(default_factory=dict)


@dataclass(slots=True)
class DoctorSummary:
    overall_status: str
    checks: List[HealthCheckResult]


def collect_runtime_metadata() -> Dict[str, object]:
    return {
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "cpu_count": os.cpu_count() or 1,
    }
