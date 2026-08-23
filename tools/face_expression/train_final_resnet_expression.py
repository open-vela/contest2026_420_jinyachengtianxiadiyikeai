#!/usr/bin/env python3
"""Train the frozen-budget ResNet18 expression candidate on all development rows."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import torch
from torch import nn
from torch.utils.data import DataLoader

try:
    from tools.face_expression.compare_expression_backbones import (
        RowsDataset,
        file_sha256,
        freeze_for_head,
        load_development_rows,
        make_model,
    )
    from tools.face_expression.train_mobilenetv3_expression import LABELS, seed_everything
except ModuleNotFoundError:
    from compare_expression_backbones import (
        RowsDataset,
        file_sha256,
        freeze_for_head,
        load_development_rows,
        make_model,
    )
    from train_mobilenetv3_expression import LABELS, seed_everything


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=20260823)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--head-epochs", type=int, default=5)
    parser.add_argument("--finetune-epochs", type=int, default=10)
    parser.add_argument("--num-workers", type=int, default=0)
    return parser.parse_args()


def train_fixed_stage(
    model: nn.Module,
    feature_module: nn.Module,
    loader: DataLoader,
    device: torch.device,
    stage: str,
    epochs: int,
    learning_rate: float,
    frozen_features: bool,
) -> list[dict]:
    optimizer = torch.optim.AdamW(
        [parameter for parameter in model.parameters() if parameter.requires_grad],
        lr=learning_rate,
        weight_decay=1e-4,
    )
    loss_function = nn.CrossEntropyLoss()
    history = []
    for epoch in range(1, epochs + 1):
        model.train()
        if frozen_features:
            feature_module.eval()
        losses = []
        correct = 0
        count = 0
        for images, targets, _, _ in loader:
            images = images.to(device, non_blocking=True)
            targets = targets.to(device, non_blocking=True)
            optimizer.zero_grad(set_to_none=True)
            logits = model(images)
            loss = loss_function(logits, targets)
            loss.backward()
            optimizer.step()
            losses.append(float(loss.item()))
            correct += int((logits.argmax(dim=1) == targets).sum().item())
            count += int(targets.numel())
        record = {
            "stage": stage,
            "epoch": epoch,
            "train_loss": round(sum(losses) / len(losses), 6),
            "train_accuracy": round(correct / count, 6),
        }
        history.append(record)
        print(json.dumps(record), flush=True)
    return history


def export_onnx(model: nn.Module, destination: Path) -> None:
    model = model.to("cpu").eval()
    sample = torch.zeros(1, 3, 224, 224)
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
        raise RuntimeError("CUDA is required for this recorded final training")
    args.output.mkdir(parents=True, exist_ok=True)
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    manifest = args.dataset / "manifest.csv"
    rows = load_development_rows(manifest)
    if len(rows) != 432:
        raise RuntimeError(f"expected 432 development images, found {len(rows)}")
    device = torch.device("cuda:0")
    generator = torch.Generator().manual_seed(args.seed)
    loader = DataLoader(
        RowsDataset(args.dataset, rows, training=True),
        batch_size=args.batch_size,
        shuffle=True,
        num_workers=args.num_workers,
        pin_memory=True,
        generator=generator,
    )
    model, feature_module, weights_id = make_model("resnet18")
    model = model.to(device)
    parameter_count = sum(parameter.numel() for parameter in model.parameters())
    started = time.perf_counter()

    freeze_for_head(model, "resnet18")
    history = train_fixed_stage(
        model,
        feature_module,
        loader,
        device,
        "head",
        args.head_epochs,
        1e-3,
        True,
    )
    for parameter in model.parameters():
        parameter.requires_grad = True
    history.extend(
        train_fixed_stage(
            model,
            feature_module,
            loader,
            device,
            "finetune",
            args.finetune_epochs,
            3e-5,
            False,
        )
    )

    checkpoint = args.output / "expression_resnet18.pt"
    torch.save(
        {
            "model": model.state_dict(),
            "labels": LABELS,
            "architecture": "resnet18",
            "weights": weights_id,
            "seed": args.seed,
            "development_images": len(rows),
        },
        checkpoint,
    )
    onnx_path = args.output / "expression_resnet18.onnx"
    export_onnx(model, onnx_path)
    evidence = {
        "schema_version": 1,
        "scope": "resnet18_expression_final_candidate_training",
        "architecture": "resnet18",
        "weights": weights_id,
        "labels": list(LABELS),
        "input_shape": [1, 3, 224, 224],
        "seed": args.seed,
        "development_images": len(rows),
        "development_subjects": len({row["subject"] for row in rows}),
        "historical_test_used": False,
        "mutfer_external_test_opened": False,
        "dataset_manifest_sha256": file_sha256(manifest),
        "device": torch.cuda.get_device_name(0),
        "torch": torch.__version__,
        "torchvision": __import__("torchvision").__version__,
        "parameter_count": parameter_count,
        "training_budget": {
            "head_epochs": args.head_epochs,
            "finetune_epochs": args.finetune_epochs,
            "batch_size": args.batch_size,
            "head_learning_rate": 0.001,
            "finetune_learning_rate": 0.00003,
        },
        "history": history,
        "elapsed_seconds": round(time.perf_counter() - started, 3),
        "artifacts": {
            "checkpoint_sha256": file_sha256(checkpoint),
            "checkpoint_bytes": checkpoint.stat().st_size,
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
