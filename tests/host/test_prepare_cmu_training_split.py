import unittest

from tools.face_expression.prepare_cmu_training_split import split_subjects


class SubjectSplitTests(unittest.TestCase):
    def test_split_is_deterministic_and_disjoint(self):
        subjects = [f"person{index:02d}" for index in range(20)]
        first = split_subjects(subjects, 20260822)
        second = split_subjects(list(reversed(subjects)), 20260822)
        self.assertEqual(first, second)
        self.assertEqual(sum(value == "train" for value in first.values()), 14)
        self.assertEqual(sum(value == "val" for value in first.values()), 3)
        self.assertEqual(sum(value == "test" for value in first.values()), 3)
        self.assertEqual(set(first), set(subjects))

    def test_wrong_subject_count_is_rejected(self):
        with self.assertRaisesRegex(RuntimeError, "expected 20 subjects"):
            split_subjects(["a", "b"], 20260822)


if __name__ == "__main__":
    unittest.main()
