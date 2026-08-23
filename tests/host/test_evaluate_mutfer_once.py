import unittest

from tools.face_expression.evaluate_mutfer_once import end_to_end_metrics, selective_metrics


class MutferMetricsTest(unittest.TestCase):
    def test_quality_rejection_counts_as_false_negative(self):
        rows = [
            {"label": "happy", "prediction": "happy"},
            {"label": "angry", "prediction": "angry"},
            {"label": "sad", "prediction": "sad"},
            {"label": "neutral", "prediction": None},
        ]
        metrics = end_to_end_metrics(rows)
        self.assertEqual(metrics["confusion"][3][4], 1)
        self.assertEqual(metrics["per_class"]["neutral"]["recall"], 0.0)
        self.assertEqual(metrics["accuracy"], 0.75)

    def test_selective_metrics_uses_frozen_class_threshold(self):
        rows = [
            {"label": "happy", "prediction": "happy", "confidence": 0.8},
            {"label": "sad", "prediction": "happy", "confidence": 0.7},
            {"label": "angry", "prediction": None, "confidence": None},
        ]
        thresholds = {
            "thresholds": {
                label: {"enabled": True, "threshold": 0.75}
                for label in ("happy", "angry", "sad", "neutral")
            }
        }
        result = selective_metrics(rows, thresholds)
        self.assertEqual(result["per_class"]["happy"]["accepted"], 1)
        self.assertEqual(result["per_class"]["happy"]["selective_precision"], 1.0)


if __name__ == "__main__":
    unittest.main()
