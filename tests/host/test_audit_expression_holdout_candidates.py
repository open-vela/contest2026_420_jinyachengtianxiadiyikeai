from tools.face_expression.audit_expression_holdout_candidates import file_summary


def record(filename: str, digest: str, content_type: str = "image/jpeg"):
    return {
        "filename": filename,
        "content_details": {
            "sha256_hash": digest,
            "content_type": content_type,
        },
    }


def test_file_summary_finds_cross_label_duplicates():
    summary = file_summary(
        {
            "Angry": [record("a.jpg", "same"), record("b.jpg", "angry-only")],
            "Sad": [record("c.jpg", "same")],
        }
    )

    assert summary["returned_file_count"] == 3
    assert summary["unique_sha256_count"] == 2
    assert summary["duplicate_group_count"] == 1
    assert summary["cross_label_duplicate_group_count"] == 1
    assert summary["cross_label_duplicate_groups"] == [
        [
            {"label": "Angry", "filename": "a.jpg"},
            {"label": "Sad", "filename": "c.jpg"},
        ]
    ]


def test_file_summary_keeps_class_internal_duplicates_separate():
    summary = file_summary(
        {
            "Happy": [
                record("a.ENCR", "same", "application/octet-stream"),
                record("b.ENCR", "same", "application/octet-stream"),
            ]
        }
    )

    assert summary["extensions"] == {".encr": 2}
    assert summary["content_types"] == {"application/octet-stream": 2}
    assert summary["duplicate_group_count"] == 1
    assert summary["cross_label_duplicate_group_count"] == 0
