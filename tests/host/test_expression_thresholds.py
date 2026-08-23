import unittest

import numpy as np

from tools.face_expression.calibrate_expression_thresholds import select_threshold
from tools.face_expression.evaluate_frozen_expression_model import selective_metrics
from tools.face_expression.train_mobilenetv3_expression import LABELS


class ExpressionThresholdTests(unittest.TestCase):
    def test_calibration_selects_maximum_coverage_passing_threshold(self):
        expected = np.asarray([0, 0, 1, 0, 1])
        predicted = np.asarray([0, 0, 0, 0, 1])
        confidence = np.asarray([0.95, 0.90, 0.80, 0.70, 0.99])
        result = select_threshold(expected, predicted, confidence, 0, 0.75, 3)
        self.assertTrue(result["enabled"])
        self.assertEqual(result["threshold"], 0.7)
        self.assertEqual(result["accepted_validation_predictions"], 4)

    def test_calibration_disables_unsupported_class(self):
        expected = np.asarray([0, 1])
        predicted = np.asarray([0, 0])
        confidence = np.asarray([0.9, 0.8])
        result = select_threshold(expected, predicted, confidence, 0, 0.9, 2)
        self.assertFalse(result["enabled"])

    def test_selective_metrics_respects_disabled_class(self):
        thresholds = {
            "thresholds": {
                label: {
                    "enabled": label == "happy",
                    "threshold": 0.8 if label == "happy" else None,
                }
                for label in LABELS
            }
        }
        result = selective_metrics(
            np.asarray([0, 0, 1]),
            np.asarray([0, 0, 1]),
            np.asarray([0.9, 0.7, 0.95]),
            thresholds,
        )
        self.assertEqual(result["accepted_total"], 1)
        self.assertEqual(result["abstained_total"], 2)
        self.assertEqual(result["per_class"]["happy"]["selective_precision"], 1.0)


if __name__ == "__main__":
    unittest.main()
