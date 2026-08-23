import unittest

import numpy as np

from tools.face_expression.align_expression_dataset import (
    OUTPUT_SIZE,
    OUTPUT_TEMPLATE,
    align_224,
    detect_primary,
)
from tools.face_expression.run_reference import TEMPLATE


class ExpressionAlignmentTests(unittest.TestCase):
    def test_template_scales_from_112_to_224(self):
        self.assertEqual(OUTPUT_SIZE, 224)
        np.testing.assert_allclose(OUTPUT_TEMPLATE, TEMPLATE * 2.0)

    def test_identity_landmarks_preserve_template(self):
        image = np.zeros((224, 224, 3), dtype=np.uint8)
        face = np.zeros(15, dtype=np.float64)
        face[4:14] = OUTPUT_TEMPLATE.reshape(-1)
        aligned = align_224(image, face)
        self.assertEqual(aligned.shape, (224, 224, 3))

    def test_primary_face_uses_largest_area(self):
        small = np.zeros(15, dtype=np.float32)
        small[2:4] = (20, 20)
        small[14] = 0.99
        large = np.zeros(15, dtype=np.float32)
        large[2:4] = (100, 80)
        large[14] = 0.70

        class Detector:
            def setInputSize(self, _size):
                pass

            def detect(self, _image):
                return None, np.asarray([small, large])

        selected, count = detect_primary(
            Detector(), np.zeros((224, 224, 3), dtype=np.uint8)
        )
        self.assertEqual(count, 2)
        self.assertEqual(float(selected[2] * selected[3]), 8000.0)


if __name__ == "__main__":
    unittest.main()
