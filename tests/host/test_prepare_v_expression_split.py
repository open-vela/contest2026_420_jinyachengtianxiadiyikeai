import unittest

from tools.face_expression.prepare_v_expression_split import (
    EXPRESSION_LABELS,
    index_selected_members,
    subject_split,
    validate_subjects,
)


class VExpressionPreparationTests(unittest.TestCase):
    def test_selects_only_requested_expressions(self):
        names = [
            f"folder/V0131_S002_L2_{code}_C7.jpg"
            for code in ("E01", "E02", "E03", "E04", "E05", "E06", "E07")
        ]
        selected = index_selected_members(names)
        self.assertEqual(set(selected), {"V0131"})
        self.assertEqual(set(selected["V0131"]), set(EXPRESSION_LABELS))

    def test_rejects_incomplete_subject(self):
        selected = {
            "V0131": {
                "E01": "a.jpg",
                "E02": "b.jpg",
                "E03": "c.jpg",
            }
        }
        with self.assertRaises(RuntimeError):
            validate_subjects(selected, expected_subjects=1)

    def test_subject_split_is_disjoint_and_deterministic(self):
        subjects = [f"V{index:04d}" for index in range(1, 11)]
        first = subject_split(subjects, seed=7, train_count=6, val_count=2)
        second = subject_split(subjects, seed=7, train_count=6, val_count=2)
        self.assertEqual(first, second)
        self.assertEqual(len(first), 10)
        self.assertEqual(list(first.values()).count("train"), 6)
        self.assertEqual(list(first.values()).count("val"), 2)
        self.assertEqual(list(first.values()).count("test"), 2)


if __name__ == "__main__":
    unittest.main()
