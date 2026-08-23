import sys
import unittest
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "face_expression"))

from align_mutfer_holdout import face_geometry_status  # noqa: E402


def face(x=50, y=40, width=100, height=120):
    landmarks = [75, 75, 125, 75, 100, 100, 80, 130, 120, 130]
    return np.array([x, y, width, height, *landmarks, 0.9], dtype=np.float64)


class FaceGeometryStatusTest(unittest.TestCase):
    def test_valid_face(self):
        self.assertEqual(face_geometry_status(face(), 200, 200), "valid")

    def test_accepts_slightly_clipped_bbox(self):
        self.assertEqual(
            face_geometry_status(face(x=-10, width=100), 200, 200),
            "valid",
        )

    def test_rejects_heavily_clipped_bbox(self):
        self.assertEqual(
            face_geometry_status(face(x=-20, width=100), 200, 200),
            "face_too_cropped",
        )

    def test_rejects_small_side(self):
        self.assertEqual(
            face_geometry_status(face(width=40, height=40), 200, 200),
            "face_too_small",
        )

    def test_rejects_small_area(self):
        self.assertEqual(
            face_geometry_status(face(width=60, height=60), 1000, 1000),
            "face_area_too_small",
        )

    def test_rejects_bad_aspect_ratio(self):
        self.assertEqual(
            face_geometry_status(face(width=50, height=150), 200, 200),
            "invalid_aspect_ratio",
        )


if __name__ == "__main__":
    unittest.main()
