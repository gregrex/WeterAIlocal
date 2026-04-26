from __future__ import annotations

import copy
import time
from typing import TYPE_CHECKING, Dict, List, Sequence

import torch
from torch import nn
from torch.utils.data import DataLoader

from .contracts import TrainingMetrics, collect_runtime_metadata
from .data_prep import FolderImageDataset

if TYPE_CHECKING:
    from .contracts import DemoConfig


def get_device() -> torch.device:
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def build_model(config: DemoConfig, class_count: int) -> nn.Module:
    return nn.Sequential(
        nn.Conv2d(3, 16, kernel_size=3, padding=1),
        nn.ReLU(),
        nn.MaxPool2d(2),
        nn.Conv2d(16, 32, kernel_size=3, padding=1),
        nn.ReLU(),
        nn.MaxPool2d(2),
        nn.Conv2d(32, 64, kernel_size=3, padding=1),
        nn.ReLU(),
        nn.AdaptiveAvgPool2d((1, 1)),
        nn.Flatten(),
        nn.Linear(64, config.hidden_units),
        nn.ReLU(),
        nn.Dropout(0.25),
        nn.Linear(config.hidden_units, class_count),
    )


def evaluate_loss_and_accuracy(model: nn.Module, dataloader: DataLoader, device: torch.device) -> tuple[float, float]:
    criterion = nn.CrossEntropyLoss()
    model.eval()
    running_loss = 0.0
    correct = 0
    total = 0

    with torch.no_grad():
        for inputs, labels in dataloader:
            inputs = inputs.to(device)
            labels = labels.to(device)
            outputs = model(inputs)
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
            outputs = model(inputs)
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
    device = get_device()
    classes = list(classes)

    train_dataset = FolderImageDataset(config.split_root("train"), classes, config.image_size)
    validation_dataset = FolderImageDataset(config.split_root("validation"), classes, config.image_size)
    test_dataset = FolderImageDataset(config.split_root("test"), classes, config.image_size)

    train_loader = DataLoader(train_dataset, batch_size=config.batch_size, shuffle=True)
    validation_loader = DataLoader(validation_dataset, batch_size=config.batch_size, shuffle=False)
    test_loader = DataLoader(test_dataset, batch_size=config.batch_size, shuffle=False)

    model = build_model(config, len(classes)).to(device)
    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=config.learning_rate,
        weight_decay=config.weight_decay,
    )
    criterion = nn.CrossEntropyLoss()

    best_epoch = 1
    best_state = copy.deepcopy(model.state_dict())
    best_validation_loss = float("inf")
    history: List[Dict[str, float]] = []
    training_started = time.perf_counter()
    cuda_available = torch.cuda.is_available()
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
            optimizer.zero_grad()
            outputs = model(inputs)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()

            running_loss += loss.item() * labels.size(0)
            predictions = outputs.argmax(dim=1)
            total += labels.size(0)
            correct += (predictions == labels).sum().item()

        train_loss = running_loss / total if total else 0.0
        train_accuracy = correct / total if total else 0.0
        validation_loss, validation_accuracy = evaluate_loss_and_accuracy(model, validation_loader, device)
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
            }
        )

        if validation_loss < best_validation_loss:
            best_validation_loss = validation_loss
            best_epoch = epoch
            best_state = copy.deepcopy(model.state_dict())

    training_duration_seconds = time.perf_counter() - training_started
    model.load_state_dict(best_state)
    final_train_loss, final_train_accuracy = evaluate_loss_and_accuracy(model, train_loader, device)
    final_validation_loss, final_validation_accuracy = evaluate_loss_and_accuracy(model, validation_loader, device)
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
