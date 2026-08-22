#!/usr/bin/env python3
"""Produce a deterministic structural audit for one or more ONNX models."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

import onnx
from onnx import TensorProto, numpy_helper, shape_inference


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def dimension_value(dimension: onnx.TensorShapeProto.Dimension) -> int | str:
    if dimension.HasField("dim_value"):
        return dimension.dim_value
    if dimension.HasField("dim_param"):
        return dimension.dim_param
    return "unknown"


def value_info(value: onnx.ValueInfoProto) -> dict[str, Any]:
    tensor_type = value.type.tensor_type
    return {
        "name": value.name,
        "element_type": TensorProto.DataType.Name(tensor_type.elem_type),
        "shape": [dimension_value(item) for item in tensor_type.shape.dim],
    }


def audit(path: Path) -> dict[str, Any]:
    model = onnx.load(path, load_external_data=False)
    onnx.checker.check_model(model)
    inferred = shape_inference.infer_shapes(model)

    initializer_names = {item.name for item in inferred.graph.initializer}
    graph_inputs = [
        value_info(item)
        for item in inferred.graph.input
        if item.name not in initializer_names
    ]
    graph_outputs = [value_info(item) for item in inferred.graph.output]

    operator_counts = Counter(node.op_type for node in inferred.graph.node)
    domain_counts = Counter(node.domain or "ai.onnx" for node in inferred.graph.node)
    initializer_types: Counter[str] = Counter()
    initializer_elements = 0
    initializer_bytes = 0
    largest_initializers: list[dict[str, Any]] = []

    for item in inferred.graph.initializer:
        array = numpy_helper.to_array(item)
        elements = math.prod(item.dims) if item.dims else 1
        initializer_elements += elements
        initializer_bytes += array.nbytes
        type_name = TensorProto.DataType.Name(item.data_type)
        initializer_types[type_name] += 1
        largest_initializers.append(
            {
                "name": item.name,
                "shape": list(item.dims),
                "element_type": type_name,
                "elements": elements,
                "bytes": array.nbytes,
            }
        )

    largest_initializers.sort(key=lambda item: (-item["bytes"], item["name"]))
    dynamic_dimensions = sorted(
        {
            str(dimension)
            for value in graph_inputs + graph_outputs
            for dimension in value["shape"]
            if not isinstance(dimension, int)
        }
    )

    return {
        "path": str(path),
        "filename": path.name,
        "size_bytes": path.stat().st_size,
        "sha256": sha256(path),
        "ir_version": inferred.ir_version,
        "producer_name": inferred.producer_name,
        "producer_version": inferred.producer_version,
        "opsets": [
            {"domain": item.domain or "ai.onnx", "version": item.version}
            for item in inferred.opset_import
        ],
        "checker": "PASS",
        "graph": {
            "name": inferred.graph.name,
            "inputs": graph_inputs,
            "outputs": graph_outputs,
            "dynamic_dimensions": dynamic_dimensions,
            "node_count": len(inferred.graph.node),
            "operator_counts": dict(sorted(operator_counts.items())),
            "domain_counts": dict(sorted(domain_counts.items())),
            "initializer_count": len(inferred.graph.initializer),
            "initializer_elements": initializer_elements,
            "initializer_bytes": initializer_bytes,
            "initializer_type_counts": dict(sorted(initializer_types.items())),
            "largest_initializers": largest_initializers[:10],
            "inferred_value_info_count": len(inferred.graph.value_info),
        },
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("models", nargs="+", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report = {
        "schema_version": 1,
        "onnx_version": onnx.__version__,
        "models": [audit(path.resolve()) for path in args.models],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps({"output": str(args.output), "models": len(report["models"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
