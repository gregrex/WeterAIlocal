from __future__ import annotations

import hashlib
import json
import random
import shutil
from dataclasses import asdict
from pathlib import Path
from typing import TYPE_CHECKING, Dict, Iterable, List, Sequence

from PIL import Image, ImageEnhance, ImageOps, UnidentifiedImageError
import torch
from torch.utils.data import Dataset

from .contracts import DatasetAuditSummary, DatasetCleaningSummary, validate_distinct_relative_directories, validate_relative_directory_name
from .runtime import configure_runtime

if TYPE_CHECKING:
    from .contracts import DemoConfig


class FolderImageDataset(Dataset[tuple[torch.Tensor, int]]):
    def __init__(
        self,
        root: Path,
        classes: Sequence[str],
        image_size: int,
        *,
        augment: bool = False,
        normalize_mean: Sequence[float] | None = None,
        normalize_std: Sequence[float] | None = None,
    ) -> None:
        self.image_size = image_size
        self.augment = augment
        self.classes = list(classes)
        self.class_to_index = {name: index for index, name in enumerate(self.classes)}
        if (normalize_mean is None) != (normalize_std is None):
            raise ValueError("normalize_mean and normalize_std must be provided together")
        self.normalize_mean = torch.tensor(normalize_mean, dtype=torch.float32).view(3, 1, 1) if normalize_mean is not None else None
        self.normalize_std = torch.tensor(normalize_std, dtype=torch.float32).view(3, 1, 1) if normalize_std is not None else None
        self.samples: List[tuple[Path, int]] = []

        for category in self.classes:
            category_dir = root / category
            for image_path in sorted(category_dir.glob("*")):
                if image_path.is_file():
                    self.samples.append((image_path, self.class_to_index[category]))

        if not self.samples:
            raise ValueError(f"No images found under {root}")

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, index: int) -> tuple[torch.Tensor, int]:
        image_path, label = self.samples[index]
        tensor = image_path_to_tensor(image_path, self.image_size, augment=self.augment)
        if self.normalize_mean is not None and self.normalize_std is not None:
            tensor = (tensor - self.normalize_mean) / self.normalize_std
        return tensor, label


def _open_rgb_image(path: Path) -> Image.Image:
    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image)
        return image.convert("RGB")


def _fit_image(image: Image.Image, image_size: int) -> Image.Image:
    return ImageOps.pad(
        image,
        (image_size, image_size),
        method=Image.Resampling.BILINEAR,
        color=(16, 16, 16),
        centering=(0.5, 0.5),
    )


def load_rgb_image(path: Path, image_size: int, *, augment: bool = False):
    image = _open_rgb_image(path)
    if augment:
        image = augment_image_object(image, image_size)
    else:
        image = _fit_image(image, image_size)
    return torch.tensor(list(image.getdata()), dtype=torch.uint8).reshape(image_size, image_size, 3).numpy()


def image_path_to_tensor(path: Path, image_size: int, *, augment: bool = False) -> torch.Tensor:
    image = load_rgb_image(path, image_size, augment=augment)
    return torch.from_numpy(image).permute(2, 0, 1).float() / 255.0


def ensure_structure(config: DemoConfig, categories: Sequence[str], splits: Sequence[str]) -> None:
    config.clean_root.mkdir(parents=True, exist_ok=True)
    config.train_root.mkdir(parents=True, exist_ok=True)
    config.output_root.mkdir(parents=True, exist_ok=True)

    for category in categories:
        (config.clean_root / category).mkdir(parents=True, exist_ok=True)
        for split in splits:
            (config.split_root(split) / category).mkdir(parents=True, exist_ok=True)


def clear_directory(directory: Path) -> None:
    if not directory.exists():
        directory.mkdir(parents=True, exist_ok=True)
        return

    for item in directory.iterdir():
        if item.is_file():
            item.unlink()
        elif item.is_dir():
            shutil.rmtree(item)


def clear_split_category(config: DemoConfig, category: str, splits: Sequence[str]) -> None:
    for split in splits:
        category_dir = config.split_root(split) / category
        clear_directory(category_dir)


def is_valid_image_file(image_path: Path) -> bool:
    try:
        with Image.open(image_path) as image:
            image.verify()
        return True
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        return False


def compute_file_hash(image_path: Path) -> str:
    return hashlib.sha256(image_path.read_bytes()).hexdigest()


def iter_valid_source_images(category_dir: Path) -> Iterable[Path]:
    for image_path in sorted(category_dir.glob("*")):
        if not image_path.is_file():
            continue
        if not is_valid_image_file(image_path):
            continue
        yield image_path


def select_demo_images(category_dir: Path, limit: int, seed: int) -> List[Path]:
    deduplicated: List[Path] = []
    seen_hashes: set[str] = set()
    for image_path in iter_valid_source_images(category_dir):
        file_hash = compute_file_hash(image_path)
        if file_hash in seen_hashes:
            continue
        seen_hashes.add(file_hash)
        deduplicated.append(image_path)

    selected = deduplicated
    if len(selected) < limit:
        raise ValueError(
            f"Category '{category_dir.name}' contains only {len(selected)} valid images, expected at least {limit}."
        )

    random.Random(seed).shuffle(selected)
    return selected[:limit]


def compute_split_sizes(total: int, validation_split: float, test_split: float) -> Dict[str, int]:
    validation_count = max(1, int(round(total * validation_split)))
    test_count = max(1, int(round(total * test_split)))
    train_count = total - validation_count - test_count

    while train_count < 3:
        if validation_count > test_count and validation_count > 1:
            validation_count -= 1
        elif test_count > 1:
            test_count -= 1
        else:
            break
        train_count = total - validation_count - test_count

    if train_count < 3:
        raise ValueError("Not enough samples to create train/validation/test splits with at least 3 training images")

    return {"train": train_count, "validation": validation_count, "test": test_count}


def prepare_demo_data(config: DemoConfig, categories: Sequence[str], splits: Sequence[str]) -> tuple[Dict[str, int], Dict[str, Dict[str, int]]]:
    configure_runtime(config.seed)
    ensure_structure(config, categories, splits)
    validate_source_dataset(config, categories)

    clean_counts: Dict[str, int] = {}
    split_counts: Dict[str, Dict[str, int]] = {}

    for category_index, category in enumerate(categories):
        source_dir = config.source_root / category
        clean_dir = config.clean_root / category

        clear_directory(clean_dir)
        clear_split_category(config, category, splits)

        selected = select_demo_images(source_dir, config.clean_samples_per_class, config.seed + category_index)
        split_sizes = compute_split_sizes(
            len(selected),
            validation_split=config.validation_split,
            test_split=config.test_split,
        )

        for index, image_path in enumerate(selected):
            target_path = clean_dir / f"{index:03d}{image_path.suffix.lower()}"
            shutil.copy2(image_path, target_path)

        clean_counts[category] = len(selected)
        split_counts[category] = populate_split_directories(clean_dir, category, split_sizes, config)

    return clean_counts, split_counts


def validate_source_dataset(config: DemoConfig, categories: Sequence[str]) -> Dict[str, int]:
    valid_counts: Dict[str, int] = {}
    errors: List[str] = []
    hash_categories: Dict[str, set[str]] = {}

    for category in categories:
        category_dir = config.source_root / category
        if not category_dir.is_dir():
            errors.append(f"missing source category directory '{category}'")
            continue

        deduplicated_hashes: set[str] = set()
        for image_path in iter_valid_source_images(category_dir):
            file_hash = compute_file_hash(image_path)
            deduplicated_hashes.add(file_hash)
            hash_categories.setdefault(file_hash, set()).add(category)
        valid_counts[category] = len(deduplicated_hashes)
        if len(deduplicated_hashes) < config.clean_samples_per_class:
            errors.append(
                f"category '{category}' has only {len(deduplicated_hashes)} unique valid images; "
                f"requires at least {config.clean_samples_per_class}"
            )

    conflicting_categories = sorted(
        {category for category_set in hash_categories.values() if len(category_set) > 1 for category in category_set}
    )
    if conflicting_categories:
        errors.append(
            "identical image content appears in multiple source categories: "
            + ", ".join(conflicting_categories)
        )

    if errors:
        raise ValueError("Source dataset validation failed: " + "; ".join(errors))

    return valid_counts


def populate_split_directories(
    clean_dir: Path,
    category: str,
    split_sizes: Dict[str, int],
    config: DemoConfig,
) -> Dict[str, int]:
    clean_images = sorted(clean_dir.glob("*"))
    if not clean_images:
        raise ValueError(f"No clean images prepared for category '{category}'.")

    train_end = split_sizes["train"]
    validation_end = train_end + split_sizes["validation"]
    train_sources = clean_images[:train_end]
    validation_sources = clean_images[train_end:validation_end]
    test_sources = clean_images[validation_end:]

    generate_training_images(train_sources, config.split_root("train") / category, category, config)
    copy_split_images(validation_sources, config.split_root("validation") / category)
    copy_split_images(test_sources, config.split_root("test") / category)

    return {
        "train": len(list((config.split_root("train") / category).glob("*"))),
        "validation": len(validation_sources),
        "test": len(test_sources),
    }


def generate_training_images(
    source_images: Sequence[Path],
    train_dir: Path,
    category: str,
    config: DemoConfig,
) -> None:
    if not source_images:
        raise ValueError(f"No training source images prepared for category '{category}'.")

    train_dir.mkdir(parents=True, exist_ok=True)
    clear_directory(train_dir)

    index = 0
    while index < config.train_images_per_class:
        for source_path in source_images:
            if index >= config.train_images_per_class:
                break

            augmented = augment_image(source_path, index, config.image_size)
            target_path = train_dir / f"{category}_{index:03d}.jpg"
            augmented.save(target_path, format="JPEG", quality=92)
            index += 1


def copy_split_images(source_images: Sequence[Path], target_dir: Path) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)
    clear_directory(target_dir)
    for index, source_path in enumerate(source_images):
        shutil.copy2(source_path, target_dir / f"{index:03d}{source_path.suffix.lower()}")


def augment_image_object(image: Image.Image, image_size: int, *, variant_index: int | None = None) -> Image.Image:
    if variant_index is None:
        if random.random() < 0.5:
            image = ImageOps.mirror(image)
        if random.random() < 0.2:
            image = ImageOps.flip(image)
        if random.random() < 0.35:
            image = ImageOps.autocontrast(image)
        rotation = random.uniform(-18.0, 18.0)
        brightness = random.uniform(0.88, 1.14)
        contrast = random.uniform(0.9, 1.15)
        sharpness = random.uniform(0.9, 1.18)
    else:
        if variant_index % 2:
            image = ImageOps.mirror(image)
        if variant_index % 7 == 0:
            image = ImageOps.flip(image)
        if variant_index % 3 == 0:
            image = ImageOps.autocontrast(image)
        rotation = (-18, -12, -6, 0, 6, 12, 18)[variant_index % 7]
        brightness = (0.88, 0.94, 1.0, 1.06, 1.12)[variant_index % 5]
        contrast = (0.9, 1.0, 1.08, 1.15)[variant_index % 4]
        sharpness = (0.9, 1.0, 1.08, 1.15)[variant_index % 4]

    image = image.rotate(rotation, resample=Image.Resampling.BILINEAR, fillcolor=(16, 16, 16))
    image = ImageEnhance.Brightness(image).enhance(brightness)
    image = ImageEnhance.Contrast(image).enhance(contrast)
    image = ImageEnhance.Sharpness(image).enhance(sharpness)
    return _fit_image(image, image_size)


def augment_image(source_path: Path, variant_index: int, image_size: int) -> Image.Image:
    return augment_image_object(_open_rgb_image(source_path), image_size, variant_index=variant_index)


def audit_source_data(project_root: Path, categories: Sequence[str], source_dir_name: str = "01_surowe_z_bing"):
    project_root = Path(project_root).resolve()
    source_dir_name = validate_relative_directory_name("source_dir_name", source_dir_name)
    source_root = project_root / source_dir_name
    category_counts: Dict[str, Dict[str, int]] = {}
    file_hashes: Dict[str, List[str]] = {}
    total_files = 0
    valid_files = 0
    invalid_files = 0

    for category in categories:
        category_dir = source_root / category
        counts = {"total": 0, "valid": 0, "invalid": 0}
        for image_path in sorted(category_dir.glob("*")):
            if not image_path.is_file():
                continue

            counts["total"] += 1
            total_files += 1
            if is_valid_image_file(image_path):
                counts["valid"] += 1
                valid_files += 1
                file_hash = compute_file_hash(image_path)
                file_hashes.setdefault(file_hash, []).append(str(image_path.relative_to(project_root)))
            else:
                counts["invalid"] += 1
                invalid_files += 1

        category_counts[category] = counts

    duplicate_groups = [paths for paths in file_hashes.values() if len(paths) > 1]
    duplicate_file_count = sum(len(paths) for paths in duplicate_groups)
    return DatasetAuditSummary(
        source_dir=source_dir_name,
        category_counts=category_counts,
        total_files=total_files,
        valid_files=valid_files,
        invalid_files=invalid_files,
        duplicate_file_count=duplicate_file_count,
        duplicate_groups=duplicate_groups,
    )


def clean_source_data(
    project_root: Path,
    categories: Sequence[str],
    source_dir_name: str = "01_surowe_z_bing",
    cleaned_dir_name: str = "01_surowe_z_bing_cleaned",
):
    project_root = Path(project_root).resolve()
    normalized_directories = validate_distinct_relative_directories(
        {
            "source_dir_name": source_dir_name,
            "cleaned_dir_name": cleaned_dir_name,
        }
    )
    source_dir_name = normalized_directories["source_dir_name"]
    cleaned_dir_name = normalized_directories["cleaned_dir_name"]
    source_root = project_root / source_dir_name
    cleaned_root = project_root / cleaned_dir_name
    clear_directory(cleaned_root)

    category_counts: Dict[str, Dict[str, int]] = {}
    valid_records: List[tuple[str, str, Path]] = []
    invalid_files = 0

    for category in categories:
        source_category_dir = source_root / category
        cleaned_category_dir = cleaned_root / category
        cleaned_category_dir.mkdir(parents=True, exist_ok=True)
        counts = {"total": 0, "kept": 0, "invalid": 0, "duplicates_removed": 0, "cross_category_removed": 0}

        for image_path in sorted(source_category_dir.glob("*")):
            if not image_path.is_file():
                continue
            counts["total"] += 1

            if not is_valid_image_file(image_path):
                counts["invalid"] += 1
                invalid_files += 1
                continue

            valid_records.append((category, compute_file_hash(image_path), image_path))

        category_counts[category] = counts

    hash_to_records: Dict[str, List[tuple[str, Path]]] = {}
    for category, file_hash, image_path in valid_records:
        hash_to_records.setdefault(file_hash, []).append((category, image_path))

    cross_category_conflicts = {
        file_hash: records
        for file_hash, records in hash_to_records.items()
        if len({category for category, _ in records}) > 1
    }
    cross_category_conflict_groups = [
        [str(path.relative_to(project_root)) for _, path in records]
        for records in cross_category_conflicts.values()
    ]

    kept_files = 0
    removed_duplicate_files = 0
    removed_cross_category_conflicts = 0

    for category in categories:
        kept_hashes: set[str] = set()
        kept_index = 0

        for file_hash, records in hash_to_records.items():
            category_records = [path for record_category, path in records if record_category == category]
            if not category_records:
                continue

            if file_hash in cross_category_conflicts:
                category_counts[category]["cross_category_removed"] += len(category_records)
                removed_cross_category_conflicts += len(category_records)
                continue

            if file_hash in kept_hashes:
                continue

            kept_hashes.add(file_hash)
            first_path = sorted(category_records)[0]
            target_path = cleaned_root / category / f"{kept_index:05d}{first_path.suffix.lower()}"
            shutil.copy2(first_path, target_path)
            kept_index += 1
            kept_files += 1
            category_counts[category]["kept"] += 1

            duplicates_removed = len(category_records) - 1
            if duplicates_removed > 0:
                category_counts[category]["duplicates_removed"] += duplicates_removed
                removed_duplicate_files += duplicates_removed

    summary = DatasetCleaningSummary(
        source_dir=source_dir_name,
        cleaned_dir=cleaned_dir_name,
        category_counts=category_counts,
        total_valid_files=len(valid_records),
        kept_files=kept_files,
        invalid_files=invalid_files,
        removed_duplicate_files=removed_duplicate_files,
        removed_cross_category_conflicts=removed_cross_category_conflicts,
        cross_category_conflict_groups=cross_category_conflict_groups,
    )
    (cleaned_root / "cleaning_report.json").write_text(
        json.dumps(asdict(summary), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return summary
