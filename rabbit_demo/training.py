from __future__ import annotations

import copy
import time
from typing import TYPE_CHECKING, Dict, List, Sequence

import torch
from torch import nn
from torch.utils.data import DataLoader

from .contracts import TrainingMetrics, collect_runtime_metadata
from .data_prep import FolderImageDataset, image_path_to_tensor
from .runtime import configure_runtime

try:
    from torchvision.models import ResNet18_Weights, resnet18
except Exception:  # pragma: no cover - optional dependency path
    ResNet18_Weights = None
    resnet18 = None

if TYPE_CHECKING:
    from .contracts import DemoConfig


def get_device() -> torch.device:
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


class ConvBlock(nn.Module):
    def __init__(self, in_channels: int, out_channels: int, *, pool: bool = True) -> None:
        super().__init__()
        layers: List[nn.Module] = [
            nn.Conv2d(in_channels, out_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.SiLU(),
            nn.Conv2d(out_channels, out_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.SiLU(),
        ]
        if pool:
            layers.append(nn.MaxPool2d(2))
        self.block = nn.Sequential(*layers)

    def forward(self, inputs: torch.Tensor) -> torch.Tensor:
        return self.block(inputs)


class RabbitDiseaseClassifier(nn.Module):
    def __init__(self, hidden_units: int, class_count: int) -> None:
        super().__init__()
        self.features = nn.Sequential(
            ConvBlock(3, 32),
            ConvBlock(32, 64),
            ConvBlock(64, 128),
            ConvBlock(128, 256, pool=False),
            nn.AdaptiveAvgPool2d((1, 1)),
        )
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Dropout(0.35),
            nn.Linear(256, hidden_units),
            nn.SiLU(),
            nn.Dropout(0.25),
            nn.Linear(hidden_units, class_count),
        )

    def forward(self, inputs: torch.Tensor) -> torch.Tensor:
        features = self.features(inputs)
        return self.classifier(features)


def build_model(config: DemoConfig, class_count: int) -> tuple[nn.Module, List[float] | None, List[float] | None, str]:
    if resnet18 is not None and ResNet18_Weights is not None and config.image_size >= 64:
        try:
            weights = ResNet18_Weights.DEFAULT
            model = resnet18(weights=weights)
            for parameter in model.parameters():
                parameter.requires_grad = False
            for parameter in model.layer3.parameters():
                parameter.requires_grad = True
            for parameter in model.layer4.parameters():
                parameter.requires_grad = True
            in_features = model.fc.in_features
            model.fc = nn.Sequential(
                nn.Dropout(0.3),
                nn.Linear(in_features, config.hidden_units),
                nn.SiLU(),
                nn.Dropout(0.2),
                nn.Linear(config.hidden_units, class_count),
            )
            transforms = weights.transforms()
            return model, list(transforms.mean), list(transforms.std), "resnet18-transfer"
        except Exception:
            pass

    return RabbitDiseaseClassifier(config.hidden_units, class_count), None, None, "compact-cnn"


def compute_channel_stats(dataset: FolderImageDataset) -> tuple[List[float], List[float]]:
    mean = torch.zeros(3, dtype=torch.float64)
    std = torch.zeros(3, dtype=torch.float64)
    sample_count = 0

    for image_path, _ in dataset.samples:
        tensor = image_path_to_tensor(image_path, dataset.image_size)
        flattened = tensor.view(3, -1).to(dtype=torch.float64)
        mean += flattened.mean(dim=1)
        std += flattened.std(dim=1, unbiased=False)
        sample_count += 1

    if sample_count == 0:
        raise ValueError("Cannot compute channel statistics for an empty dataset")

    mean = mean / sample_count
    std = torch.clamp(std / sample_count, min=1e-6)
    return mean.tolist(), std.tolist()


def predict_logits(model: nn.Module, inputs: torch.Tensor, *, use_tta: bool) -> torch.Tensor:
    logits = [model(inputs)]
    if use_tta:
        logits.append(model(torch.flip(inputs, dims=[3])))
    return torch.stack(logits, dim=0).mean(dim=0)


def evaluate_loss_and_accuracy(
    model: nn.Module,
    dataloader: DataLoader,
    device: torch.device,
    criterion: nn.Module,
) -> tuple[float, float]:
    model.eval()
    running_loss = 0.0
    correct = 0
    total = 0

    with torch.no_grad():
        for inputs, labels in dataloader:
            inputs = inputs.to(device)
            labels = labels.to(device)
            outputs = predict_logits(model, inputs, use_tta=True)
            loss = criterion(outputs, labels)
            running_loss += loss.item() * labels.size(0)
            predictions = outputs.argmax(dim=1)
            total += labels.size(0)
            correct += (predictions == labels).sum().item()

    average_loss = running_loss / total if total else 0.0
    accuracy = correct / total if total else 0.0
    return average_loss, accuracy


def evaluate_test_set(
    model: nn.Module,
    dataloader: DataLoader,
    classes: Sequence[str],
    device: torch.device,
) -> tuple[float, Dict[str, float], Dict[str, Dict[str, int]]]:
    model.eval()
    per_class_correct = {category: 0 for category in classes}
    per_class_total = {category: 0 for category in classes}
    confusion_matrix = {
        expected: {predicted: 0 for predicted in classes}
        for expected in classes
    }
    total = 0
    correct = 0

    with torch.no_grad():
        for inputs, labels in dataloader:
            inputs = inputs.to(device)
            labels = labels.to(device)
            outputs = predict_logits(model, inputs, use_tta=True)
            predictions = outputs.argmax(dim=1)

            for label, prediction in zip(labels.tolist(), predictions.tolist()):
                expected = classes[label]
                predicted = classes[prediction]
                confusion_matrix[expected][predicted] += 1
                per_class_total[expected] += 1
                total += 1
                if expected == predicted:
                    per_class_correct[expected] += 1
                    correct += 1

    per_class_accuracy = {
        category: (per_class_correct[category] / per_class_total[category] if per_class_total[category] else 0.0)
        for category in classes
    }
    test_accuracy = correct / total if total else 0.0
    return test_accuracy, per_class_accuracy, confusion_matrix


def train_model(config: DemoConfig, classes: Sequence[str]) -> tuple[nn.Module, List[str], str, TrainingMetrics]:
    configure_runtime(config.seed)
    device = get_device()
    classes = list(classes)

    model, normalize_mean, normalize_std, model_recipe = build_model(config, len(classes))
    if normalize_mean is None or normalize_std is None:
        train_stats_dataset = FolderImageDataset(config.split_root("train"), classes, config.image_size)
        normalize_mean, normalize_std = compute_channel_stats(train_stats_dataset)
    train_dataset = FolderImageDataset(
        config.split_root("train"),
        classes,
        config.image_size,
        augment=True,
        normalize_mean=normalize_mean,
        normalize_std=normalize_std,
    )
    validation_dataset = FolderImageDataset(
        config.split_root("validation"),
        classes,
        config.image_size,
        normalize_mean=normalize_mean,
        normalize_std=normalize_std,
    )
    test_dataset = FolderImageDataset(
        config.split_root("test"),
        classes,
        config.image_size,
        normalize_mean=normalize_mean,
        normalize_std=normalize_std,
    )

    train_loader = DataLoader(train_dataset, batch_size=config.batch_size, shuffle=True)
    validation_loader = DataLoader(validation_dataset, batch_size=config.batch_size, shuffle=False)
    test_loader = DataLoader(test_dataset, batch_size=config.batch_size, shuffle=False)

    trainable_parameters = [parameter for parameter in model.parameters() if parameter.requires_grad]
    optimizer_learning_rate = min(config.learning_rate, 0.0003) if model_recipe == "resnet18-transfer" else config.learning_rate
    model = model.to(device)
    optimizer = torch.optim.AdamW(
        trainable_parameters,
        lr=optimizer_learning_rate,
        weight_decay=config.weight_decay,
    )
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
        optimizer,
        T_max=max(config.epochs, 1),
        eta_min=optimizer_learning_rate * 0.05,
    )
    criterion = nn.CrossEntropyLoss(label_smoothing=0.05)
    evaluation_criterion = nn.CrossEntropyLoss()

    best_epoch = 1
    best_state = copy.deepcopy(model.state_dict())
    best_validation_loss = float("inf")
    history: List[Dict[str, float]] = []
    training_started = time.perf_counter()
    cuda_available = torch.cuda.is_available()
    scaler = torch.amp.GradScaler("cuda", enabled=cuda_available)
    if cuda_available:
        torch.cuda.reset_peak_memory_stats(device)

    for epoch in range(1, config.epochs + 1):
        epoch_started = time.perf_counter()
        if cuda_available:
            torch.cuda.reset_peak_memory_stats(device)
        model.train()
        running_loss = 0.0
        total = 0
        correct = 0

        for inputs, labels in train_loader:
            inputs = inputs.to(device)
            labels = labels.to(device)
            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast(device_type=device.type, enabled=cuda_available):
                outputs = model(inputs)
                loss = criterion(outputs, labels)
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            scaler.step(optimizer)
            scaler.update()

            running_loss += loss.item() * labels.size(0)
            predictions = outputs.argmax(dim=1)
            total += labels.size(0)
            correct += (predictions == labels).sum().item()

        train_loss = running_loss / total if total else 0.0
        train_accuracy = correct / total if total else 0.0
        validation_loss, validation_accuracy = evaluate_loss_and_accuracy(
            model,
            validation_loader,
            device,
            evaluation_criterion,
        )
        scheduler.step()
        epoch_duration_seconds = time.perf_counter() - epoch_started
        epoch_gpu_peak_memory_allocated_mb = (
            torch.cuda.max_memory_allocated(device) / (1024 * 1024) if cuda_available else 0.0
        )
        epoch_gpu_peak_memory_reserved_mb = (
            torch.cuda.max_memory_reserved(device) / (1024 * 1024) if cuda_available else 0.0
        )
        history.append(
            {
                "epoch": float(epoch),
                "epoch_duration_seconds": epoch_duration_seconds,
                "epoch_train_samples_per_second": (total / epoch_duration_seconds) if epoch_duration_seconds else 0.0,
                "epoch_gpu_peak_memory_allocated_mb": epoch_gpu_peak_memory_allocated_mb,
                "epoch_gpu_peak_memory_reserved_mb": epoch_gpu_peak_memory_reserved_mb,
                "train_loss": train_loss,
                "train_accuracy": train_accuracy,
                "validation_loss": validation_loss,
                "validation_accuracy": validation_accuracy,
                "learning_rate": optimizer.param_groups[0]["lr"],
            }
        )

        if validation_loss < best_validation_loss:
            best_validation_loss = validation_loss
            best_epoch = epoch
            best_state = copy.deepcopy(model.state_dict())

    training_duration_seconds = time.perf_counter() - training_started
    model.load_state_dict(best_state)
    evaluation_train_dataset = FolderImageDataset(
        config.split_root("train"),
        classes,
        config.image_size,
        normalize_mean=normalize_mean,
        normalize_std=normalize_std,
    )
    evaluation_train_loader = DataLoader(evaluation_train_dataset, batch_size=config.batch_size, shuffle=False)
    final_train_loss, final_train_accuracy = evaluate_loss_and_accuracy(
        model,
        evaluation_train_loader,
        device,
        evaluation_criterion,
    )
    final_validation_loss, final_validation_accuracy = evaluate_loss_and_accuracy(
        model,
        validation_loader,
        device,
        evaluation_criterion,
    )
    test_accuracy, per_class_accuracy, confusion_matrix = evaluate_test_set(model, test_loader, classes, device)
    model_parameter_count = sum(parameter.numel() for parameter in model.parameters())
    train_samples_per_second = (len(train_dataset) * config.epochs) / training_duration_seconds if training_duration_seconds else 0.0
    runtime_metadata = collect_runtime_metadata()
    device_name = torch.cuda.get_device_name(0) if cuda_available else str(device)
    gpu_peak_memory_allocated_mb = max(
        (epoch_metrics["epoch_gpu_peak_memory_allocated_mb"] for epoch_metrics in history),
        default=0.0,
    )
    gpu_peak_memory_reserved_mb = max(
        (epoch_metrics["epoch_gpu_peak_memory_reserved_mb"] for epoch_metrics in history),
        default=0.0,
    )

    metrics = TrainingMetrics(
        best_epoch=best_epoch,
        train_loss=final_train_loss,
        validation_loss=final_validation_loss,
        train_accuracy=final_train_accuracy,
        validation_accuracy=final_validation_accuracy,
        test_accuracy=test_accuracy,
        per_class_accuracy=per_class_accuracy,
        confusion_matrix=confusion_matrix,
        training_duration_seconds=training_duration_seconds,
        train_sample_count=len(train_dataset),
        validation_sample_count=len(validation_dataset),
        test_sample_count=len(test_dataset),
        model_parameter_count=model_parameter_count,
        train_samples_per_second=train_samples_per_second,
        torch_version=torch.__version__,
        python_version=str(runtime_metadata["python_version"]),
        platform=str(runtime_metadata["platform"]),
        cpu_count=int(runtime_metadata["cpu_count"]),
        cuda_available=cuda_available,
        device_name=device_name,
        gpu_peak_memory_allocated_mb=gpu_peak_memory_allocated_mb,
        gpu_peak_memory_reserved_mb=gpu_peak_memory_reserved_mb,
        history=history,
    )
    return model, classes, str(device), metrics


def determine_production_readiness(metrics: TrainingMetrics, config: DemoConfig) -> tuple[bool, List[str]]:
    blockers: List[str] = []
    if metrics.validation_accuracy < config.min_validation_accuracy:
        blockers.append(
            f"validation_accuracy {metrics.validation_accuracy:.3f} is below the minimum {config.min_validation_accuracy:.3f}"
        )
    if metrics.test_accuracy < config.min_test_accuracy:
        blockers.append(f"test_accuracy {metrics.test_accuracy:.3f} is below the minimum {config.min_test_accuracy:.3f}")
    if any(score == 0.0 for score in metrics.per_class_accuracy.values()):
        blockers.append("at least one class has zero test accuracy")
    return len(blockers) == 0, blockers
