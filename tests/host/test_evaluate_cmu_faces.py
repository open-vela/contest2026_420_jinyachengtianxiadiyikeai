import unittest
from pathlib import Path

import numpy as np

from tools.face_expression.evaluate_cmu_faces import (
    FERPLUS_LABELS,
    classify_ferplus,
    parse_name,
)


class FakeFerPlusNetwork:
    def setInput(self, blob):
        self.blob = blob

    def forward(self):
        return np.asarray([[0.0, 4.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]])


class CmuFilenameParserTests(unittest.TestCase):
    def test_original_resolution_name(self):
        parsed = parse_name(Path("an2i_left_happy_sunglasses.pgm"))
        self.assertEqual(parsed["subject"], "an2i")
        self.assertEqual(parsed["pose"], "left")
        self.assertEqual(parsed["label"], "happy")
        self.assertEqual(parsed["eyes"], "sunglasses")

    def test_reduced_resolution_is_excluded(self):
        self.assertIsNone(parse_name(Path("an2i_left_happy_open_2.pgm")))

    def test_bad_file_is_excluded(self):
        self.assertIsNone(parse_name(Path("an2i_left_happy_open.bad")))

    def test_ferplus_official_label_order_and_input_shape(self):
        network = FakeFerPlusNetwork()
        probabilities = classify_ferplus(
            network, np.zeros((112, 112, 3), dtype=np.uint8)
        )
        self.assertEqual(FERPLUS_LABELS[1], "happy")
        self.assertEqual(network.blob.shape, (1, 1, 64, 64))
        self.assertEqual(int(np.argmax(probabilities)), 1)


if __name__ == "__main__":
    unittest.main()
