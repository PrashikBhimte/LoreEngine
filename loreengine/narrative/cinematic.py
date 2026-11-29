"""Validated camera tracks and deterministic sampling."""

from bisect import bisect_right
from dataclasses import dataclass
from math import isfinite


def _number(value, minimum, maximum, label):
    if type(value) not in (int, float) or not minimum <= value <= maximum:
        raise ValueError(f"{label} must be between {minimum} and {maximum}")
    return float(value)


def _vector(value, label, limit):
    if not isinstance(value, (tuple, list)) or len(value) != 3:
        raise ValueError(f"{label} requires three values")
    return tuple(_number(item, -limit, limit, label) for item in value)


@dataclass(frozen=True)
class Track:
    duration: float
    frames: tuple
    cues: tuple

    @classmethod
    def parse(cls, value):
        if not isinstance(value, dict):
            raise ValueError("sequence must be an object")
        duration = _number(value.get("duration"), 0.05, 600, "sequence duration")
        frames, cues = value.get("frames"), value.get("cues", [])
        if not isinstance(frames, list) or not 2 <= len(frames) <= 200:
            raise ValueError("sequence needs two to 200 keyframes")
        if not isinstance(cues, list) or len(cues) > 200:
            raise ValueError("sequence has too many cues or invalid cues")
        parsed_frames, parsed_cues = [], []
        for frame in frames:
            if not isinstance(frame, dict):
                raise ValueError("invalid keyframe")
            time = _number(frame.get("time"), 0, duration, "keyframe time")
            if parsed_frames and time <= parsed_frames[-1][0]:
                raise ValueError("keyframe times must be strictly increasing")
            parsed_frames.append((time, _vector(frame.get("position"), "position", 10000),
                                  _vector(frame.get("hpr"), "heading, pitch and roll", 360)))
        for cue in cues:
            if not isinstance(cue, dict):
                raise ValueError("invalid subtitle cue")
            start = _number(cue.get("start"), 0, duration, "subtitle start")
            end = _number(cue.get("end"), 0, duration, "subtitle end")
            caption = cue.get("text")
            if end <= start or not isinstance(caption, str) or not caption.strip() or len(caption) > 180:
                raise ValueError("subtitle needs text and a positive time range")
            if parsed_cues and start < parsed_cues[-1][1]:
                raise ValueError("subtitle cues must be sorted and cannot overlap")
            parsed_cues.append((start, end, caption))
        return cls(duration, tuple(parsed_frames), tuple(parsed_cues))

    def sample(self, time):
        if not isfinite(time):
            raise ValueError("invalid cinematic time")
        index = bisect_right(self.frames, time, key=lambda frame: frame[0])
        if index == 0:
            _, position, hpr = self.frames[0]
        elif index == len(self.frames):
            _, position, hpr = self.frames[-1]
        else:
            start, origin, facing = self.frames[index - 1]
            end, target, direction = self.frames[index]
            ratio = (time - start) / (end - start)
            position = tuple(a + (b - a) * ratio for a, b in zip(origin, target))
            hpr = tuple(a + ((b - a + 180) % 360 - 180) * ratio for a, b in zip(facing, direction))
        text = next((caption for start, end, caption in self.cues if start <= time < end), "")
        return position, hpr, text
