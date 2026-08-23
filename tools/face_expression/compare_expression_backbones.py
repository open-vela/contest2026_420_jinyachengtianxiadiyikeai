#!/usr/bin/env python3
"""Compare expression backbones with grouped development-only cross-validation."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import statistics
import time
from collections import Counter
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision.models import (
    EfficientNet_B0_Weights,
    MobileNet_V3_Small_Weights,
    ResNet18_Weights,
    efficientnet_b0,
    mobilenet_v3_small,
    resnet18,
)

try:
    from tools.face_expression.train_mobilenetv3_expression import (
        LABELS,
        LABEL_TO_INDEX,
        confusion_metrics,
        make_transform,
        seed_everything,
    )
except ModuleNotFoundError:
    from train_mobilenetv3_expression import (
        LABELS,
        LABEL_TO_INDEX,
        confusion_metrics,
        make_transform,
        seed_everything,
    )


ARCHITECTURES = ("mobilenet_v3_small", "resnet18", "efficientnet_b0")


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=20260823)
    parser.add_argument("--folds", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--head-epochs", type=int, default=5)
    parser.add_argument("--finetune-epochs", type=int, default=10)
    parser.add_argument("--patience", type=int, default=3)
    parser.add_argument("--num-workers", type=int, default=0)
    return parser.parse_args()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_development_rows(manifest: Path) -> list[dict[str, str]]:
    with manifest.open(encoding="utf-8", newline="") as stream:
        all_rows = list(csv.DictReader(stream))
    rows = [row for row in all_rows if row["split"] in {"train", "val"}]
    if not rows:
        raise RuntimeError("manifest has no train or val development rows")
    if any(row["split"] == "test" for row in rows):
        raise RuntimeError("test rows entered the development set")
    counts = Counter(row["subject"] for row in rows)
    invalid = {subject: count for subject, count in counts.items() if count != len(LABELS)}
    if invalid:
        raise RuntimeError(f"development subjects lack four images: {invalid}")
    return rows


def grouped_folds(subjects: list[str], folds: int, seed: int) -> list[set[str]]:
    if folds < 2 or folds > len(subjects):
        raise ValueError("fold count must be between 2 and the subject count")
    shuffled = sorted(set(subjects))
    random.Random(seed).shuffle(shuffled)
    result = [set() for _ in range(folds)]
    for index, subject in enumerate(shuffled):
        result[index % folds].add(subject)
    return result


class RowsDataset(Dataset):
    def __init__(self, root: Path, rows: list[dict[str, str]], training: bool):
        self.root = root
        self.rows = list(rows)
        self.transform = make_transform(training)

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, index: int):
        row = self.rows[index]
        with Image.open(self.root / row["prepared"]) as image:
            tensor = self.transform(image.convert("RGB"))
        return tensor, LABEL_TO_INDEX[row["label"]], row["subject"], row["prepared"]


def make_loaders(
    root: Path,
    rows: list[dict[str, str]],
    validation_subjects: set[str],
    batch_size: int,
    workers: int,
    seed: int,
) -> tuple[dict[str, DataLoader], dict[str, int]]:
    training_rows = [row for row in rows if row["subject"] not in validation_subjects]
    validation_rows = [row for row in rows if row["subject"] in validation_subjects]
    if set(row["subject"] for row in training_rows) & validation_subjects:
        raise RuntimeError("subject overlap in grouped fold")
    generator = torch.Generator().manual_seed(seed)
    loaders = {
        "train": DataLoader(
            RowsDataset(root, training_rows, training=True),
            batch_size=batch_size,
            shuffle=True,
            num_workers=workers,
            pin_memory=True,
            generator=generator,
        ),
        "val": DataLoader(
            RowsDataset(root, validation_rows, training=False),
            batch_size=batch_size,
            shuffle=False,
            num_workers=workers,
            pin_memory=True,
        ),
    }
    return loaders, {"train": len(training_rows), "val": len(validation_rows)}


def make_model(architecture: str) -> tuple[nn.Module, nn.Module, str]:
    if architecture == "mobilenet_v3_small":
        model = mobilenet_v3_small(weights=MobileNet_V3_Small_Weights.IMAGENET1K_V1)
        model.classifier[3] = nn.Linear(model.classifier[3].in_features, len(LABELS))
        return model, model.features, "MobileNet_V3_Small_Weights.IMAGENET1K_V1"
    if architecture == "resnet18":
        model = resnet18(weights=ResNet18_Weights.IMAGENET1K_V1)
        model.fc = nn.Linear(model.fc.in_features, len(LABELS))
        feature_module = nn.Sequential(
            model.conv1,
            model.bn1,
            model.relu,
            model.maxpool,
            model.layer1,
            model.layer2,
            model.layer3,
            model.layer4,
            model.avgpool,
        )
        return model, feature_module, "ResNet18_Weights.IMAGENET1K_V1"
    if architecture == "efficientnet_b0":
        model = efficientnet_b0(weights=EfficientNet_B0_Weights.IMAGENET1K_V1)
        model.classifier[1] = nn.Linear(model.classifier[1].in_features, len(LABELS))
        return model, model.features, "EfficientNet_B0_Weights.IMAGENET1K_V1"
    raise ValueError(f"unsupported architecture: {architecture}")


def freeze_for_head(model: nn.Module, architecture: str) -> None:
    for parameter in model.parameters():
        parameter.requires_grad = False
    if architecture == "resnet18":
        for parameter in model.fc.parameters():
            parameter.requires_grad = True
    else:
        for parameter in model.classifier.parameters():
            parameter.requires_grad = True


def evaluate(
    model: nn.Module, loader: DataLoader, device: torch.device, include_rows: bool
) -> tuple[float, dict, list[dict]]:
    model.eval()
    loss_function = nn.CrossEntropyLoss()
    losses = []
    expected = []
    predicted = []
    records = []
    with torch.inference_mode():
        for images, targets, subjects, paths in loader:
            images = images.to(device, non_blocking=True)
            targets = targets.to(device, non_blocking=True)
            logits = model(images)
            probabilities = logits.softmax(dim=1)
            losses.append(float(loss_function(logits, targets).item()))
            outputs = logits.argmax(dim=1)
            expected.extend(targets.cpu().tolist())
            predicted.extend(outputs.cpu().tolist())
            if include_rows:
                for index, path in enumerate(paths):
                    records.append(
                        {
                            "subject": subjects[index],
                            "prepared": path,
                            "expected": LABELS[int(targets[index].item())],
                            "predicted": LABELS[int(outputs[index].item())],
                            "probabilities": [
                                round(float(value), 8)
                                for value in probabilities[index].cpu().tolist()
                            ],
                        }
                    )
    return sum(losses) / len(losses), confusion_metrics(expected, predicted), records


def train_stage(
    model: nn.Module,
    feature_module: nn.Module,
    loaders: dict[str, DataLoader],
    device: torch.device,
    epochs: int,
    patience: int,
    learning_rate: float,
    frozen_features: bool,
    checkpoint: Path,
    context: dict,
) -> tuple[dict, list[dict]]:
    optimizer = torch.optim.AdamW(
        [parameter for parameter in model.parameters() if parameter.requires_grad],
        lr=learning_rate,
        weight_decay=1e-4,
    )
    loss_function = nn.CrossEntropyLoss()
    best = {"macro_f1": -1.0, "epoch": 0}
    history = []
    stale = 0
    for epoch in range(1, epochs + 1):
        model.train()
        if frozen_features:
            feature_module.eval()
        losses = []
        for images, targets, _, _ in loaders["train"]:
            images = images.to(device, non_blocking=True)
            targets = targets.to(device, non_blocking=True)
            optimizer.zero_grad(set_to_none=True)
            loss = loss_function(model(images), targets)
            loss.backward()
            optimizer.step()
            losses.append(float(loss.item()))
        validation_loss, metrics, _ = evaluate(
            model, loaders["val"], device, include_rows=False
        )
        record = {
            **context,
            "epoch": epoch,
            "train_loss": round(sum(losses) / len(losses), 6),
            "val_loss": round(validation_loss, 6),
            **metrics,
        }
        history.append(record)
        print(json.dumps(record, ensure_ascii=False), flush=True)
        if metrics["macro_f1"] > best["macro_f1"]:
            best = {"macro_f1": metrics["macro_f1"], "epoch": epoch}
            torch.save(model.state_dict(), checkpoint)
            stale = 0
        else:
            stale += 1
            if stale >= patience:
                break
    model.load_state_dict(torch.load(checkpoint, map_location=device, weights_only=True))
    return best, history


def select_architecture(aggregates: dict[str, dict], tolerance: float = 0.02) -> str:
    top = max(item["mean_macro_f1"] for item in aggregates.values())
    eligible = [
        name
        for name, item in aggregates.items()
        if top - item["mean_macro_f1"] < tolerance
    ]
    return min(eligible, key=lambda name: (aggregates[name]["parameter_count"], name))


def main() -> int:
    args = arguments()
    seed_everything(args.seed)
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is required for this recorded comparison")
    args.output.mkdir(parents=True, exist_ok=True)
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    manifest = args.dataset / "manifest.csv"
    rows = load_development_rows(manifest)
    subjects = sorted({row["subject"] for row in rows})
    folds = grouped_folds(subjects, args.folds, args.seed)
    device = torch.device("cuda:0")
    started = time.perf_counter()
    fold_results = []
    all_history = []

    for architecture_index, architecture in enumerate(ARCHITECTURES):
        for fold_index, validation_subjects in enumerate(folds):
            run_seed = args.seed + architecture_index * 10000 + fold_index
            seed_everything(run_seed)
            loaders, counts = make_loaders(
                args.dataset,
                rows,
                validation_subjects,
                args.batch_size,
                args.num_workers,
                run_seed,
            )
            model, feature_module, weights_id = make_model(architecture)
            model = model.to(device)
            parameter_count = sum(parameter.numel() for parameter in model.parameters())
            run_dir = args.output / architecture / f"fold-{fold_index + 1}"
            run_dir.mkdir(parents=True, exist_ok=True)

            freeze_for_head(model, architecture)
            head_best, head_history = train_stage(
                model,
                feature_module,
                loaders,
                device,
                args.head_epochs,
                args.patience,
                1e-3,
                True,
                run_dir / "best_head.pt",
                {"architecture": architecture, "fold": fold_index + 1, "stage": "head"},
            )
            for parameter in model.parameters():
                parameter.requires_grad = True
            fine_best, fine_history = train_stage(
                model,
                feature_module,
                loaders,
                device,
                args.finetune_epochs,
                args.patience,
                3e-5,
                False,
                run_dir / "best_finetune.pt",
                {"architecture": architecture, "fold": fold_index + 1, "stage": "finetune"},
            )
            if fine_best["macro_f1"] >= head_best["macro_f1"]:
                selected_stage = "finetune"
                selected_checkpoint = run_dir / "best_finetune.pt"
            else:
                selected_stage = "head"
                selected_checkpoint = run_dir / "best_head.pt"
            model.load_state_dict(
                torch.load(selected_checkpoint, map_location=device, weights_only=True)
            )
            validation_loss, metrics, predictions = evaluate(
                model, loaders["val"], device, include_rows=True
            )
            fold_results.append(
                {
                    "architecture": architecture,
                    "fold": fold_index + 1,
                    "seed": run_seed,
                    "weights": weights_id,
                    "parameter_count": parameter_count,
                    "counts": counts,
                    "train_subjects": len(subjects) - len(validation_subjects),
                    "validation_subjects": len(validation_subjects),
                    "validation_subject_ids": sorted(validation_subjects),
                    "selected_stage": selected_stage,
                    "selected_epoch": (fine_best if selected_stage == "finetune" else head_best)["epoch"],
                    "validation_loss": round(validation_loss, 6),
                    "metrics": metrics,
                    "checkpoint_sha256": file_sha256(selected_checkpoint),
                    "predictions": predictions,
                }
            )
            all_history.extend(head_history + fine_history)

    aggregates = {}
    for architecture in ARCHITECTURES:
        results = [item for item in fold_results if item["architecture"] == architecture]
        macro_values = [item["metrics"]["macro_f1"] for item in results]
        class_recall = {
            label: [item["metrics"]["per_class"][label]["recall"] for item in results]
            for label in LABELS
        }
        aggregates[architecture] = {
            "parameter_count": results[0]["parameter_count"],
            "mean_macro_f1": round(statistics.mean(macro_values), 6),
            "population_std_macro_f1": round(statistics.pstdev(macro_values), 6),
            "fold_macro_f1": macro_values,
            "mean_class_recall": {
                label: round(statistics.mean(values), 6)
                for label, values in class_recall.items()
            },
            "minimum_fold_class_recall": min(min(values) for values in class_recall.values()),
        }
    selected = select_architecture(aggregates)
    evidence = {
        "schema_version": 1,
        "scope": "v_expression_development_only_grouped_backbone_comparison",
        "labels": list(LABELS),
        "architectures": list(ARCHITECTURES),
        "seed": args.seed,
        "folds": args.folds,
        "development_subjects": len(subjects),
        "development_images": len(rows),
        "excluded_historical_test_images": 76,
        "mutfer_external_test_opened": False,
        "dataset_manifest_sha256": file_sha256(manifest),
        "device": torch.cuda.get_device_name(0),
        "torch": torch.__version__,
        "torchvision": __import__("torchvision").__version__,
        "training_budget": {
            "head_epochs": args.head_epochs,
            "finetune_epochs": args.finetune_epochs,
            "patience": args.patience,
            "batch_size": args.batch_size,
            "head_learning_rate": 0.001,
            "finetune_learning_rate": 0.00003,
        },
        "selection_rule": "within 0.02 of top mean macro F1, then smallest parameter count",
        "aggregates": aggregates,
        "selected_architecture": selected,
        "fold_results": fold_results,
        "history": all_history,
        "elapsed_seconds": round(time.perf_counter() - started, 3),
    }
    args.evidence.write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({key: value for key, value in evidence.items() if key not in {"fold_results", "history"}}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
