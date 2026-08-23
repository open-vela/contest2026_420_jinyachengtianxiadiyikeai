#!/usr/bin/env python3
"""Prepare a deterministic, external-only MUTFER2024 holdout."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image


DATASET_ID = "vxtwysdsjw"
DATASET_VERSION = 2
DATASET_DOI = "10.17632/vxtwysdsjw.2"
DATASET_URL = "https://data.mendeley.com/datasets/vxtwysdsjw/2"
API_ROOT = "https://data.mendeley.com/public-api"
LICENSE = "CC BY 4.0"
SELECTED_CLASSES = ("Angry", "Happy", "Neutral", "Sad")
LABELS = {name: name.lower() for name in SELECTED_CLASSES}
REQUEST_HEADERS = {
    "Accept": "application/vnd.mendeley-public-dataset.1+json",
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) VelaK1-Evidence-Collector/1.0",
}


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--per-class", type=int, default=72)
    parser.add_argument("--seed", type=int, default=20260823)
    parser.add_argument("--workers", type=int, default=8)
    return parser.parse_args()


def fetch_json(url: str) -> object:
    request = urllib.request.Request(url, headers=REQUEST_HEADERS)
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def select_files(
    files: list[dict],
    count: int,
    seed: int,
    excluded_hashes: set[str] | None = None,
) -> list[dict]:
    if count <= 0:
        raise ValueError("count must be positive")
    if len(files) < count:
        raise ValueError(f"requested {count} files from only {len(files)}")
    excluded_hashes = excluded_hashes if excluded_hashes is not None else set()
    ordered = sorted(files, key=lambda item: (item["filename"], item["id"]))
    random.Random(seed).shuffle(ordered)
    selected = []
    for item in ordered:
        digest = item["content_details"]["sha256_hash"]
        if digest in excluded_hashes:
            continue
        selected.append(item)
        excluded_hashes.add(digest)
        if len(selected) == count:
            break
    if len(selected) != count:
        raise RuntimeError(f"found only {len(selected)} unique files for {count} slots")
    return sorted(selected, key=lambda item: (item["filename"], item["id"]))


def image_size(path: Path) -> tuple[int, int]:
    with Image.open(path) as image:
        image.verify()
    with Image.open(path) as image:
        return image.size


def download_one(item: dict, label: str, output: Path) -> dict:
    details = item["content_details"]
    destination = output / label / item["filename"]
    destination.parent.mkdir(parents=True, exist_ok=True)
    expected = details["sha256_hash"]
    if destination.is_file() and sha256_file(destination) == expected:
        pass
    else:
        request = urllib.request.Request(
            details["download_url"], headers={"User-Agent": REQUEST_HEADERS["User-Agent"]}
        )
        with urllib.request.urlopen(request, timeout=120) as response:
            data = response.read()
        actual = sha256_bytes(data)
        if actual != expected:
            raise RuntimeError(
                f"SHA256 mismatch for {item['filename']}: {actual} != {expected}"
            )
        destination.write_bytes(data)
    width, height = image_size(destination)
    return {
        "label": label,
        "filename": item["filename"],
        "mendeley_file_id": item["id"],
        "bytes": destination.stat().st_size,
        "width": width,
        "height": height,
        "sha256": expected,
        "download_url": details["download_url"],
        "cache_relative_path": f"mutfer2024/external-final-test/{label}/{item['filename']}",
        "state": "verified",
        "role": "external-final-test-closed",
    }


def main() -> int:
    args = arguments()
    args.output.mkdir(parents=True, exist_ok=True)
    args.evidence.parent.mkdir(parents=True, exist_ok=True)

    snapshot = fetch_json(
        f"{API_ROOT}/datasets/{DATASET_ID}/snapshot/{DATASET_VERSION}"
    )
    folders = fetch_json(
        f"{API_ROOT}/datasets/{DATASET_ID}/folders/{DATASET_VERSION}"
    )
    folder_by_name = {item["name"]: item for item in folders}
    missing = sorted(set(SELECTED_CLASSES) - set(folder_by_name))
    if missing:
        raise RuntimeError(f"missing expected folders: {missing}")

    work = []
    selected_hashes: set[str] = set()
    source_counts = {}
    for class_index, class_name in enumerate(SELECTED_CLASSES):
        folder = folder_by_name[class_name]
        files = fetch_json(
            f"{API_ROOT}/datasets/{DATASET_ID}/files"
            f"?folder_id={folder['id']}&version={DATASET_VERSION}"
        )
        source_counts[class_name] = len(files)
        chosen = select_files(
            files,
            count=args.per_class,
            seed=args.seed + class_index * 1009,
            excluded_hashes=selected_hashes,
        )
        work.extend((item, LABELS[class_name]) for item in chosen)

    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        rows = list(
            executor.map(
                lambda pair: download_one(pair[0], pair[1], args.output), work
            )
        )
    rows.sort(key=lambda row: (row["label"], row["filename"]))

    hashes = [row["sha256"] for row in rows]
    duplicate_hashes = sorted(
        digest for digest, count in Counter(hashes).items() if count > 1
    )
    manifest = {
        "schema_version": 1,
        "dataset": snapshot["name"],
        "dataset_id": DATASET_ID,
        "version": DATASET_VERSION,
        "doi": DATASET_DOI,
        "source_url": DATASET_URL,
        "license": LICENSE,
        "publisher_claimed_images": 13032,
        "api_visible_source_counts": source_counts,
        "selection_seed": args.seed,
        "selection_method": "fixed-seed sample without replacement per class",
        "role": "external-final-test-closed",
        "development_use_forbidden": True,
        "identity_metadata_available": False,
        "identity_disjointness_claimed": False,
        "class_counts": dict(sorted(Counter(row["label"] for row in rows).items())),
        "total_images": len(rows),
        "total_bytes": sum(row["bytes"] for row in rows),
        "exact_duplicate_sha256_count": len(duplicate_hashes),
        "exact_duplicate_sha256": duplicate_hashes,
        "files": rows,
    }
    args.evidence.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({key: value for key, value in manifest.items() if key != "files"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
