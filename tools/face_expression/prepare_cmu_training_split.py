#!/usr/bin/env python3
"""Prepare a subject-disjoint four-class CMU facial-expression dataset."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
import re
import shutil
from collections import Counter
from pathlib import Path

CMU_LABELS = ("angry", "happy", "neutral", "sad")
NAME_PATTERN = re.compile(
    r"^(?P<subject>[^_]+)_(?P<pose>straight|left|right|up)_"
    r"(?P<label>neutral|happy|sad|angry)_"
    r"(?P<eyes>open|sunglasses)\.pgm$"
)


def parse_name(path: Path) -> dict[str, str] | None:
    match = NAME_PATTERN.match(path.name)
    return match.groupdict() if match else None


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=20260822)
    return parser.parse_args()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def select_samples(source: Path) -> list[tuple[Path, dict[str, str]]]:
    samples = []
    for path in sorted(source.rglob("*.pgm")):
        metadata = parse_name(path)
        if metadata is not None:
            samples.append((path, metadata))
    if not samples:
        raise RuntimeError("no original-resolution CMU samples found")
    return samples


def split_subjects(subjects: list[str], seed: int) -> dict[str, str]:
    if len(subjects) != 20:
        raise RuntimeError(f"expected 20 subjects, found {len(subjects)}")
    shuffled = sorted(subjects)
    random.Random(seed).shuffle(shuffled)
    assignment = {}
    for subject in shuffled[:14]:
        assignment[subject] = "train"
    for subject in shuffled[14:17]:
        assignment[subject] = "val"
    for subject in shuffled[17:]:
        assignment[subject] = "test"
    return assignment


def materialize(source: Path, destination: Path) -> str:
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(source, destination)
        return "hardlink"
    except OSError:
        shutil.copy2(source, destination)
        return "copy"


def main() -> int:
    args = arguments()
    samples = select_samples(args.source)
    subjects = sorted({metadata["subject"] for _, metadata in samples})
    assignment = split_subjects(subjects, args.seed)

    if args.output.exists():
        raise RuntimeError(f"output already exists: {args.output}")
    args.output.mkdir(parents=True)

    rows = []
    methods = Counter()
    for source_path, metadata in samples:
        split = assignment[metadata["subject"]]
        destination = args.output / split / metadata["label"] / source_path.name
        methods[materialize(source_path, destination)] += 1
        rows.append(
            {
                "split": split,
                **metadata,
                "source": source_path.relative_to(args.source).as_posix(),
                "prepared": destination.relative_to(args.output).as_posix(),
                "sha256": file_sha256(source_path),
            }
        )

    fieldnames = [
        "split",
        "subject",
        "label",
        "pose",
        "eyes",
        "source",
        "prepared",
        "sha256",
    ]
    with (args.output / "manifest.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    split_counts = Counter(row["split"] for row in rows)
    class_counts = {
        split: dict(
            sorted(Counter(row["label"] for row in rows if row["split"] == split).items())
        )
        for split in ("train", "val", "test")
    }
    split_subject_lists = {
        split: sorted(subject for subject, value in assignment.items() if value == split)
        for split in ("train", "val", "test")
    }
    if set().union(*map(set, split_subject_lists.values())) != set(subjects):
        raise RuntimeError("subject split coverage check failed")
    if sum(map(len, split_subject_lists.values())) != len(subjects):
        raise RuntimeError("subject leakage detected")

    evidence = {
        "schema_version": 1,
        "dataset": "CMU Face Images",
        "doi": "10.24432/C5JC79",
        "license": "CC BY 4.0",
        "scope": "four-class visible facial-expression training baseline",
        "seed": args.seed,
        "total_images": len(rows),
        "labels": list(CMU_LABELS),
        "split_counts": dict(split_counts),
        "class_counts": class_counts,
        "subjects": split_subject_lists,
        "materialization": dict(methods),
        "manifest_sha256": file_sha256(args.output / "manifest.csv"),
        "limitations": [
            "Only 20 people are represented.",
            "Images are low resolution and were collected in the 1990s.",
            "A passing internal test does not establish broad population generalization.",
        ],
    }
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    args.evidence.write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(evidence, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
