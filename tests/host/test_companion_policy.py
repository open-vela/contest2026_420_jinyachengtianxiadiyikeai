import unittest

from app.companion.decision_policy import (
    LABELS,
    CompanionPolicy,
    FaceObservation,
    PolicyConfig,
    median_probabilities,
)


def face(label="happy", confidence=0.9, *, detector_score=0.9,
         bbox=(100.0, 80.0, 160.0, 180.0), crop_valid=True):
    remainder = (1.0 - confidence) / (len(LABELS) - 1)
    probabilities = {name: remainder for name in LABELS}
    probabilities[label] = confidence
    return FaceObservation(
        detector_score=detector_score,
        bbox_xywh=bbox,
        frame_width=640,
        frame_height=480,
        probabilities=probabilities,
        crop_valid=crop_valid,
    )


class CompanionPolicyTests(unittest.TestCase):
    def setUp(self):
        self.policy = CompanionPolicy(PolicyConfig(
            stable_frames=3,
            neutral_idle_seconds=5,
            happy_cooldown_seconds=10,
            neutral_cooldown_seconds=20,
            group_cooldown_seconds=30,
        ))

    def test_no_face_is_silent(self):
        result = self.policy.evaluate([], 0)
        self.assertEqual(result.state, "no_face")
        self.assertIsNone(result.event)

    def test_small_or_invalid_face_is_silent(self):
        result = self.policy.evaluate([
            face(bbox=(10, 10, 30, 30)), face(crop_valid=False)
        ], 0)
        self.assertEqual(result.state, "invalid_face")
        self.assertEqual(result.rejected_face_count, 2)
        self.assertIsNone(result.event)

    def test_slight_clipping_passes_and_heavy_clipping_is_silent(self):
        slight = self.policy.evaluate([face(bbox=(-20, 80, 160, 180))], 0)
        self.assertEqual(slight.state, "single_face")
        heavy = self.policy.evaluate([face(bbox=(-40, 80, 160, 180))], 0.1)
        self.assertEqual(heavy.state, "invalid_face")
        self.assertIsNone(heavy.event)

    def test_three_equal_frames_are_required(self):
        self.assertIsNone(self.policy.evaluate([face()], 0).event)
        self.assertIsNone(self.policy.evaluate([face()], 0.1).event)
        event = self.policy.evaluate([face()], 0.2).event
        self.assertEqual(event.category, "happy")

    def test_change_resets_stability_counter(self):
        self.policy.evaluate([face("happy")], 0)
        self.policy.evaluate([face("happy")], 0.1)
        changed = self.policy.evaluate([face("sad")], 0.2)
        self.assertEqual(changed.stable_count, 1)
        self.assertIsNone(changed.event)

    def test_same_category_obeys_cooldown(self):
        for timestamp in (0, 0.1, 0.2):
            result = self.policy.evaluate([face()], timestamp)
        self.assertIsNotNone(result.event)
        self.assertIsNone(self.policy.evaluate([face()], 5).event)
        self.assertIsNotNone(self.policy.evaluate([face()], 11).event)

    def test_neutral_waits_for_idle_period(self):
        for timestamp in (0, 1, 2, 4):
            result = self.policy.evaluate([face("neutral")], timestamp)
        self.assertIsNone(result.event)
        result = self.policy.evaluate([face("neutral")], 5)
        self.assertEqual(result.event.category, "neutral")

    def test_multi_face_uses_per_class_median(self):
        faces = [face("happy", 0.95), face("happy", 0.75), face("sad", 0.80)]
        scores = median_probabilities(faces)
        self.assertAlmostEqual(scores["happy"], 0.75)
        for timestamp in (0, 0.1, 0.2):
            result = self.policy.evaluate(faces, timestamp)
        self.assertEqual(result.event.category, "group_happy")
        self.assertEqual(result.event.face_count, 3)

    def test_multi_face_disagreement_uses_group_greeting(self):
        faces = [face("happy", 0.9), face("sad", 0.9)]
        for timestamp in (0, 0.1, 0.2):
            result = self.policy.evaluate(faces, timestamp)
        self.assertEqual(result.event.category, "group_presence")
        self.assertIsNone(result.event.visible_expression)

    def test_low_expression_confidence_is_silent_for_one_face(self):
        result = self.policy.evaluate([face("happy", 0.4)], 0)
        self.assertEqual(result.state, "low_confidence")
        self.assertIsNone(result.event)


if __name__ == "__main__":
    unittest.main()
