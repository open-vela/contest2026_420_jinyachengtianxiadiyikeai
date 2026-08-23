"""Deterministic speech policy for expression-triggered companion events.

The vision pipeline supplies face observations. This module validates face
quality, aggregates multi-face scores, applies temporal stability and cooldown
rules, and emits a structured event. It performs no diagnosis and stores no
identity information.
"""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass, field
from typing import Mapping, Sequence


LABELS = (
    "angry",
    "disgust",
    "fearful",
    "happy",
    "neutral",
    "sad",
    "surprised",
)


@dataclass(frozen=True)
class FaceObservation:
    detector_score: float
    bbox_xywh: tuple[float, float, float, float]
    frame_width: int
    frame_height: int
    probabilities: Mapping[str, float]
    crop_valid: bool = True


@dataclass(frozen=True)
class PolicyConfig:
    stable_frames: int = 3
    detector_threshold: float = 0.60
    expression_threshold: float = 0.70
    minimum_face_side_px: float = 48.0
    minimum_face_area_ratio: float = 0.02
    minimum_aspect_ratio: float = 0.60
    maximum_aspect_ratio: float = 1.67
    minimum_visible_face_ratio: float = 0.85
    neutral_idle_seconds: float = 30.0
    single_emotion_cooldown_seconds: float = 120.0
    happy_cooldown_seconds: float = 60.0
    neutral_cooldown_seconds: float = 300.0
    group_cooldown_seconds: float = 300.0


@dataclass(frozen=True)
class SpeechEvent:
    category: str
    visible_expression: str | None
    face_count: int
    confidence: float | None
    prompt_hint: str
    probabilities: Mapping[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class FrameResult:
    state: str
    valid_face_count: int
    rejected_face_count: int
    candidate: str | None
    stable_count: int
    event: SpeechEvent | None


def _face_is_valid(face: FaceObservation, config: PolicyConfig) -> bool:
    if not face.crop_valid or face.detector_score < config.detector_threshold:
        return False
    if face.frame_width <= 0 or face.frame_height <= 0:
        return False
    x, y, width, height = face.bbox_xywh
    if width <= 0 or height <= 0:
        return False
    if min(width, height) < config.minimum_face_side_px:
        return False
    area_ratio = width * height / (face.frame_width * face.frame_height)
    if area_ratio < config.minimum_face_area_ratio:
        return False
    aspect_ratio = width / height
    if not config.minimum_aspect_ratio <= aspect_ratio <= config.maximum_aspect_ratio:
        return False
    visible_width = max(0.0, min(x + width, face.frame_width) - max(x, 0.0))
    visible_height = max(0.0, min(y + height, face.frame_height) - max(y, 0.0))
    if visible_width * visible_height / (width * height) < config.minimum_visible_face_ratio:
        return False
    values = [face.probabilities.get(label) for label in LABELS]
    if any(value is None or not math.isfinite(value) or value < 0 for value in values):
        return False
    probability_sum = sum(values)
    return 0.95 <= probability_sum <= 1.05


def median_probabilities(faces: Sequence[FaceObservation]) -> dict[str, float]:
    """Aggregate each class with the median across valid faces."""

    if not faces:
        raise ValueError("at least one face is required")
    return {
        label: statistics.median(face.probabilities[label] for face in faces)
        for label in LABELS
    }


class CompanionPolicy:
    """Stateful temporal filter and speaking policy."""

    def __init__(self, config: PolicyConfig | None = None) -> None:
        self.config = config or PolicyConfig()
        if self.config.stable_frames < 2:
            raise ValueError("stable_frames must be at least 2")
        self._candidate: str | None = None
        self._candidate_since: float | None = None
        self._stable_count = 0
        self._last_emitted: dict[str, float] = {}

    def _reset_candidate(self) -> None:
        self._candidate = None
        self._candidate_since = None
        self._stable_count = 0

    def _update_candidate(self, candidate: str, now: float) -> None:
        if candidate == self._candidate:
            self._stable_count += 1
            return
        self._candidate = candidate
        self._candidate_since = now
        self._stable_count = 1

    def _cooldown(self, category: str) -> float:
        if category.startswith("group_"):
            return self.config.group_cooldown_seconds
        if category == "happy":
            return self.config.happy_cooldown_seconds
        if category == "neutral":
            return self.config.neutral_cooldown_seconds
        return self.config.single_emotion_cooldown_seconds

    @staticmethod
    def _prompt(category: str) -> str:
        prompts = {
            "happy": "我看到画面里的笑容了。今天有什么开心的事想分享吗？",
            "neutral": "嗨，想随便聊聊今天发生的事吗？",
            "sad": "你看起来可能有些低落。愿意说说发生了什么吗？",
            "angry": "你好像有点不太轻松。要不要先聊聊刚才发生的事？",
            "fearful": "你看起来可能有些紧张。需要我陪你聊一会儿吗？",
            "disgust": "你好像对眼前的事情不太舒服。想说说原因吗？",
            "surprised": "你好像发现了什么意外的事。愿意和我分享吗？",
            "group_presence": "大家好，今天想一起聊点什么？",
            "group_happy": "看到大家都在笑。有什么好消息想一起庆祝吗？",
            "group_neutral": "大家好，要不要一起轻松聊几句？",
            "group_sad": "大家看起来有些安静。需要我陪大家聊聊吗？",
            "group_angry": "现场气氛好像有些紧张。要不要先缓一缓再聊？",
            "group_fearful": "大家好像有些紧张。需要我提供一点帮助吗？",
            "group_disgust": "大家似乎对眼前的情况不太舒服。要聊聊吗？",
            "group_surprised": "大家似乎遇到了意外的事。想一起说说吗？",
        }
        return prompts[category]

    def evaluate(self, faces: Sequence[FaceObservation], now: float) -> FrameResult:
        valid = [face for face in faces if _face_is_valid(face, self.config)]
        rejected = len(faces) - len(valid)
        if not valid:
            self._reset_candidate()
            state = "no_face" if not faces else "invalid_face"
            return FrameResult(state, 0, rejected, None, 0, None)

        scores = median_probabilities(valid)
        expression = max(scores, key=scores.get)
        confidence = scores[expression]
        top_labels = [max(LABELS, key=face.probabilities.get) for face in valid]
        strict_majority = top_labels.count(expression) > len(valid) / 2

        if len(valid) > 1:
            if strict_majority and confidence >= self.config.expression_threshold:
                category = f"group_{expression}"
            else:
                category = "group_presence"
        elif confidence >= self.config.expression_threshold:
            category = expression
        else:
            self._reset_candidate()
            return FrameResult("low_confidence", 1, rejected, None, 0, None)

        self._update_candidate(category, now)
        stable = self._stable_count >= self.config.stable_frames
        if category in ("neutral", "group_neutral"):
            stable = stable and self._candidate_since is not None and (
                now - self._candidate_since >= self.config.neutral_idle_seconds
            )

        last_emitted = self._last_emitted.get(category)
        cooldown_ready = last_emitted is None or now - last_emitted >= self._cooldown(category)
        event = None
        if stable and cooldown_ready:
            event = SpeechEvent(
                category=category,
                visible_expression=expression if category != "group_presence" else None,
                face_count=len(valid),
                confidence=confidence if category != "group_presence" else None,
                prompt_hint=self._prompt(category),
                probabilities=scores,
            )
            self._last_emitted[category] = now

        state = "group_face" if len(valid) > 1 else "single_face"
        return FrameResult(state, len(valid), rejected, category, self._stable_count, event)
