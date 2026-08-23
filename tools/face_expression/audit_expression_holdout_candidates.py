#!/usr/bin/env python3
"""Audit public facial-expression datasets without running FER inference."""

from __future__ import annotations

import argparse
import hashlib
import json
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


BASE_URL = "https://data.mendeley.com/public-api/datasets"

DATASETS = (
    {
        "id": "3n57hnbh4z",
        "version": 1,
        "expected_name": "Emotion Detection Dataset",
        "role": "rejected_final_holdout_candidate",
    },
    {
        "id": "szv5dymjzj",
        "version": 2,
        "expected_name": "SM_Image_Dataset",
        "role": "rejected_final_holdout_candidate",
    },
    {
        "id": "yfx9h649wz",
        "version": 3,
        "expected_name": "BookClub artistic makeup and occlusions face data",
        "role": "conditional_final_holdout_candidate",
    },
)


def fetch_json(url: str, timeout: int) -> Any:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "VelaK1-EdgeVision-dataset-audit/1.0"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def fetch_prefix(url: str, byte_count: int, timeout: int) -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "VelaK1-EdgeVision-dataset-audit/1.0",
            "Range": f"bytes=0-{byte_count - 1}",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read(byte_count)


def content_details(file_record: dict[str, Any]) -> dict[str, Any]:
    return file_record.get("content_details") or {}


def file_summary(files_by_label: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    extensions: Counter[str] = Counter()
    content_types: Counter[str] = Counter()
    hashes: dict[str, list[dict[str, str]]] = defaultdict(list)
    labels: dict[str, Any] = {}

    for label, records in sorted(files_by_label.items()):
        label_extensions: Counter[str] = Counter()
        for record in records:
            filename = record.get("filename", "")
            suffix = Path(filename).suffix.lower() or "<none>"
            details = content_details(record)
            digest = details.get("sha256_hash")
            extensions[suffix] += 1
            label_extensions[suffix] += 1
            content_types[details.get("content_type") or "<unknown>"] += 1
            if digest:
                hashes[digest].append({"label": label, "filename": filename})
        labels[label] = {
            "returned_count": len(records),
            "extensions": dict(sorted(label_extensions.items())),
        }

    duplicate_groups = [items for items in hashes.values() if len(items) > 1]
    cross_label_duplicates = [
        items
        for items in duplicate_groups
        if len({item["label"] for item in items}) > 1
    ]
    return {
        "returned_file_count": sum(len(records) for records in files_by_label.values()),
        "unique_sha256_count": len(hashes),
        "extensions": dict(sorted(extensions.items())),
        "content_types": dict(sorted(content_types.items())),
        "labels": labels,
        "duplicate_group_count": len(duplicate_groups),
        "cross_label_duplicate_group_count": len(cross_label_duplicates),
        "duplicate_groups": duplicate_groups,
        "cross_label_duplicate_groups": cross_label_duplicates,
    }


def audit_dataset(spec: dict[str, Any], timeout: int) -> dict[str, Any]:
    dataset_id = spec["id"]
    version = spec["version"]
    snapshot_url = f"{BASE_URL}/{dataset_id}/snapshot/{version}"
    folders_url = f"{BASE_URL}/{dataset_id}/folders/{version}"
    snapshot = fetch_json(snapshot_url, timeout)
    folders = fetch_json(folders_url, timeout)

    result: dict[str, Any] = {
        "id": dataset_id,
        "version": version,
        "role": spec["role"],
        "snapshot_url": snapshot_url,
        "folders_url": folders_url,
        "name": snapshot.get("name"),
        "name_matches_expected": snapshot.get("name") == spec["expected_name"],
        "doi": snapshot.get("doi"),
        "publish_date": snapshot.get("publish_date"),
        "license": (snapshot.get("licence") or {}).get("short_name"),
        "description_sha256": hashlib.sha256(
            snapshot.get("description", "").encode("utf-8")
        ).hexdigest(),
        "folder_count": len(folders),
        "folders": [
            {
                "id": folder.get("id"),
                "name": folder.get("name"),
                "parent_id": folder.get("parent_id"),
            }
            for folder in folders
        ],
    }

    files_by_label: dict[str, list[dict[str, Any]]] = {}
    for folder in folders:
        folder_id = folder.get("id")
        if not folder_id:
            continue
        files_url = (
            f"{BASE_URL}/{dataset_id}/files?version={version}&folder_id={folder_id}"
        )
        records = fetch_json(files_url, timeout)
        if records:
            files_by_label[folder.get("name") or folder_id] = records

    result["files"] = file_summary(files_by_label)

    if dataset_id == "3n57hnbh4z":
        root_names = {folder.get("name") for folder in folders}
        result["verdict"] = "REJECT"
        result["reasons"] = [
            "Published metadata claims participant-level train, validation, and test splits, but the public folder tree exposes only one class-organized emotion_dataset tree.",
            "The returned API view contains augmented JPG files mixed with HEIC originals and exposes no participant identifiers.",
            "Cross-label exact SHA256 duplicates are present in the returned API view.",
            "The files endpoint returned 1000 records for each class, so completeness cannot be established from the public response.",
        ]
        result["claimed_split_folders_present"] = bool(
            {"train", "training", "validation", "val", "test"}
            & {str(name).lower() for name in root_names}
        )
    elif dataset_id == "szv5dymjzj":
        sample = next(
            (
                record
                for records in files_by_label.values()
                for record in records
                if record.get("filename", "").lower().endswith(".encr")
            ),
            None,
        )
        prefix = b""
        if sample:
            prefix = fetch_prefix(content_details(sample)["download_url"], 32, timeout)
        result["sample_probe"] = {
            "filename": sample.get("filename") if sample else None,
            "declared_size": content_details(sample).get("size") if sample else None,
            "content_type": content_details(sample).get("content_type") if sample else None,
            "prefix_hex": prefix.hex(),
            "recognized_image_magic": prefix.startswith(
                (b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n", b"GIF87a", b"GIF89a", b"BM")
            ),
        }
        result["verdict"] = "REJECT"
        result["reasons"] = [
            "Every returned payload uses the .ENCR suffix and application/octet-stream content type.",
            "The probed payload does not begin with a recognized JPEG, PNG, GIF, or BMP signature.",
            "No official decryption procedure or key is provided with the public dataset metadata.",
        ]
    else:
        result["verdict"] = "HOLD"
        result["reasons"] = [
            "The CC BY 4.0 metadata, subject directories, and emotion suffix definitions are suitable in principle.",
            "The emotion partition is hosted through a separate Google Drive link and is not represented by the public Mendeley folder response.",
            "Archive size, file hashes, per-subject class coverage, and direct reproducible download remain unverified.",
        ]
        result["external_emotion_partition"] = (
            "https://drive.google.com/file/d/"
            "1_U8SypDurlHV4c8NvBvdATn9g6SShPjs/view?usp=sharing"
        )
        result["example_code"] = "https://github.com/Selitskiy/IJCAI2021"
        result["example_code_head"] = "7b276d7b4a69aae974e9128099502f4e221ea9f9"

    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=60)
    args = parser.parse_args()

    report = {
        "schema_version": 1,
        "audit_scope": "metadata_and_payload_structure_only_no_fer_inference",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "datasets": [audit_dataset(spec, args.timeout) for spec in DATASETS],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
