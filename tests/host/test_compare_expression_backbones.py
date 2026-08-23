import unittest

from tools.face_expression.compare_expression_backbones import (
    grouped_folds,
    select_architecture,
)


class ExpressionBackboneComparisonTests(unittest.TestCase):
    def test_grouped_folds_are_disjoint_complete_and_deterministic(self):
        subjects = [f"V{index:04d}" for index in range(12)]
        first = grouped_folds(subjects, folds=3, seed=7)
        second = grouped_folds(list(reversed(subjects)), folds=3, seed=7)
        self.assertEqual(first, second)
        self.assertEqual([len(fold) for fold in first], [4, 4, 4])
        self.assertEqual(set.union(*first), set(subjects))
        self.assertFalse(first[0] & first[1])
        self.assertFalse(first[0] & first[2])
        self.assertFalse(first[1] & first[2])

    def test_selection_prefers_small_model_inside_tolerance(self):
        aggregates = {
            "large": {"mean_macro_f1": 0.70, "parameter_count": 10_000_000},
            "small": {"mean_macro_f1": 0.685, "parameter_count": 2_000_000},
            "weak": {"mean_macro_f1": 0.60, "parameter_count": 1_000_000},
        }
        self.assertEqual(select_architecture(aggregates), "small")

    def test_selection_keeps_clear_metric_winner(self):
        aggregates = {
            "large": {"mean_macro_f1": 0.71, "parameter_count": 10_000_000},
            "small": {"mean_macro_f1": 0.68, "parameter_count": 2_000_000},
        }
        self.assertEqual(select_architecture(aggregates), "large")


if __name__ == "__main__":
    unittest.main()
