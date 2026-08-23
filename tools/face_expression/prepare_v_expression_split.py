#!/usr/bin/env python3
"""Prepare a subject-disjoint four-class V_Expression split from its ZIP."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import random
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image


EXPRESSION_LABELS = {
    "E01": "neutral",
    "E02": "happy",
    "E03": "sad",
    "E05": "angry",
}
FILENAME_PATTERN = re.compile(
    r"^(?P<subject>V\d+)_S\d+_L\d+_(?P<expression>E0[1-7])_C\d+\.jpe?g$",
    re.IGNORECASE,
)
MANIFEST_FIELDS = (
    "source_member",
    "subject",
    "expression_code",
    "label",
    "split",
    "prepared",
    "width",
    "height",
    "sha256",
)


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=20260823)
    parser.add_argument("--expected-subjects", type=int, default=127)
    parser.add_argument("--train-subjects", type=int, default=89)
    parser.add_argument("--val-subjects", type=int, default=19)
    return parser.parse_args()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def index_selected_members(names: list[str]) -> dict[str, dict[str, str]]:
    selected: dict[str, dict[str, str]] = defaultdict(dict)
    for member in names:
        match = FILENAME_PATTERN.fullmatch(Path(member).name)
        if not match:
            continue
        subject = match.group("subject").upper()
        expression = match.group("expression").upper()
        if expression not in EXPRESSION_LABELS:
            continue
        if expression in selected[subject]:
            raise RuntimeError(f"duplicate {subject} {expression}: {member}")
        selected[subject][expression] = member
    return dict(selected)


def validate_subjects(
    selected: dict[str, dict[str, str]], expected_subjects: int
) -> None:
    expected_codes = set(EXPRESSION_LABELS)
    if len(selected) != expected_subjects:
        raise RuntimeError(
            f"expected {expected_subjects} subjects, found {len(selected)}"
        )
    incomplete = {
        subject: sorted(expected_codes - set(expressions))
        for subject, expressions in selected.items()
        if set(expressions) != expected_codes
    }
    if incomplete:
        raise RuntimeError(f"subjects with incomplete selected expressions: {incomplete}")


def subject_split(
    subjects: list[str], seed: int, train_count: int, val_count: int
) -> dict[str, str]:
    if train_count + val_count >= len(subjects):
        raise ValueError("train and validation counts leave no test subjects")
    shuffled = sorted(subjects)
    random.Random(seed).shuffle(shuffled)
    mapping = {}
    for subject in shuffled[:train_count]:
        mapping[subject] = "train"
    for subject in shuffled[train_count : train_count + val_count]:
        mapping[subject] = "val"
    for subject in shuffled[train_count + val_count :]:
        mapping[subject] = "test"
    return mapping


def ensure_empty_destination(output: Path) -> None:
    if output.exists() and any(output.iterdir()):
        raise RuntimeError(f"destination must be absent or empty: {output}")
    output.mkdir(parents=True, exist_ok=True)


def image_metadata(data: bytes) -> tuple[int, int]:
    with Image.open(io.BytesIO(data)) as image:
        image.verify()
    with Image.open(io.BytesIO(data)) as image:
        return image.size


def write_manifest(path: Path, rows: list[dict[str, str | int]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=MANIFEST_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    args = arguments()
    if not args.archive.is_file():
        raise FileNotFoundError(args.archive)
    ensure_empty_destination(args.output)
    args.evidence.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(args.archive) as archive:
        selected = index_selected_members(archive.namelist())
        validate_subjects(selected, args.expected_subjects)
        split_by_subject = subject_split(
            list(selected), args.seed, args.train_subjects, args.val_subjects
        )
        rows = []
        for subject in sorted(selected):
            split = split_by_subject[subject]
            for expression_code in EXPRESSION_LABELS:
                member = selected[subject][expression_code]
                data = archive.read(member)
                width, height = image_metadata(data)
                label = EXPRESSION_LABELS[expression_code]
                relative = Path(split) / label / Path(member).name
                destination = args.output / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(data)
                rows.append(
                    {
                        "source_member": member,
                        "subject": subject,
                        "expression_code": expression_code,
                        "label": label,
                        "split": split,
                        "prepared": relative.as_posix(),
                        "width": width,
                        "height": height,
                        "sha256": hashlib.sha256(data).hexdigest(),
                    }
                )

    manifest = args.output / "manifest.csv"
    write_manifest(manifest, rows)
    class_counts = Counter((row["split"], row["label"]) for row in rows)
    split_counts = Counter(row["split"] for row in rows)
    split_subject_counts = Counter(split_by_subject.values())
    evidence = {
        "schema_version": 1,
        "dataset": "V_Expression",
        "version": 1,
        "doi": "10.17632/9gr9cn3bbn.1",
        "license": "CC BY 4.0",
        "source_url": "https://data.mendeley.com/datasets/9gr9cn3bbn/1",
        "download_url": "https://data.mendeley.com/public-api/zip/9gr9cn3bbn/download/1",
        "archive_bytes": args.archive.stat().st_size,
        "archive_sha256": file_sha256(args.archive),
        "manifest_sha256": file_sha256(manifest),
        "seed": args.seed,
        "expression_mapping": EXPRESSION_LABELS,
        "subject_counts": dict(sorted(split_subject_counts.items())),
        "image_counts": dict(sorted(split_counts.items())),
        "class_counts": {
            split: {
                label: class_counts[(split, label)]
                for label in EXPRESSION_LABELS.values()
            }
            for split in ("train", "val", "test")
        },
        "total_subjects": len(selected),
        "total_images": len(rows),
        "subject_overlap": {
            "train_val": 0,
            "train_test": 0,
            "val_test": 0,
        },
    }
    args.evidence.write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(evidence, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
