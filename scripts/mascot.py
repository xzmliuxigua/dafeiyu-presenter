from functools import lru_cache
import math
from pathlib import Path

import cv2
import numpy as np

import lips


PORTRAIT = Path(__file__).resolve().parents[1] / 'examples' / 'dafeiyu.jpg'
LEFT, TOP = 80, 26
MOUTH = (944, 708)


@lru_cache(maxsize=1)
def portrait():
    image = cv2.imdecode(np.fromfile(PORTRAIT, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None or image.shape[:2] != (540, 960):
        raise ValueError('请恢复仓库自带的 examples/dafeiyu.jpg')
    image = cv2.resize(image, (1920, 1080), interpolation=cv2.INTER_CUBIC)
    return cv2.copyMakeBorder(image, TOP * 2, 0, LEFT, 0, cv2.BORDER_REPLICATE)


def frame(index, openness, roundness):
    offset = round(4 * math.sin(1.8 * index / lips.FPS))
    start = TOP - offset
    canvas = portrait()[start:start + 1080, :1920].copy()
    if openness > 0.09:
        center = (MOUTH[0] + LEFT, MOUTH[1] + TOP + offset)
        lips.draw(canvas, center, openness, roundness)
    return canvas
