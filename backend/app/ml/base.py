"""Inference model interfaces.

Every model must be verified before use. When a checkpoint is missing or has
not passed the compatibility smoke test, an UnavailableModel is substituted and
all predict calls raise ModelUnavailableError. No fallback or demo output exists.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from ..core.errors import ModelUnavailableError
from ..schemas.common import ModelDescriptor, ServiceState


@dataclass(slots=True)
class Prediction:
    label: str
    confidence: float


class InferenceModel(ABC):
    def __init__(self, descriptor: ModelDescriptor) -> None:
        self.descriptor = descriptor

    @property
    def available(self) -> bool:
        return self.descriptor.status == ServiceState.AVAILABLE

    @abstractmethod
    def predict(self, features: list[list[float]]) -> list[Prediction]:
        """Return ranked predictions for a temporal feature window."""


class UnavailableModel(InferenceModel):
    def __init__(self, descriptor: ModelDescriptor, reason: str) -> None:
        descriptor.status = ServiceState.UNAVAILABLE
        descriptor.reason = reason
        super().__init__(descriptor)

    def predict(self, features: list[list[float]]) -> list[Prediction]:
        raise ModelUnavailableError(
            f"{self.descriptor.role} model unavailable: {self.descriptor.reason}"
        )


class TorchScriptSequenceModel(InferenceModel):
    """Loads a TorchScript module saved with torch.jit.save.

    Required module interface:
        forward(features: Tensor[1, T, F]) -> Tensor[1, C]
    Labels are provided in a sibling labels.json file, in class-index order.
    """

    def __init__(self, descriptor: ModelDescriptor, module, labels: list[str]) -> None:
        super().__init__(descriptor)
        self._module = module
        self._labels = labels

    def predict(self, features: list[list[float]]) -> list[Prediction]:
        if not features:
            raise ModelUnavailableError("Empty feature window")
        try:
            import torch  # type: ignore[import-not-found]
        except ImportError as exc:
            raise ModelUnavailableError("PyTorch is not installed") from exc
        try:
            tensor = torch.tensor(features, dtype=torch.float32).unsqueeze(0)
            with torch.no_grad():
                output = self._module(tensor)
            if isinstance(output, tuple):
                output = output[0]
            if output.ndim == 2:
                scores = torch.softmax(output[0], dim=-1)
            elif output.ndim == 1:
                scores = torch.softmax(output, dim=-1)
            else:
                raise ValueError("Unexpected model output shape")
            if scores.numel() != len(self._labels):
                raise ValueError("Model output size does not match labels.json")
            count = min(3, scores.numel())
            values, indices = torch.topk(scores, count)
            return [
                Prediction(label=self._labels[int(i)], confidence=float(v))
                for v, i in zip(values, indices)
            ]
        except Exception as exc:
            raise ModelUnavailableError(
                f"Inference failed for {self.descriptor.id} ({type(exc).__name__})"
            ) from exc
