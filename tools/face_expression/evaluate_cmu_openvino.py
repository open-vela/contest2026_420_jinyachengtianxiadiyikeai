#!/usr/bin/env python3
"""Evaluate Intel Open Model Zoo FER on the CC BY 4.0 CMU face set."""

from __future__ import annotations

import argparse
import json
import platform
import time
from pathlib import Path

import cv2 as cv
import numpy as np

try:
    from .evaluate_cmu_faces import CMU_LABELS, inventory_digest, parse_name, summarize
    from .run_reference import align, detect, file_sha256, make_detector
except ImportError:
    from evaluate_cmu_faces import CMU_LABELS, inventory_digest, parse_name, summarize
    from run_reference import align, detect, file_sha256, make_detector


OPENVINO_LABELS = ("neutral", "happy", "sad", "surprised", "angry")


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--yunet", required=True, type=Path)
    parser.add_argument("--model-xml", required=True, type=Path)
    parser.add_argument("--model-bin", required=True, type=Path)
    parser.add_argument("--archive-sha256", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--raw-output", required=True, type=Path)
    parser.add_argument("--score-threshold", type=float, default=0.60)
    parser.add_argument("--expression-threshold", type=float, default=0.70)
    parser.add_argument("--nms-threshold", type=float, default=0.30)
    parser.add_argument("--top-k", type=int, default=5000)
    return parser.parse_args()


def make_classifier(model_xml: Path, model_bin: Path):
    try:
        import openvino as ov
    except ImportError as error:
        raise RuntimeError(
            "OpenVINO Runtime is required for this host-only comparison"
        ) from error
    core = ov.Core()
    model = core.read_model(model=model_xml, weights=model_bin)
    compiled = core.compile_model(model, "CPU")
    output = compiled.output(0)

    def infer(blob: np.ndarray) -> np.ndarray:
        return np.asarray(compiled([blob])[output], dtype=np.float64)

    return infer


def classify(classifier, aligned: np.ndarray) -> np.ndarray:
    blob = cv.dnn.blobFromImage(
        aligned,
        scalefactor=1.0,
        size=(64, 64),
        mean=(0.0, 0.0, 0.0),
        swapRB=False,
        crop=False,
    )
    probabilities = np.asarray(classifier(blob), dtype=np.float64).reshape(-1)
    if probabilities.shape != (5,):
        raise RuntimeError(
            f"unexpected OpenVINO FER output shape: {probabilities.shape}"
        )
    return probabilities


def main() -> int:
    args = arguments()
    paths = sorted(path for path in args.dataset.rglob("*.pgm") if parse_name(path))
    if not paths:
        raise RuntimeError("no original-resolution CMU PGM samples found")

    detector = make_detector(args)
    classifier = make_classifier(args.model_xml, args.model_bin)
    records = []
    for index, path in enumerate(paths, start=1):
        metadata = parse_name(path)
        assert metadata is not None
        expected = metadata.pop("label")
        image = cv.imread(str(path), cv.IMREAD_COLOR)
        if image is None:
            raise RuntimeError(f"failed to decode {path.name}")
        start = time.perf_counter_ns()
        record = {
            "sample": path.name,
            "expected": expected,
            **metadata,
            "detected": False,
            "accepted": False,
            "predicted": None,
            "confidence": None,
            "detector_score": None,
            "correct": False,
        }
        try:
            face, face_count = detect(detector, image)
            aligned, _ = align(image, face)
            probabilities = classify(classifier, aligned)
            prediction_index = int(np.argmax(probabilities))
            predicted = OPENVINO_LABELS[prediction_index]
            confidence = float(probabilities[prediction_index])
            record.update(
                detected=True,
                accepted=confidence >= args.expression_threshold,
                predicted=predicted,
                confidence=round(confidence, 8),
                detector_score=round(float(face[14]), 8),
                face_count=int(face_count),
                probabilities={
                    label: round(float(probability), 8)
                    for label, probability in zip(OPENVINO_LABELS, probabilities)
                },
                correct=predicted == expected,
            )
        except RuntimeError as error:
            record["failure_reason"] = str(error)
        record["total_ms"] = round((time.perf_counter_ns() - start) / 1e6, 3)
        records.append(record)
        if index % 100 == 0:
            print(f"processed {index}/{len(paths)}", flush=True)

    raw = {
        "schema_version": 1,
        "dataset": "CMU Face Images",
        "classifier": "emotions-recognition-retail-0003 FP32",
        "samples": records,
    }
    args.raw_output.parent.mkdir(parents=True, exist_ok=True)
    args.raw_output.write_text(
        json.dumps(raw, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    output = {
        "schema_version": 1,
        "scope": "cmu_face_images_openvino_fer_cross_dataset_evaluation",
        "interpretation_boundary": (
            "Visible expression label evaluation only. No identity, mental-state, "
            "medical-state, or intent inference."
        ),
        "dataset": {
            "name": "CMU Face Images",
            "repository": "UCI Machine Learning Repository",
            "doi": "10.24432/C5JC79",
            "url": "https://archive.ics.uci.edu/dataset/124/cmu+face+images",
            "license": "CC BY 4.0",
            "archive_sha256": args.archive_sha256,
            "inventory_sha256": inventory_digest(paths, args.dataset),
            "original_resolution_samples": len(paths),
        },
        "runtime": {
            "python": platform.python_version(),
            "opencv": cv.__version__,
            "numpy": np.__version__,
            "platform": platform.platform(),
        },
        "configuration": {
            "detector_score_threshold": args.score_threshold,
            "expression_threshold": args.expression_threshold,
            "nms_threshold": args.nms_threshold,
            "top_k": args.top_k,
            "labels_present": list(CMU_LABELS),
            "classifier_labels": list(OPENVINO_LABELS),
            "color_order": "BGR",
            "classifier_input": [1, 3, 64, 64],
            "scale_selection": "original 128x120 images without _2 or _4 suffix",
        },
        "models": {
            "yunet_sha256": file_sha256(args.yunet),
            "openvino_xml_sha256": file_sha256(args.model_xml),
            "openvino_bin_sha256": file_sha256(args.model_bin),
            "source": (
                "https://github.com/openvinotoolkit/open_model_zoo/tree/"
                "master/models/intel/emotions-recognition-retail-0003"
            ),
            "license": "Apache-2.0",
        },
        "summary": summarize(records),
        "raw_result": {
            "filename": args.raw_output.name,
            "sha256": file_sha256(args.raw_output),
            "location": "external model cache, not committed",
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(output["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
