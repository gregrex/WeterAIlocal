from __future__ import annotations

import hmac
import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List

import torch


SUPPORTED_MANIFEST_VERSION = 1
SUPPORTED_SIGNATURE_ALGORITHM = "hmac-sha256"
MANIFEST_SIGNING_KEY_ENV = "WETERAI_MANIFEST_SIGNING_KEY"


@dataclass(slots=True)
class ModelManifest:
    manifest_version: int
    classes: List[str]
    image_size: int
    artifact_path: Path
    artifact_sha256: str
    artifact_size_bytes: int
    export_format: str
    model_version: str
    dataset_version: str
    release_id: str
    signature_algorithm: str | None
    manifest_signature: str | None
    prediction_confidence_threshold: float
    production_ready: bool
    production_blockers: List[str]


def compute_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _build_signed_manifest_view(manifest_payload: Dict[str, object]) -> Dict[str, object]:
    return {
        "manifest_version": manifest_payload["manifest_version"],
        "classes": manifest_payload["classes"],
        "image_size": manifest_payload["image_size"],
        "artifact_path": manifest_payload["artifact_path"],
        "artifact_sha256": manifest_payload["artifact_sha256"],
        "artifact_size_bytes": manifest_payload["artifact_size_bytes"],
        "export_format": manifest_payload["export_format"],
        "model_version": manifest_payload["model_version"],
        "dataset_version": manifest_payload["dataset_version"],
        "release_id": manifest_payload["release_id"],
        "prediction_confidence_threshold": manifest_payload["prediction_confidence_threshold"],
        "production_ready": manifest_payload["production_ready"],
        "production_blockers": manifest_payload["production_blockers"],
    }


def _serialize_signed_manifest_view(manifest_payload: Dict[str, object]) -> bytes:
    return json.dumps(
        _build_signed_manifest_view(manifest_payload),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")


def compute_manifest_signature(manifest_payload: Dict[str, object], signing_key: str) -> str:
    return hmac.new(
        signing_key.encode("utf-8"),
        _serialize_signed_manifest_view(manifest_payload),
        hashlib.sha256,
    ).hexdigest()


def get_manifest_signing_key() -> str | None:
    signing_key = os.environ.get(MANIFEST_SIGNING_KEY_ENV)
    if signing_key is None:
        return None
    signing_key = signing_key.strip()
    return signing_key or None


def build_manifest_payload(
    project_root: Path,
    export_path: Path,
    classes: List[str],
    image_size: int,
    export_format: str,
    model_version: str,
    dataset_version: str,
    release_id: str,
    prediction_confidence_threshold: float,
    production_ready: bool,
    production_blockers: List[str],
) -> Dict[str, object]:
    manifest_payload: Dict[str, object] = {
        "manifest_version": SUPPORTED_MANIFEST_VERSION,
        "classes": classes,
        "image_size": image_size,
        "artifact_path": export_path.relative_to(project_root).as_posix(),
        "artifact_sha256": compute_sha256(export_path),
        "artifact_size_bytes": export_path.stat().st_size,
        "export_format": export_format,
        "model_version": model_version,
        "dataset_version": dataset_version,
        "release_id": release_id,
        "prediction_confidence_threshold": prediction_confidence_threshold,
        "production_ready": production_ready,
        "production_blockers": production_blockers,
    }
    signing_key = get_manifest_signing_key()
    if signing_key is not None:
        manifest_payload["signature_algorithm"] = SUPPORTED_SIGNATURE_ALGORITHM
        manifest_payload["manifest_signature"] = compute_manifest_signature(manifest_payload, signing_key)
    return manifest_payload


def validate_manifest(raw_manifest: Dict[str, Any], output_root: Path) -> ModelManifest:
    manifest_version = raw_manifest.get("manifest_version")
    if not isinstance(manifest_version, int) or manifest_version != SUPPORTED_MANIFEST_VERSION:
        raise ValueError(
            f"Manifest field 'manifest_version' must be the supported integer value {SUPPORTED_MANIFEST_VERSION}."
        )

    classes = raw_manifest.get("classes")
    if not isinstance(classes, list) or not classes:
        raise ValueError("Manifest field 'classes' must be a non-empty list.")
    if any(not isinstance(item, str) or not item.strip() for item in classes):
        raise ValueError("Manifest field 'classes' must contain only non-empty strings.")
    if len(set(classes)) != len(classes):
        raise ValueError("Manifest field 'classes' must not contain duplicates.")

    image_size = raw_manifest.get("image_size")
    if not isinstance(image_size, int) or image_size <= 0:
        raise ValueError("Manifest field 'image_size' must be a positive integer.")

    export_format = raw_manifest.get("export_format")
    if export_format not in {"torchscript", "onnx"}:
        raise ValueError("Manifest field 'export_format' must be 'torchscript' or 'onnx'.")

    for field_name in ("model_version", "dataset_version", "release_id"):
        field_value = raw_manifest.get(field_name)
        if not isinstance(field_value, str) or not field_value.strip():
            raise ValueError(f"Manifest field '{field_name}' must be a non-empty string.")

    signature_algorithm = raw_manifest.get("signature_algorithm")
    manifest_signature = raw_manifest.get("manifest_signature")
    if signature_algorithm is None and manifest_signature is None:
        if get_manifest_signing_key() is not None:
            raise ValueError(
                "Manifest signature is required when 'WETERAI_MANIFEST_SIGNING_KEY' is configured."
            )
        if raw_manifest.get("production_ready") is True:
            raise ValueError("A production-ready manifest must include a verifiable signature.")
        normalized_signature_algorithm = None
        normalized_manifest_signature = None
    else:
        if signature_algorithm != SUPPORTED_SIGNATURE_ALGORITHM:
            raise ValueError(
                f"Manifest field 'signature_algorithm' must be '{SUPPORTED_SIGNATURE_ALGORITHM}' when signature is present."
            )
        if not isinstance(manifest_signature, str) or len(manifest_signature) != 64:
            raise ValueError("Manifest field 'manifest_signature' must be a 64-character SHA-256 hex string.")
        if any(character not in "0123456789abcdef" for character in manifest_signature.lower()):
            raise ValueError("Manifest field 'manifest_signature' must be a lowercase or uppercase hex string.")
        signing_key = get_manifest_signing_key()
        if signing_key is None:
            raise RuntimeError(
                f"Signed manifests require the environment variable '{MANIFEST_SIGNING_KEY_ENV}' during verification."
            )
        expected_signature = compute_manifest_signature(raw_manifest, signing_key)
        if not hmac.compare_digest(expected_signature, manifest_signature.lower()):
            raise ValueError("Manifest signature does not match the exported manifest content.")
        normalized_signature_algorithm = SUPPORTED_SIGNATURE_ALGORITHM
        normalized_manifest_signature = manifest_signature.lower()

    threshold = raw_manifest.get("prediction_confidence_threshold")
    if not isinstance(threshold, (int, float)) or not 0 <= float(threshold) <= 1:
        raise ValueError("Manifest field 'prediction_confidence_threshold' must be between 0 and 1.")

    production_ready = raw_manifest.get("production_ready")
    if not isinstance(production_ready, bool):
        raise ValueError("Manifest field 'production_ready' must be a boolean.")

    production_blockers = raw_manifest.get("production_blockers")
    if not isinstance(production_blockers, list) or any(not isinstance(item, str) for item in production_blockers):
        raise ValueError("Manifest field 'production_blockers' must be a list of strings.")

    artifact_path_value = raw_manifest.get("artifact_path")
    if not isinstance(artifact_path_value, str) or not artifact_path_value.strip():
        raise ValueError("Manifest field 'artifact_path' must be a non-empty string.")

    artifact_sha256 = raw_manifest.get("artifact_sha256")
    if not isinstance(artifact_sha256, str) or len(artifact_sha256) != 64:
        raise ValueError("Manifest field 'artifact_sha256' must be a 64-character SHA-256 hex string.")
    if any(character not in "0123456789abcdef" for character in artifact_sha256.lower()):
        raise ValueError("Manifest field 'artifact_sha256' must be a lowercase or uppercase hex string.")

    artifact_size_bytes = raw_manifest.get("artifact_size_bytes")
    if not isinstance(artifact_size_bytes, int) or artifact_size_bytes <= 0:
        raise ValueError("Manifest field 'artifact_size_bytes' must be a positive integer.")

    artifact_relative_path = Path(artifact_path_value.replace("\\", "/"))
    if artifact_relative_path.is_absolute():
        raise ValueError("Manifest field 'artifact_path' must be relative.")
    if ".." in artifact_relative_path.parts:
        raise ValueError("Manifest field 'artifact_path' must not escape the project root.")

    resolved_output_root = Path(output_root).resolve()
    project_root = resolved_output_root.parent
    artifact_path = (project_root / artifact_relative_path).resolve()
    if not artifact_path.is_relative_to(resolved_output_root):
        raise ValueError("Manifest artifact must stay inside the output directory.")

    expected_suffix = ".onnx" if export_format == "onnx" else ".pt"
    if artifact_path.suffix.lower() != expected_suffix:
        raise ValueError("Manifest artifact extension does not match the declared export format.")
    if not artifact_path.is_file():
        raise FileNotFoundError(f"Model artifact not found: {artifact_path}")
    if compute_sha256(artifact_path) != artifact_sha256.lower():
        raise ValueError("Manifest artifact checksum does not match the exported model file.")
    if artifact_path.stat().st_size != artifact_size_bytes:
        raise ValueError("Manifest artifact size does not match the exported model file.")

    return ModelManifest(
        manifest_version=manifest_version,
        classes=[item.strip() for item in classes],
        image_size=image_size,
        artifact_path=artifact_path,
        artifact_sha256=artifact_sha256.lower(),
        artifact_size_bytes=artifact_size_bytes,
        export_format=export_format,
        model_version=str(raw_manifest["model_version"]).strip(),
        dataset_version=str(raw_manifest["dataset_version"]).strip(),
        release_id=str(raw_manifest["release_id"]).strip(),
        signature_algorithm=normalized_signature_algorithm,
        manifest_signature=normalized_manifest_signature,
        prediction_confidence_threshold=float(threshold),
        production_ready=production_ready,
        production_blockers=production_blockers,
    )


def load_manifest(output_root: Path) -> ModelManifest:
    manifest_path = Path(output_root) / "model_manifest.json"
    raw_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(raw_manifest, dict):
        raise ValueError("Manifest root must be a JSON object.")
    return validate_manifest(raw_manifest, Path(output_root))


def load_exported_model(output_root: Path) -> tuple[object, ModelManifest]:
    manifest = load_manifest(output_root)
    if manifest.export_format == "onnx":
        try:
            import onnxruntime
        except ModuleNotFoundError as error:
            raise RuntimeError("ONNX model inference requires the optional dependency 'onnxruntime'.") from error

        session = onnxruntime.InferenceSession(str(manifest.artifact_path), providers=["CPUExecutionProvider"])
        return session, manifest

    model = torch.jit.load(str(manifest.artifact_path), map_location="cpu")
    model.eval()
    return model, manifest


def predict_image(
    output_root: Path,
    image_path: Path,
    image_path_to_tensor: Callable[[Path, int], torch.Tensor],
    confidence_threshold: float | None = None,
) -> Dict[str, object]:
    model, manifest = load_exported_model(output_root)
    image_path = Path(image_path).resolve()
    if not image_path.is_file():
        raise FileNotFoundError(f"Image not found: {image_path}")

    threshold = manifest.prediction_confidence_threshold if confidence_threshold is None else confidence_threshold
    if not 0 <= threshold <= 1:
        raise ValueError("confidence_threshold must be between 0 and 1")

    tensor = image_path_to_tensor(image_path, manifest.image_size)
    batched_tensor = tensor.unsqueeze(0)
    flipped_tensor = torch.flip(batched_tensor, dims=[3])

    if manifest.export_format == "onnx":
        session = model
        input_name = session.get_inputs()[0].name
        inference_batch = torch.cat([batched_tensor, flipped_tensor], dim=0)
        logits = torch.from_numpy(session.run(None, {input_name: inference_batch.numpy()})[0]).mean(dim=0, keepdim=True)
    else:
        with torch.no_grad():
            logits = model(torch.cat([batched_tensor, flipped_tensor], dim=0)).mean(dim=0, keepdim=True)

    probabilities = torch.softmax(logits, dim=1).squeeze(0)
    best_index = int(torch.argmax(probabilities).item())
    confidence = float(probabilities[best_index].item())
    predicted_label = manifest.classes[best_index] if confidence >= threshold else "unknown"
    return {
        "image_path": str(image_path),
        "predicted_label": predicted_label,
        "raw_predicted_label": manifest.classes[best_index],
        "confidence": confidence,
        "threshold": threshold,
        "production_ready_model": manifest.production_ready,
    }
