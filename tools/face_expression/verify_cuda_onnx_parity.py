#!/usr/bin/env python3
"""Verify PyTorch CUDA and ONNX Runtime CUDA inference parity."""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
import torch
from PIL import Image
from torchvision import transforms
from torchvision.models import mobilenet_v3_small, resnet18


LABELS = ("happy", "angry", "sad", "neutral")
INPUT_SIZE = 224
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", required=True, type=Path)
    parser.add_argument("--onnx", required=True, type=Path)
    parser.add_argument("--image", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--warmup", type=int, default=20)
    parser.add_argument("--runs", type=int, default=100)
    return parser.parse_args()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def preprocess(path: Path) -> torch.Tensor:
    transform = transforms.Compose(
        [
            transforms.Resize((INPUT_SIZE, INPUT_SIZE)),
            transforms.ToTensor(),
            transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
        ]
    )
    with Image.open(path) as image:
        return transform(image.convert("RGB")).unsqueeze(0)


def load_model(checkpoint: Path, device: torch.device) -> tuple[torch.nn.Module, str]:
    payload = torch.load(checkpoint, map_location=device, weights_only=True)
    labels = tuple(payload.get("labels", ()))
    if labels != LABELS:
        raise RuntimeError(f"unexpected checkpoint labels: {labels}")
    architecture = payload.get("architecture", "mobilenet_v3_small")
    if architecture == "mobilenet_v3_small":
        model = mobilenet_v3_small(weights=None)
        model.classifier[3] = torch.nn.Linear(
            model.classifier[3].in_features, len(LABELS)
        )
    elif architecture == "resnet18":
        model = resnet18(weights=None)
        model.fc = torch.nn.Linear(model.fc.in_features, len(LABELS))
    else:
        raise RuntimeError(f"unsupported checkpoint architecture: {architecture}")
    model.load_state_dict(payload["model"])
    return model.to(device).eval(), architecture


def timing(values: list[float]) -> dict:
    array = np.asarray(values, dtype=np.float64)
    return {
        "median_ms": round(float(np.median(array)), 6),
        "p95_ms": round(float(np.percentile(array, 95)), 6),
        "min_ms": round(float(np.min(array)), 6),
        "max_ms": round(float(np.max(array)), 6),
    }


def main() -> int:
    args = arguments()
    if args.warmup < 1 or args.runs < 1:
        raise ValueError("warmup and runs must be positive")
    if not torch.cuda.is_available():
        raise RuntimeError("PyTorch CUDA is unavailable")
    if "CUDAExecutionProvider" not in ort.get_available_providers():
        raise RuntimeError("ONNX Runtime CUDAExecutionProvider is unavailable")
    ort.preload_dlls(directory="")

    device = torch.device("cuda:0")
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    tensor_cpu = preprocess(args.image)
    tensor_cuda = tensor_cpu.to(device)
    model, architecture = load_model(args.checkpoint, device)
    session = ort.InferenceSession(
        str(args.onnx),
        providers=[
            ("CUDAExecutionProvider", {"use_tf32": "0"}),
            "CPUExecutionProvider",
        ],
    )
    active_providers = session.get_providers()
    if not active_providers or active_providers[0] != "CUDAExecutionProvider":
        raise RuntimeError(f"CUDA provider is not active: {active_providers}")

    input_name = session.get_inputs()[0].name
    input_numpy = tensor_cpu.numpy()
    with torch.inference_mode():
        for _ in range(args.warmup):
            model(tensor_cuda)
        torch.cuda.synchronize()
        torch_times = []
        for _ in range(args.runs):
            start = time.perf_counter_ns()
            torch_logits = model(tensor_cuda)
            torch.cuda.synchronize()
            torch_times.append((time.perf_counter_ns() - start) / 1e6)
    for _ in range(args.warmup):
        ort_logits = session.run(None, {input_name: input_numpy})[0]
    ort_times = []
    for _ in range(args.runs):
        start = time.perf_counter_ns()
        ort_logits = session.run(None, {input_name: input_numpy})[0]
        ort_times.append((time.perf_counter_ns() - start) / 1e6)

    torch_array = torch_logits.detach().cpu().numpy()
    difference = np.abs(torch_array - ort_logits)
    torch_prediction = int(np.argmax(torch_array, axis=1)[0])
    ort_prediction = int(np.argmax(ort_logits, axis=1)[0])
    payload = {
        "schema_version": 1,
        "scope": "expression_cuda_onnx_parity",
        "architecture": architecture,
        "device": torch.cuda.get_device_name(0),
        "torch": torch.__version__,
        "onnxruntime": ort.__version__,
        "available_providers": ort.get_available_providers(),
        "active_providers": active_providers,
        "warmup_runs": args.warmup,
        "measured_runs": args.runs,
        "input": {
            "sha256": file_sha256(args.image),
            "shape": list(input_numpy.shape),
        },
        "artifacts": {
            "checkpoint_sha256": file_sha256(args.checkpoint),
            "onnx_sha256": file_sha256(args.onnx),
        },
        "predictions": {
            "pytorch_cuda": LABELS[torch_prediction],
            "onnxruntime_cuda": LABELS[ort_prediction],
            "identical": torch_prediction == ort_prediction,
        },
        "numerical_parity": {
            "max_absolute_error": float(difference.max()),
            "mean_absolute_error": float(difference.mean()),
            "passes_atol_1e-4": bool(np.allclose(torch_array, ort_logits, rtol=1e-4, atol=1e-4)),
        },
        "timing": {
            "pytorch_cuda": timing(torch_times),
            "onnxruntime_cuda": timing(ort_times),
            "boundary": "Single-image model inference only; file decoding and preprocessing are excluded.",
        },
    }
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    args.evidence.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
