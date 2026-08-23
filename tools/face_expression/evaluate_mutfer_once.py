#!/usr/bin/env python3
"""Run the one-time frozen ResNet18 evaluation on MUTFER2024."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import onnxruntime as ort
import yaml
from PIL import Image

try:
    from tools.face_expression.train_mobilenetv3_expression import LABELS, make_transform
except ModuleNotFoundError:
    from train_mobilenetv3_expression import LABELS, make_transform


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--alignment-evidence", required=True, type=Path)
    parser.add_argument("--aligned-root", required=True, type=Path)
    parser.add_argument("--model-contract", required=True, type=Path)
    parser.add_argument("--checkpoint", required=True, type=Path)
    parser.add_argument("--onnx", required=True, type=Path)
    parser.add_argument("--thresholds", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    return parser.parse_args()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def end_to_end_metrics(rows: list[dict], labels: tuple[str, ...] = LABELS) -> dict:
    """Score all source rows, treating quality rejection as a false negative."""

    matrix = [[0 for _ in range(len(labels) + 1)] for _ in labels]
    label_to_index = {label: index for index, label in enumerate(labels)}
    for row in rows:
        target = label_to_index[row["label"]]
        prediction = row.get("prediction")
        output = label_to_index[prediction] if prediction in label_to_index else len(labels)
        matrix[target][output] += 1

    per_class = {}
    f1_values = []
    for index, label in enumerate(labels):
        true_positive = matrix[index][index]
        false_negative = sum(matrix[index]) - true_positive
        false_positive = sum(matrix[row][index] for row in range(len(labels))) - true_positive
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
    correct = sum(matrix[index][index] for index in range(len(labels)))
    return {
        "accuracy": round(correct / len(rows), 6),
        "macro_f1": round(sum(f1_values) / len(labels), 6),
        "confusion_columns": [*labels, "quality_rejected"],
        "confusion": matrix,
        "per_class": per_class,
    }


def selective_metrics(rows: list[dict], threshold_payload: dict) -> dict:
    per_class = {}
    total_accepted = 0
    for label in LABELS:
        rule = threshold_payload["thresholds"][label]
        accepted = [
            row
            for row in rows
            if row.get("prediction") == label
            and row.get("confidence", -1.0) >= float(rule["threshold"])
        ] if rule["enabled"] else []
        correct = sum(row["label"] == label for row in accepted)
        total_accepted += len(accepted)
        per_class[label] = {
            "enabled": bool(rule["enabled"]),
            "threshold": float(rule["threshold"]) if rule["enabled"] else None,
            "accepted": len(accepted),
            "true_positive": correct,
            "selective_precision": round(correct / len(accepted), 6) if accepted else None,
        }
    return {
        "per_class": per_class,
        "accepted_total": total_accepted,
        "abstained_total": len(rows) - total_accepted,
        "coverage_all_288": round(total_accepted / len(rows), 6),
    }


def main() -> int:
    args = arguments()
    if args.output.exists():
        raise RuntimeError(f"one-time output already exists: {args.output}")
    contract = yaml.safe_load(args.model_contract.read_text(encoding="utf-8"))
    thresholds = json.loads(args.thresholds.read_text(encoding="utf-8"))
    alignment = json.loads(args.alignment_evidence.read_text(encoding="utf-8"))
    if contract.get("status") != "frozen-before-mutfer-external-test":
        raise RuntimeError("model contract is not frozen")
    if contract["training"].get("mutfer_external_test_opened") is not False:
        raise RuntimeError("model contract does not prove a closed external test")
    if alignment.get("expression_inference_executed") is not False:
        raise RuntimeError("alignment evidence already contains expression inference")
    if alignment.get("input_rows") != 288 or len(alignment.get("rows", [])) != 288:
        raise RuntimeError("external test denominator is not 288")

    artifacts = contract["artifacts_external_cache"]
    expected_checkpoint = artifacts["checkpoint"]["sha256"]
    expected_onnx = artifacts["onnx"]["sha256"]
    if file_sha256(args.checkpoint) != expected_checkpoint:
        raise RuntimeError("checkpoint hash differs from frozen contract")
    if file_sha256(args.onnx) != expected_onnx:
        raise RuntimeError("ONNX hash differs from frozen contract")
    if file_sha256(args.thresholds) != contract["thresholds"]["sha256"]:
        raise RuntimeError("threshold hash differs from frozen contract")
    if tuple(contract["labels"]) != LABELS or tuple(thresholds["labels"]) != LABELS:
        raise RuntimeError("label order mismatch")

    session = ort.InferenceSession(
        str(args.onnx),
        providers=["CUDAExecutionProvider", "CPUExecutionProvider"],
    )
    if session.get_providers()[0] != "CUDAExecutionProvider":
        raise RuntimeError(f"CUDA provider is not active: {session.get_providers()}")
    transform = make_transform(False)
    rows = []
    for source_row in alignment["rows"]:
        row = dict(source_row)
        relative = row.get("aligned_relative_path")
        if row.get("alignment_status") == "aligned" and relative:
            path = args.aligned_root / relative
            if file_sha256(path) != row["aligned_sha256"]:
                raise RuntimeError(f"aligned image hash mismatch: {relative}")
            with Image.open(path) as image:
                tensor = transform(image.convert("RGB")).unsqueeze(0).numpy()
            logits = session.run(None, {session.get_inputs()[0].name: tensor})[0][0]
            probabilities = np.exp(logits - np.max(logits))
            probabilities /= probabilities.sum()
            prediction_index = int(np.argmax(probabilities))
            row["prediction"] = LABELS[prediction_index]
            row["confidence"] = round(float(probabilities[prediction_index]), 8)
            row["probabilities"] = {
                label: round(float(probabilities[index]), 8)
                for index, label in enumerate(LABELS)
            }
        else:
            row["prediction"] = None
            row["confidence"] = None
        rows.append(row)

    classified = [row for row in rows if row["prediction"] is not None]
    detected_metrics = end_to_end_metrics(classified)
    end_metrics = end_to_end_metrics(rows)
    selective = selective_metrics(rows, thresholds)
    class_recall_pass = all(
        values["recall"] >= 0.65 for values in end_metrics["per_class"].values()
    )
    selective_pass = all(
        values["accepted"] >= 20
        and values["selective_precision"] is not None
        and values["selective_precision"] >= 0.90
        for values in selective["per_class"].values()
        if values["enabled"]
    )
    release_gates = {
        "end_to_end_macro_f1_at_least_0_75": end_metrics["macro_f1"] >= 0.75,
        "every_class_end_to_end_recall_at_least_0_65": class_recall_pass,
        "enabled_class_selective_precision_at_least_0_90_with_20_accepted": selective_pass,
    }
    release_gates["all_pass"] = all(release_gates.values())
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True
    ).stdout.strip()
    payload = {
        "schema_version": 1,
        "scope": "mutfer2024_frozen_resnet18_one_time_external_test",
        "opened_at_utc": datetime.now(timezone.utc).isoformat(),
        "opened_once": True,
        "frozen_commit": commit,
        "input_rows": len(rows),
        "classified_rows": len(classified),
        "quality_rejected_rows": len(rows) - len(classified),
        "labels": list(LABELS),
        "artifacts": {
            "checkpoint_sha256": expected_checkpoint,
            "onnx_sha256": expected_onnx,
            "thresholds_sha256": file_sha256(args.thresholds),
            "alignment_evidence_sha256": file_sha256(args.alignment_evidence),
        },
        "runtime": {
            "onnxruntime": ort.__version__,
            "providers": session.get_providers(),
        },
        "classified_only_argmax": detected_metrics,
        "end_to_end_argmax": end_metrics,
        "selective": selective,
        "release_gates": release_gates,
        "interpretation_boundary": "Visible facial-expression classification on this external sample only; no identity, intent, medical, or mental-state claim.",
        "post_test_rule": "Preserve this result and do not tune this candidate, thresholds, or quality rules against it.",
        "rows": rows,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    summary = {key: value for key, value in payload.items() if key != "rows"}
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
