from functools import lru_cache
import math
from pathlib import Path

import cv2
import numpy as np

import gestures
import lips


PORTRAIT = Path(__file__).resolve().parents[1] / 'examples' / 'dafeiyu.jpg'
MOUTH = (944, 708)
PERIOD = 3 * lips.FPS
SEQUENCE = ('wave', 'nod', 'idle', 'point_up', 'palms', 'think', 'emphasis', 'smile', 'idle', 'agree')
WITH_HANDS = ('wave', 'point_left', 'point_right', 'point_up', 'thumb', 'stop', 'agree', 'bye', *gestures.DOUBLE)


@lru_cache(maxsize=1)
def portrait():
    image = cv2.imdecode(np.fromfile(PORTRAIT, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None or image.shape[:2] != (540, 960):
        raise ValueError('请恢复仓库自带的 examples/dafeiyu.jpg')
    return cv2.resize(image, (1920, 1080), interpolation=cv2.INTER_CUBIC)


@lru_cache(maxsize=1)
def relaxed():
    image = portrait().copy()
    gestures.lower_arm(image)
    return image


def pose(index, motion):
    turn, step = divmod(index, PERIOD)
    if motion == 'auto':
        motion = SEQUENCE[turn % len(SEQUENCE)]
    seconds = step / lips.FPS

    def pulse(center, radius):
        phase = min(1, abs(seconds - center) / radius)
        return (1 + math.cos(math.pi * phase)) / 2

    horizontal = angle = 0.0
    vertical = 4 * math.sin(math.tau * seconds / 3)
    width = height = 1.0
    smile = 0.0
    if motion in ('nod', 'agree'):
        strength = pulse(0.52, 0.33) + 0.58 * pulse(1.15, 0.34)
        vertical += 28 * strength
        height -= 0.042 * strength
        if motion == 'agree':
            strength = pulse(1.77, 0.32)
            vertical += 19 * strength
            height -= 0.03 * strength
            smile = min(1, 2 * pulse(1.12, 0.93))
    elif motion == 'shake':
        swing = math.sin(2 * math.pi * (seconds - 0.15)) * pulse(1.12, 1.1)
        horizontal = 62 * swing
        angle = -2.4 * swing
    elif motion == 'think':
        angle = -6.5 * pulse(1.25, 1.24)
    elif motion == 'emphasis':
        strength = pulse(0.68, 0.65) - 0.13 * pulse(1.48, 0.32)
        width = height = 1 + 0.07 * strength
        vertical += 39 * strength
    elif motion in ('left', 'right'):
        lean = pulse(1.08, 1.06) * (1 if motion == 'left' else -1)
        angle = 4.3 * lean
        horizontal = -54 * lean
    elif motion in ('bow', 'bye'):
        strength = pulse(1.2, 1.12) if motion == 'bow' else pulse(2.08, 0.8)
        height -= 0.107 * strength
        vertical += 83 * strength
    elif motion in ('smile', 'side_smile', 'question_tilt', 'bounce'):
        strength = pulse(1.14, 1.08)
        if motion in ('smile', 'side_smile'):
            smile = min(1, 2.6 * strength)
        if motion == 'bounce':
            reaction = pulse(0.49, 0.28)
            recovery = pulse(0.88, 0.25)
            vertical -= 46 * reaction
            vertical += 24 * recovery
            width = 1 + 0.035 * strength
        elif motion == 'question_tilt':
            angle = 7 * strength - 3 * pulse(2.34, 0.45)
        elif motion == 'side_smile':
            angle = -4.3 * strength
        elif motion == 'smile':
            angle = 1.8 * strength
            vertical -= 10 * strength
    elif motion in ('wave', 'cheers', 'welcome', 'thumb'):
        angle = -2.1 * pulse(1.2, 1.18)
        smile = min(1, 2 * pulse(1.14, 0.56))
        if motion == 'cheers':
            vertical += 13 * math.sin(1.55 * math.tau * (seconds - 0.45)) * pulse(1.35, 1.25)
    elif motion in ('point_left', 'point_right'):
        angle = (3 if motion == 'point_left' else -3) * pulse(1.2, 1.15)
    elif motion == 'compare':
        angle = 3 * math.cos((seconds - 0.5) * math.tau / 1.5) * pulse(1.45, 1.4)
    vertical += abs(angle) * 4
    matrix = cv2.getRotationMatrix2D((880, 892), angle, 1)
    matrix[0, :2] *= width
    matrix[1, :2] *= height
    matrix[:, 2] = (960 + horizontal, 928 + vertical) - matrix[:, :2] @ (880, 892)
    return matrix, smile, gestures.arms(motion, seconds), motion in WITH_HANDS


def frame(index, openness, roundness, motion='auto', pip=False):
    matrix, smile, arms, active = pose(index, motion)
    canvas = (relaxed() if active or motion == 'auto' else portrait()).copy()
    for arm in arms:
        gestures.draw_arm(canvas, *arm)
    if openness > 0.09:
        lips.draw(canvas, MOUTH, openness, roundness)
    elif smile > 0.5:
        cv2.ellipse(canvas, (944, 704), (30, 12), -7, 0, 360, (222, 234, 248), -1, cv2.LINE_AA)
        cv2.ellipse(canvas, (944, 698), (21, 15), -7, 17, 163, (29, 36, 71), 5, cv2.LINE_AA)
    if pip and (active or motion == 'auto'):
        scale = 0.65 if motion in ('welcome', 'point_left', 'point_right', 'compare') else 0.74
        matrix[:, :2] *= scale
        matrix[:, 2] = (937, 660) + scale * (matrix[:, 2] - (960, 695))
        canvas = cv2.copyMakeBorder(canvas, 0, 440, 0, 0, cv2.BORDER_CONSTANT, value=(62, 48, 10))
        gestures.path(canvas, [(329, 534), (344, 526), (407, 516), (480, 521), (544, 501),
                               (612, 544), (633, 720), (309, 720)], '#252d49')
        gestures.path(canvas, [(397, 523), (481, 520), (527, 505), (576, 701), (375, 701)], '#fffcf4')
    return cv2.warpAffine(canvas, matrix, (1920, 1080), borderMode=cv2.BORDER_REPLICATE)
