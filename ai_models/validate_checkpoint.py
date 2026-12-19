#!/usr/bin/env python3
"""Compatibility smoke test for a registry model entry.

This checks that a checkpoint can be loaded and called with SignSpace's input
contract. It does NOT measure recognition accuracy. Accuracy must be evaluated
separately with a held-out dataset (see documentation/EVALUATION.md).

Usage:
    python ai_models/validate_checkpoint.py --entry-id asl_recognizer_v1
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REGISTRY = ROOT / "ai_models" / "model_registry.json"
DEFAULT_WINDOW = 90


def read_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return data


def write_validation(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(record, handle, indent=2)
        handle.write("\n")


def load_python_module(path: Path, class_name: str, kwargs: dict) -> Any:
    spec = importlib.util.spec_from_file_location(f"signspace_model_{path.stem}", path)
    if spec is None or spec.loader is None:
        raise ImportError("Cannot create module spec")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    cls = getattr(module, class_name)
    return cls(**kwargs)


def smoke_test(entry: dict) -> dict:
    kind = str(entry.get("kind", ""))
    validation_path = ROOT / str(entry.get("validation", ""))
    if not validation_path:
        raise ValueError("Registry entry has no validation path")
    record: dict[str, Any] = {
        "smoke_test_passed": False,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "reason": "",
        "accuracy_evaluated": False,
        "metrics": {},
        "note": "Compatibility only; run a held-out accuracy evaluation separately",
    }
    try:
        if kind == "torchscript":
            import torch

            checkpoint = ROOT / str(entry.get("checkpoint", ""))
            labels_path = ROOT / str(entry.get("labels", ""))
            if not checkpoint.is_file():
                raise FileNotFoundError(f"Checkpoint missing: {checkpoint}")
            labels = read_json(labels_path).get("labels")
            if not isinstance(labels, list) or not labels:
                raise ValueError("labels.json must contain a non-empty labels list")
            feature_dim = int(entry.get("feature_dim", 0))
            if feature_dim <= 0:
                raise ValueError("Registry entry requires feature_dim")
            module = torch.jit.load(str(checkpoint), map_location="cpu")
            module.eval()
            sample = torch.rand(1, int(entry.get("window", DEFAULT_WINDOW)), feature_dim)
            with torch.no_grad():
                output = module(sample)
            if isinstance(output, tuple):
                output = output[0]
            if output.ndim not in (1, 2):
                raise ValueError("Model output must be 1D or 2D")
            classes = output.shape[-1]
            if classes != len(labels):
                raise ValueError(f"Output classes {classes} != labels {len(labels)}")
            if not bool(torch.isfinite(output).all()):
                raise ValueError("Model produced non-finite values")
            record["torch_version"] = torch.__version__
            record["classes"] = classes
        elif kind == "python":
            module_path = ROOT / str(entry.get("module", ""))
            if not module_path.is_file():
                raise FileNotFoundError(f"Translator module missing: {module_path}")
            translator = load_python_module(
                module_path,
                str(entry.get("class_name", "Translator")),
                dict(entry.get("kwargs", {})),
            )
            if not callable(getattr(translator, "translate", None)):
                raise TypeError("translate(tokens, language) is not callable")
            # Compatibility call only; the output is discarded, never displayed.
            translator.translate(["HELLO"], str(entry.get("language", "ASL")))
        else:
            raise ValueError(f"Unsupported model kind: {kind}")
        record["smoke_test_passed"] = True
        record["reason"] = "Loaded and executed with the SignSpace input contract"
    except Exception as exc:
        record["reason"] = f"{type(exc).__name__}: {exc}"
    write_validation(validation_path, record)
    return record


def find_entry(registry: dict, entry_id: str) -> dict | None:
    entries = [registry.get("language_identification"), registry.get("translator")]
    entries.extend(registry.get("recognizers") or [])
    for entry in entries:
        if isinstance(entry, dict) and entry.get("id") == entry_id:
            return entry
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry-id", required=True, help="id from model_registry.json")
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    args = parser.parse_args()

    registry = read_json(args.registry)
    entry = find_entry(registry, args.entry_id)
    if entry is None:
        print(f"error: unknown entry id {args.entry_id}", file=sys.stderr)
        return 2
    record = smoke_test(entry)
    print(json.dumps(record, indent=2))
    return 0 if record["smoke_test_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
