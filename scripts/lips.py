import cv2
import numpy as np


FPS = 24
RATE = 48000
INITIAL_CENTER = (945, 706)
MOUTH_RADIUS = (95, 44)
KERNEL = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 7))


def features(pcm):
    samples = np.frombuffer(pcm, dtype='<i2').astype(np.float32) / 32768
    if not samples.size:
        raise ValueError('没有可用的旁白音频')
    hop = RATE // FPS
    count = (samples.size + hop - 1) // hop
    margin = (RATE // 20 - hop) // 2
    padded = np.pad(samples, (margin, margin + count * hop - samples.size))
    windows = np.lib.stride_tricks.sliding_window_view(padded, hop + 2 * margin)[::hop]
    levels = np.sqrt(np.mean(windows * windows, axis=1))
    crossings = np.mean(np.diff(np.signbit(windows), axis=1), axis=1)
    active = levels[levels > 0.008]
    scale = max(0.05, np.percentile(active, 95)) if active.size > 20 else 0.12
    previous = 0.0
    for index, target in enumerate(np.minimum(levels / scale, 1.25)):
        target = float(target) if target >= 0.16 else 0.0
        previous += (0.65 if target > previous else 0.45) * (target - previous)
        levels[index] = min(1.0, previous * 1.27)
    return levels, np.clip(1.0 - 3.0 * crossings, 0, 0.85)


def validate_center(center, width, height):
    center_x, center_y = center
    margin_x, margin_y = MOUTH_RADIUS[0] + 5, MOUTH_RADIUS[1] + 5
    if not (margin_x <= center_x <= width - margin_x and margin_y <= center_y <= height - margin_y):
        raise ValueError(f'嘴部中心距左右边缘至少 {margin_x} 像素，距上下边缘至少 {margin_y} 像素')


def skin_visible(frame, center):
    center_x, center_y = center
    hits = 0
    for offset_x, offset_y in ((0, -30), (-46, 0), (46, 0)):
        blue, green, red = map(int, frame[center_y + offset_y, center_x + offset_x])
        hits += red > 195 and green > 175 and blue > 155 and red >= blue + 5
    return hits >= 2


def locate(frame, previous):
    area = cv2.cvtColor(frame[620:790, 754:1154], cv2.COLOR_BGR2GRAY)
    mask = cv2.morphologyEx((area < 164).astype('uint8'), cv2.MORPH_CLOSE, KERNEL)
    best, best_score = None, 116
    for left, top, width, height, pixels in cv2.connectedComponentsWithStats(mask, 8)[2][1:]:
        if not 10 <= width <= 106 or not 3 <= height <= 59 or pixels < 31 or top <= 1:
            continue
        center_x, center_y = 754 + int(left + width / 2), 620 + int(top + height / 2)
        score = (abs(center_x - previous[0]) * 0.64 + abs(center_y - previous[1])
                 + abs(width - 44) * 0.38 + abs(center_y - 706) * 0.23)
        if score < best_score and skin_visible(frame, (center_x, center_y)):
            best, best_score = (center_x, center_y), score
    return best


def border_color(strip, axis):
    colors = np.percentile(strip, 88, axis=axis, keepdims=True).astype('float32')
    return cv2.blur(colors, (15, 1) if axis == 0 else (1, 11), borderType=cv2.BORDER_REPLICATE)


def draw(frame, center, openness, roundness):
    center_x, center_y = center
    left, right = center_x - MOUTH_RADIUS[0], center_x + MOUTH_RADIUS[0]
    top, bottom = center_y - MOUTH_RADIUS[1], center_y + MOUTH_RADIUS[1]
    patch = frame[top:bottom, left:right]
    height, width = patch.shape[:2]
    above = border_color(frame[top - 5:top + 2, left:right], 0)
    below = border_color(frame[bottom - 2:bottom + 5, left:right], 0)
    before = border_color(frame[top:bottom, left - 5:left + 2], 1)
    after = border_color(frame[top:bottom, right - 2:right + 5], 1)
    vertical = np.linspace(0, 1, height, dtype='float32')[:, None, None]
    horizontal = np.linspace(0, 1, width, dtype='float32')[None, :, None]
    skin = (0.55 * (above + vertical * (below - above))
            + 0.45 * (before + horizontal * (after - before)))
    distance = np.hypot((horizontal - 0.5) / 0.47, (vertical - 0.5) / 0.45)
    mask = np.clip((1 - distance) * 5, 0, 1)
    clean = (mask * skin + (1 - mask) * patch).astype('uint8')
    enlarged = cv2.resize(clean, (width * 4, height * 4), interpolation=cv2.INTER_CUBIC)
    origin = (width * 2, height * 2)
    outline = (34, 46, 79)
    if openness < 0.14:
        points = np.array([[-68, 12], [-18, -12], [31, -6], [68, 12]], dtype=np.int32)
        points += origin
        cv2.polylines(enlarged, [points], False, outline, 18, cv2.LINE_AA)
    else:
        radius_x = round((11 + 7 * openness * (1 - 0.35 * float(roundness))) * 6.16)
        radius_y = round((3 + 10.5 * openness) * 5.92)
        shape = (radius_x, radius_y)
        mouth = np.zeros(enlarged.shape[:2], dtype=np.uint8)
        cv2.ellipse(mouth, origin, shape, -6, 0, 360, 255, -1, cv2.LINE_AA)
        inside = np.full_like(enlarged, (72, 80, 178))
        tongue = (origin[0] + 12, origin[1] + round(0.45 * radius_y))
        cv2.ellipse(inside, tongue, (round(radius_x * 0.85), round(radius_y * 0.72)),
                    -6, 0, 360, (130, 152, 238), -1, cv2.LINE_AA)
        cv2.copyTo(inside, mouth, enlarged)
        cv2.ellipse(enlarged, origin, shape, -6, 0, 360, outline, 18, cv2.LINE_AA)
    patch[:] = cv2.resize(enlarged, (width, height), interpolation=cv2.INTER_AREA)
