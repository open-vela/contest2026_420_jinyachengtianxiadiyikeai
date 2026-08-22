import unittest

import numpy as np

from tools.face_expression.evaluate_cmu_openvino import OPENVINO_LABELS, classify


class FakeClassifier:
    def __init__(self):
        self.blob = None

    def __call__(self, blob):
        self.blob = blob
        return np.asarray([[[[0.1]], [[0.6]], [[0.1]], [[0.1]], [[0.1]]]])


class OpenVinoFerTests(unittest.TestCase):
    def test_official_label_order(self):
        self.assertEqual(
            OPENVINO_LABELS,
            ("neutral", "happy", "sad", "surprised", "angry"),
        )

    def test_classifier_uses_bgr_nchw_64(self):
        classifier = FakeClassifier()
        probabilities = classify(
            classifier, np.zeros((112, 112, 3), dtype=np.uint8)
        )
        self.assertEqual(classifier.blob.shape, (1, 3, 64, 64))
        self.assertEqual(int(np.argmax(probabilities)), 1)


if __name__ == "__main__":
    unittest.main()
