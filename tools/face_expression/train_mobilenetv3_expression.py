#!/usr/bin/env python3
"""Train and export the four-class MobileNetV3 Small expression baseline."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import time
from collections import Counter
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms
from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small


LABELS = ("happy", "angry", "sad", "neutral")
LABEL_TO_INDEX = {label: index for index, label in enumerate(LABELS)}
INPUT_SIZE = 224
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=20260823)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--head-epochs", type=int, default=8)
    parser.add_argument("--finetune-epochs", type=int, default=20)
    parser.add_argument("--patience", type=int, default=6)
    parser.add_argument("--num-workers", type=int, default=0)
    parser.add_argument("--run-test", action="store_true")
    return parser.parse_args()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    torch.use_deterministic_algorithms(True, warn_only=True)


def make_transform(training: bool):
    if training:
        return transforms.Compose(
            [
                transforms.Resize((INPUT_SIZE, INPUT_SIZE)),
                transforms.RandomHorizontalFlip(),
                transforms.ColorJitter(brightness=0.08, contrast=0.08),
                transforms.ToTensor(),
                transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
            ]
        )
    return transforms.Compose(
        [
            transforms.Resize((INPUT_SIZE, INPUT_SIZE)),
            transforms.ToTensor(),
            transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
        ]
    )


class ManifestDataset(Dataset):
    def __init__(self, root: Path, split: str, training: bool):
        self.root = root
        with (root / "manifest.csv").open(encoding="utf-8", newline="") as stream:
            self.rows = [row for row in csv.DictReader(stream) if row["split"] == split]
        if not self.rows:
            raise RuntimeError(f"no samples for split {split}")
        self.transform = make_transform(training)

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, index: int):
        row = self.rows[index]
        with Image.open(self.root / row["prepared"]) as image:
            tensor = self.transform(image.convert("RGB"))
        return tensor, LABEL_TO_INDEX[row["label"]]


def confusion_metrics(expected: list[int], predicted: list[int]) -> dict:
    count = len(LABELS)
    matrix = [[0 for _ in range(count)] for _ in range(count)]
    for target, output in zip(expected, predicted):
        matrix[target][output] += 1
    per_class = {}
    f1_values = []
    for index, label in enumerate(LABELS):
        true_positive = matrix[index][index]
        false_negative = sum(matrix[index]) - true_positive
        false_positive = sum(row[index] for row in matrix) - true_positive
        precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0.0
        recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        f1_values.append(f1)
        per_class[label] = {
            "precision": round(precision, 6),
            "recall": round(recall, 6),
            "f1": round(f1, 6),
            "support": sum(matrix[index]),
        }
    correct = sum(matrix[index][index] for index in range(count))
    return {
        "accuracy": round(correct / len(expected), 6),
        "macro_f1": round(sum(f1_values) / count, 6),
        "confusion": matrix,
        "per_class": per_class,
    }


def make_loaders(args: argparse.Namespace):
    generator = torch.Generator().manual_seed(args.seed)
    loaders = {}
    for split in ("train", "val", "test"):
        dataset = ManifestDataset(args.dataset, split, training=split == "train")
        loaders[split] = DataLoader(
            dataset,
            batch_size=args.batch_size,
            shuffle=split == "train",
            num_workers=args.num_workers,
            pin_memory=True,
            generator=generator,
        )
    return loaders


def make_model() -> nn.Module:
    model = mobilenet_v3_small(weights=MobileNet_V3_Small_Weights.IMAGENET1K_V1)
    model.classifier[3] = nn.Linear(model.classifier[3].in_features, len(LABELS))
    return model


def evaluate(model: nn.Module, loader: DataLoader, device: torch.device) -> tuple[float, dict]:
    model.eval()
    loss_function = nn.CrossEntropyLoss()
    losses = []
    expected = []
    predicted = []
    with torch.inference_mode():
        for images, labels in loader:
            images = images.to(device, non_blocking=True)
            labels = labels.to(device, non_blocking=True)
            logits = model(images)
            losses.append(float(loss_function(logits, labels).item()))
            expected.extend(labels.cpu().tolist())
            predicted.extend(logits.argmax(dim=1).cpu().tolist())
    return sum(losses) / len(losses), confusion_metrics(expected, predicted)


def train_stage(
    name: str,
    model: nn.Module,
    loaders: dict[str, DataLoader],
    device: torch.device,
    epochs: int,
    patience: int,
    learning_rate: float,
    output: Path,
    frozen_features: bool,
) -> tuple[dict, list[dict]]:
    parameters = [parameter for parameter in model.parameters() if parameter.requires_grad]
    optimizer = torch.optim.AdamW(parameters, lr=learning_rate, weight_decay=1e-4)
    loss_function = nn.CrossEntropyLoss()
    best = {"macro_f1": -1.0, "epoch": 0}
    history = []
    stale = 0
    checkpoint = output / f"best_{name}.pt"
    for epoch in range(1, epochs + 1):
        model.train()
        if frozen_features:
            model.features.eval()
        losses = []
        for images, labels in loaders["train"]:
            images = images.to(device, non_blocking=True)
            labels = labels.to(device, non_blocking=True)
            optimizer.zero_grad(set_to_none=True)
            loss = loss_function(model(images), labels)
            loss.backward()
            optimizer.step()
            losses.append(float(loss.item()))
        validation_loss, metrics = evaluate(model, loaders["val"], device)
        record = {
            "stage": name,
            "epoch": epoch,
            "train_loss": round(sum(losses) / len(losses), 6),
            "val_loss": round(validation_loss, 6),
            **metrics,
        }
        history.append(record)
        print(json.dumps(record, ensure_ascii=False), flush=True)
        if metrics["macro_f1"] > best["macro_f1"]:
            best = {"macro_f1": metrics["macro_f1"], "epoch": epoch, "stage": name}
            torch.save({"model": model.state_dict(), "labels": LABELS, "best": best}, checkpoint)
            stale = 0
        else:
            stale += 1
            if stale >= patience:
                break
    model.load_state_dict(torch.load(checkpoint, map_location=device, weights_only=True)["model"])
    return best, history


def export_onnx(model: nn.Module, destination: Path) -> None:
    model = model.to("cpu").eval()
    sample = torch.zeros(1, 3, INPUT_SIZE, INPUT_SIZE)
    torch.onnx.export(
        model,
        sample,
        destination,
        input_names=["face_rgb"],
        output_names=["expression_logits"],
        opset_version=13,
        dynamo=False,
    )


def main() -> int:
    args = arguments()
    seed_everything(args.seed)
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is required for this recorded training run")
    args.output.mkdir(parents=True, exist_ok=True)
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    device = torch.device("cuda:0")
    loaders = make_loaders(args)
    model = make_model().to(device)
    parameter_count = sum(parameter.numel() for parameter in model.parameters())

    for parameter in model.features.parameters():
        parameter.requires_grad = False
    start = time.perf_counter()
    head_best, head_history = train_stage(
        "head",
        model,
        loaders,
        device,
        args.head_epochs,
        args.patience,
        1e-3,
        args.output,
        True,
    )

    for parameter in model.features.parameters():
        parameter.requires_grad = True
    fine_best, fine_history = train_stage(
        "finetune",
        model,
        loaders,
        device,
        args.finetune_epochs,
        args.patience,
        3e-5,
        args.output,
        False,
    )
    if fine_best["macro_f1"] >= head_best["macro_f1"]:
        overall_best = fine_best
        selected_checkpoint = args.output / "best_finetune.pt"
    else:
        overall_best = head_best
        selected_checkpoint = args.output / "best_head.pt"
    selected = torch.load(selected_checkpoint, map_location=device, weights_only=True)
    model.load_state_dict(selected["model"])
    checkpoint_path = args.output / "best.pt"
    torch.save(selected, checkpoint_path)
    if args.run_test:
        test_loss, test_metrics = evaluate(model, loaders["test"], device)
    else:
        test_loss, test_metrics = None, None
    onnx_path = args.output / "expression_mobilenetv3_small.onnx"
    export_onnx(model, onnx_path)
    evidence = {
        "schema_version": 1,
        "scope": "four_class_mobilenetv3_small_training",
        "labels": list(LABELS),
        "seed": args.seed,
        "device": torch.cuda.get_device_name(0),
        "torch": torch.__version__,
        "torchvision": __import__("torchvision").__version__,
        "cuda": torch.version.cuda,
        "cudnn": torch.backends.cudnn.version(),
        "parameter_count": parameter_count,
        "input_size": [1, 3, INPUT_SIZE, INPUT_SIZE],
        "dataset_counts": {
            split: len(loader.dataset) for split, loader in loaders.items()
        },
        "dataset_manifest_sha256": file_sha256(args.dataset / "manifest.csv"),
        "head_best": head_best,
        "finetune_best": fine_best,
        "overall_best": overall_best,
        "history": head_history + fine_history,
        "test_loss": round(test_loss, 6) if test_loss is not None else None,
        "test": test_metrics,
        "test_split_opened": args.run_test,
        "elapsed_seconds": round(time.perf_counter() - start, 3),
        "artifacts": {
            "checkpoint_sha256": file_sha256(checkpoint_path),
            "onnx_sha256": file_sha256(onnx_path),
            "onnx_bytes": onnx_path.stat().st_size,
        },
    }
    args.evidence.write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(evidence, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
