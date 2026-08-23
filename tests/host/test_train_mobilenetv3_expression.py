import unittest

from tools.face_expression.train_mobilenetv3_expression import (
    LABELS,
    INPUT_SIZE,
    confusion_metrics,
)


class ExpressionTrainingTests(unittest.TestCase):
    def test_label_order_is_frozen(self):
        self.assertEqual(LABELS, ("happy", "angry", "sad", "neutral"))
        self.assertEqual(INPUT_SIZE, 224)

    def test_perfect_metrics(self):
        metrics = confusion_metrics([0, 1, 2, 3], [0, 1, 2, 3])
        self.assertEqual(metrics["accuracy"], 1.0)
        self.assertEqual(metrics["macro_f1"], 1.0)

    def test_failed_class_is_visible(self):
        metrics = confusion_metrics([0, 1, 2, 3], [0, 0, 0, 0])
        self.assertEqual(metrics["per_class"]["angry"]["recall"], 0.0)
        self.assertEqual(metrics["per_class"]["happy"]["precision"], 0.25)


if __name__ == "__main__":
    unittest.main()
