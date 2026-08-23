import unittest

from tools.face_expression.calibrate_oof_expression_thresholds import collect_oof


class OofThresholdCalibrationTests(unittest.TestCase):
    def test_collects_selected_architecture_once_per_image(self):
        payload = {
            "fold_results": [
                {
                    "architecture": "resnet18",
                    "predictions": [
                        {
                            "subject": "V1",
                            "prepared": "val/happy/a.jpg",
                            "expected": "happy",
                            "probabilities": [0.9, 0.05, 0.03, 0.02],
                        }
                    ],
                },
                {
                    "architecture": "efficientnet_b0",
                    "predictions": [
                        {
                            "subject": "V2",
                            "prepared": "val/sad/b.jpg",
                            "expected": "sad",
                            "probabilities": [0.1, 0.1, 0.7, 0.1],
                        }
                    ],
                },
            ]
        }
        expected, probabilities, identities = collect_oof(payload, "resnet18")
        self.assertEqual(expected.tolist(), [0])
        self.assertEqual(probabilities.shape, (1, 4))
        self.assertEqual(identities, ["V1:val/happy/a.jpg"])

    def test_rejects_duplicate_oof_rows(self):
        row = {
            "subject": "V1",
            "prepared": "val/happy/a.jpg",
            "expected": "happy",
            "probabilities": [0.9, 0.05, 0.03, 0.02],
        }
        payload = {
            "fold_results": [
                {"architecture": "resnet18", "predictions": [row]},
                {"architecture": "resnet18", "predictions": [row]},
            ]
        }
        with self.assertRaises(RuntimeError):
            collect_oof(payload, "resnet18")


if __name__ == "__main__":
    unittest.main()
