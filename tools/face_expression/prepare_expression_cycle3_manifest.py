#!/usr/bin/env python3
"""Build the third-cycle development manifest without training or FER inference."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


LABELS = ("happy", "angry", "sad", "neutral")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_rows_sha256(rows: list[dict[str, Any]]) -> str:
    payload = json.dumps(
        rows,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def load_v_expression(v_manifest: Path, v_root: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with v_manifest.open(encoding="utf-8", newline="") as handle:
        for source in csv.DictReader(handle):
            if source["split"] not in {"train", "val"}:
                continue
            label = source["label"]
            if label not in LABELS:
                continue
            relative_path = source["prepared"]
            path = v_root / relative_path
            expected = source["aligned_sha256"]
            actual = sha256_file(path)
            if actual != expected:
                raise ValueError(f"V_Expression hash mismatch: {path}")
            rows.append(
                {
                    "source": "v_expression",
                    "label": label,
                    "subject": source["subject"],
                    "source_split": source["split"],
                    "relative_path": relative_path,
                    "sha256": actual,
                }
            )
    return rows


def load_mutfer(mutfer_alignment: Path, mutfer_root: Path) -> list[dict[str, Any]]:
    record = json.loads(mutfer_alignment.read_text(encoding="utf-8"))
    if record.get("expression_inference_executed") is not False:
        raise ValueError("MUTFER alignment record must state no expression inference")
    rows: list[dict[str, Any]] = []
    for source in record["rows"]:
        if source["alignment_status"] != "aligned":
            continue
        label = source["label"]
        if label not in LABELS:
            continue
        relative_path = source["aligned_relative_path"]
        path = mutfer_root / relative_path
        expected = source["aligned_sha256"]
        actual = sha256_file(path)
        if actual != expected:
            raise ValueError(f"MUTFER hash mismatch: {path}")
        rows.append(
            {
                "source": "mutfer2024_opened_development",
                "label": label,
                "subject": None,
                "source_split": "opened_formal_test_reclassified_as_development",
                "relative_path": relative_path,
                "sha256": actual,
            }
        )
    return rows


def add_source_class_weights(rows: list[dict[str, Any]]) -> dict[str, int]:
    counts = Counter((row["source"], row["label"]) for row in rows)
    sources = sorted({row["source"] for row in rows})
    for source in sources:
        missing = [label for label in LABELS if counts[(source, label)] == 0]
        if missing:
            raise ValueError(f"{source} is missing labels: {missing}")
    for row in rows:
        count = counts[(row["source"], row["label"])]
        row["sample_weight"] = 1.0 / (len(sources) * len(LABELS) * count)
    return {f"{source}/{label}": counts[(source, label)] for source in sources for label in LABELS}


def build_report(
    v_manifest: Path,
    v_root: Path,
    mutfer_alignment: Path,
    mutfer_root: Path,
) -> dict[str, Any]:
    rows = load_v_expression(v_manifest, v_root)
    rows.extend(load_mutfer(mutfer_alignment, mutfer_root))
    rows.sort(key=lambda row: (row["source"], row["label"], row["relative_path"]))
    source_class_counts = add_source_class_weights(rows)
    source_counts = Counter(row["source"] for row in rows)
    class_counts = Counter(row["label"] for row in rows)
    v_subjects = {row["subject"] for row in rows if row["source"] == "v_expression"}
    manifest_sha256 = canonical_rows_sha256(rows)

    return {
        "schema_version": 1,
        "scope": "cycle3_development_manifest_without_training_or_inference",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "labels": list(LABELS),
        "total_rows": len(rows),
        "source_counts": dict(sorted(source_counts.items())),
        "class_counts": {label: class_counts[label] for label in LABELS},
        "source_class_counts": source_class_counts,
        "v_expression_subject_count": len(v_subjects),
        "mutfer_identity_metadata_available": False,
        "sample_weight_rule": (
            "Each source receives total weight 0.5. Within each source, each of the "
            "four labels receives total weight 0.125."
        ),
        "manifest_rows_sha256": manifest_sha256,
        "inputs": {
            "v_expression_manifest": str(v_manifest),
            "v_expression_manifest_sha256": sha256_file(v_manifest),
            "mutfer_alignment": str(mutfer_alignment),
            "mutfer_alignment_sha256": sha256_file(mutfer_alignment),
        },
        "training_executed": False,
        "expression_inference_executed": False,
        "rows": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--v-manifest", type=Path, required=True)
    parser.add_argument("--v-root", type=Path, required=True)
    parser.add_argument("--mutfer-alignment", type=Path, required=True)
    parser.add_argument("--mutfer-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    report = build_report(
        args.v_manifest,
        args.v_root,
        args.mutfer_alignment,
        args.mutfer_root,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({key: value for key, value in report.items() if key != "rows"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
