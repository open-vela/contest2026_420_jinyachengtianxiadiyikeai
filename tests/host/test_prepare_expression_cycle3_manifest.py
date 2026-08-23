import json
from pathlib import Path

import pytest

from tools.face_expression.prepare_expression_cycle3_manifest import (
    add_source_class_weights,
    canonical_rows_sha256,
    load_mutfer,
)


def test_weights_balance_each_source_and_label():
    rows = []
    for source, repeat in (("a", 1), ("b", 3)):
        for label in ("happy", "angry", "sad", "neutral"):
            rows.extend(
                {
                    "source": source,
                    "label": label,
                    "relative_path": f"{source}/{label}/{index}.jpg",
                }
                for index in range(repeat)
            )

    add_source_class_weights(rows)
    totals = {}
    for row in rows:
        key = (row["source"], row["label"])
        totals[key] = totals.get(key, 0.0) + row["sample_weight"]

    assert all(value == pytest.approx(0.125) for value in totals.values())
    assert sum(row["sample_weight"] for row in rows) == pytest.approx(1.0)


def test_manifest_hash_is_order_sensitive_and_stable():
    rows = [{"source": "a", "label": "happy"}, {"source": "b", "label": "sad"}]
    assert canonical_rows_sha256(rows) == canonical_rows_sha256(rows)
    assert canonical_rows_sha256(rows) != canonical_rows_sha256(list(reversed(rows)))


def test_mutfer_requires_no_inference_record(tmp_path: Path):
    record = {
        "expression_inference_executed": True,
        "rows": [],
    }
    path = tmp_path / "alignment.json"
    path.write_text(json.dumps(record), encoding="utf-8")

    with pytest.raises(ValueError, match="no expression inference"):
        load_mutfer(path, tmp_path)
