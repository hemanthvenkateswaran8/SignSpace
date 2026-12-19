"""Loads verified models described by ai_models/model_registry.json.

A checkpoint is only loaded when its validation record says
`smoke_test_passed: true`. That record is produced by
`ai_models/validate_checkpoint.py` and proves compatibility, not accuracy.
Accuracy must be evaluated separately with a held-out dataset.
"""

from __future__ import annotations

import importlib.util
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..core.config import Settings, get_settings
from ..core.logging import get_logger
from ..processing.landmarks import FEATURE_DIM
from ..schemas.common import ModelDescriptor, ServiceState
from .base import InferenceModel, TorchScriptSequenceModel, UnavailableModel

logger = get_logger(__name__)


@dataclass(slots=True)
class ModelBundle:
    language_identifier: InferenceModel
    recognizers: dict[str, InferenceModel]
    translator: Any
    language_descriptor: ModelDescriptor
    recognizer_descriptors: list[ModelDescriptor]
    translator_descriptor: ModelDescriptor

    def all_descriptors(self) -> list[ModelDescriptor]:
        return [self.language_descriptor, *self.recognizer_descriptors, self.translator_descriptor]


def _read_json(path: Path) -> dict | None:
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def _validation_state(project_root: Path, entry: dict) -> tuple[bool, str | None, dict | None]:
    validation_path = project_root / str(entry.get("validation", ""))
    data = _read_json(validation_path)
    if data is None:
        return False, "no compatibility validation record", None
    if data.get("smoke_test_passed") is True:
        return True, None, data
    reason = str(data.get("reason") or "compatibility smoke test did not pass")
    return False, reason, data


def _apply_quality(descriptor: ModelDescriptor, validation: dict | None) -> None:
    if validation and validation.get("accuracy_evaluated") is True:
        descriptor.quality_verified = True


def _descriptor(entry: dict, role: str) -> ModelDescriptor:
    return ModelDescriptor(
        id=str(entry.get("id", role)),
        language=entry.get("language"),
        role=role,
        status=ServiceState.UNAVAILABLE,
        architecture=str(entry.get("architecture", "unknown")),
        checkpoint=entry.get("checkpoint"),
        quality_verified=bool(entry.get("quality_verified", False)),
        vocabulary_size=int(entry.get("vocabulary_size", 0)),
    )


def _unavailable(descriptor: ModelDescriptor, reason: str) -> UnavailableModel:
    logger.info("Model %s unavailable: %s", descriptor.id, reason)
    return UnavailableModel(descriptor, reason)


def _load_torchscript(
    descriptor: ModelDescriptor,
    entry: dict,
    project_root: Path,
    reason: str | None,
) -> InferenceModel:
    if reason is not None:
        return _unavailable(descriptor, reason)
    checkpoint = project_root / str(entry.get("checkpoint", ""))
    labels_path = project_root / str(entry.get("labels", ""))
    if not checkpoint.is_file():
        return _unavailable(descriptor, "checkpoint file not found")
    if not labels_path.is_file():
        return _unavailable(descriptor, "labels.json not found")
    labels_data = _read_json(labels_path)
    if not labels_data or not isinstance(labels_data.get("labels"), list):
        return _unavailable(descriptor, "labels.json is missing a labels list")
    labels = [str(value) for value in labels_data["labels"]]
    if int(entry.get("feature_dim", FEATURE_DIM)) != FEATURE_DIM:
        return _unavailable(descriptor, "feature_dim does not match the landmark encoder")
    try:
        import torch  # type: ignore[import-not-found]
    except ImportError:
        return _unavailable(descriptor, "PyTorch is not installed")
    try:
        module = torch.jit.load(str(checkpoint), map_location="cpu")
        module.eval()
    except Exception as exc:
        return _unavailable(descriptor, f"torchscript load failed ({type(exc).__name__})")
    descriptor.status = ServiceState.AVAILABLE
    descriptor.reason = None
    descriptor.vocabulary_size = len(labels)
    logger.info("Loaded model %s (%d labels)", descriptor.id, len(labels))
    return TorchScriptSequenceModel(descriptor, module, labels)


def _load_python_translator(
    descriptor: ModelDescriptor,
    entry: dict,
    project_root: Path,
    reason: str | None,
) -> Any:
    if reason is not None:
        return _unavailable(descriptor, reason)
    module_path = project_root / str(entry.get("module", ""))
    if not module_path.is_file():
        return _unavailable(descriptor, "translator module not found")
    try:
        spec = importlib.util.spec_from_file_location(
            f"signspace_translator_{descriptor.id}", module_path
        )
        if spec is None or spec.loader is None:
            raise ImportError("Cannot create module spec")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        cls = getattr(module, str(entry.get("class_name", "Translator")))
        instance = cls(**dict(entry.get("kwargs", {})))
        if not callable(getattr(instance, "translate", None)):
            raise TypeError("Translator must implement translate(tokens, language)")
    except Exception as exc:
        return _unavailable(descriptor, f"translator load failed ({type(exc).__name__})")
    descriptor.status = ServiceState.AVAILABLE
    descriptor.reason = None
    logger.info("Loaded translator %s", descriptor.id)
    return instance


def load_models(settings: Settings | None = None) -> ModelBundle:
    settings = settings or get_settings()
    registry_path = Path(settings.model_registry_path)
    project_root = registry_path.parent.parent
    registry = _read_json(registry_path)
    if registry is None:
        logger.warning("Model registry missing or invalid at %s", registry_path)
        registry = {}

    lid_entry = dict(registry.get("language_identification") or {})
    lid_descriptor = _descriptor(lid_entry, "language_identification")
    ready, reason, validation = _validation_state(project_root, lid_entry)
    _apply_quality(lid_descriptor, validation)
    language_model = _load_torchscript(lid_descriptor, lid_entry, project_root, reason)

    recognizers: dict[str, InferenceModel] = {}
    recognizer_descriptors: list[ModelDescriptor] = []
    for entry in registry.get("recognizers") or []:
        entry = dict(entry)
        language = str(entry.get("language", "")).upper()
        descriptor = _descriptor(entry, "recognizer")
        descriptor.language = language if language in {"ASL", "ISL"} else None  # type: ignore[assignment]
        ready, reason, validation = _validation_state(project_root, entry)
        _apply_quality(descriptor, validation)
        recognizers[language] = _load_torchscript(descriptor, entry, project_root, reason)
        recognizer_descriptors.append(descriptor)
    for language in ("ASL", "ISL"):
        if language not in recognizers:
            descriptor = ModelDescriptor(
                id=f"missing_{language.lower()}",
                language=language,  # type: ignore[arg-type]
                role="recognizer",
                status=ServiceState.UNAVAILABLE,
                reason="no registry entry",
            )
            recognizers[language] = UnavailableModel(descriptor, descriptor.reason or "unavailable")
            recognizer_descriptors.append(descriptor)

    translator_entry = dict(registry.get("translator") or {})
    translator_descriptor = _descriptor(translator_entry, "translator")
    ready, reason, validation = _validation_state(project_root, translator_entry)
    _apply_quality(translator_descriptor, validation)
    translator = _load_python_translator(
        translator_descriptor, translator_entry, project_root, reason
    )

    return ModelBundle(
        language_identifier=language_model,
        recognizers=recognizers,
        translator=translator,
        language_descriptor=language_model.descriptor,
        recognizer_descriptors=recognizer_descriptors,
        translator_descriptor=translator_descriptor,
    )
