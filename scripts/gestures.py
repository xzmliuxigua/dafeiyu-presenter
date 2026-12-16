from functools import lru_cache
import math

import cv2
import numpy as np


INK = '#291e2a'
SKIN = '#fce6ce'
SHADE = '#e2b699'
SLEEVE = '#303956'
DARK = '#22273f'
LIGHT = '#414f71'
SIZE = 232
ANCHOR = (116, 151)
SHOULDERS = ((352, 477), (559, 476))
DOUBLE = ('palms', 'cheers', 'compare', 'welcome')


def color(hex_value):
    return (*bytes.fromhex(hex_value[1:])[::-1], 255)


def path(image, commands, fill=None, stroke=INK, weight=2.4, offset=(0, 0)):
    points = [commands[0]]
    for control in commands[1:]:
        if len(control) == 2:
            points.append(control)
        else:
            start = np.array(points[-1])
            handles = np.array(control).reshape(-1, 2)
            for phase in np.linspace(0, 1, 11)[1:]:
                line = np.vstack((start, handles))
                while len(line) > 1:
                    line = (1 - phase) * line[:-1] + phase * line[1:]
                points.append(line[0])
    vertices = np.rint((np.array(points) + offset) * 2).astype(np.int32)
    if fill:
        cv2.fillPoly(image, [vertices], color(fill), cv2.LINE_AA)
    if stroke:
        cv2.polylines(image, [vertices], bool(fill), color(stroke), round(weight * 2), cv2.LINE_AA)


def lower_arm(image):
    path(image, [(481, 399), (519, 389, 542, 370, 554, 358), (562, 381, 551, 397, 571, 421),
                 (620, 437), (654, 506), (645, 540), (523, 540), (505, 466)], '#405378')
    path(image, [(546, 366), (549, 390, 527, 401, 538, 426), (546, 452, 587, 448, 588, 421),
                 (586, 437, 562, 431, 558, 410), (548, 389, 561, 375, 554, 359)], '#6d86aa')
    path(image, [(505, 411), (566, 403, 640, 426, 646, 506), (651, 532, 641, 546, 628, 554),
                 (537, 548), (523, 507, 512, 460, 505, 411)], SLEEVE)
    path(image, [(530, 421), (565, 404, 622, 445, 627, 465), (586, 444, 558, 477, 549, 479)], LIGHT, None)
    path(image, [(517, 437), (548, 449, 550, 525, 592, 534), (539, 532)], DARK, None)
    path(image, [(480, 406), (503, 404, 513, 396, 522, 390), (535, 400, 537, 430, 538, 463),
                 (534, 496, 501, 505, 472, 505), (473, 451)], '#fcf6ef')
    path(image, [(496, 397), (507, 396, 516, 394, 523, 390), (521, 403, 545, 423, 536, 459),
                 (512, 471), (516, 437, 514, 423, 496, 397)], '#252944')
    path(image, [(522, 388), (541, 381, 544, 400, 543, 407), (561, 408, 560, 426, 551, 433),
                 (568, 444, 558, 459, 546, 460), (560, 470, 551, 482, 533, 482),
                 (542, 442, 535, 409, 522, 388)], '#fffcf4')
    path(image, [(522, 390), (544, 409, 555, 449, 535, 483)], None, '#d1bfbc', 1.4)
    path(image, [(469, 425), (500, 398, 512, 399, 512, 411), (519, 439, 513, 456, 506, 456),
                 (489, 454, 475, 441, 469, 435)], '#212844')
    path(image, [(482, 429), (498, 423, 503, 424, 505, 425), (489, 427, 484, 432, 501, 440)], LIGHT, None)
    path(image, [(478, 478), (510, 477, 531, 466, 536, 462), (546, 489), (516, 501, 495, 505, 476, 506)], '#242b47')
    path(image, [(481, 506), (501, 502, 523, 499, 543, 487), (547, 500), (514, 520, 490, 521, 477, 522)], '#fff7ed')


@lru_cache(maxsize=None)
def hand(style):
    sprite = np.zeros((SIZE * 2, SIZE * 2, 4), np.uint8)

    def draw(commands, fill=SKIN, stroke=INK, weight=2.5):
        path(sprite, commands, fill, stroke, weight, ANCHOR)

    if style == 'open':
        draw([(-23, 0), (-26, -18, -43, -36, -45, -57), (-48, -69, -38, -73, -31, -60),
              (-24, -49), (-34, -84), (-37, -99, -21, -101, -17, -86), (-11, -61),
              (-12, -99), (-12, -113, 6, -113, 6, -98), (7, -64), (15, -91),
              (18, -105, 33, -100, 31, -85), (26, -47), (39, -60), (53, -73, 62, -57, 52, -44),
              (40, -28, 34, -24, 25, -13), (21, 2)])
        draw([(-22, -8), (-38, -41, -39, -44, -43, -60), (-26, -38, -14, -20, 14, -18), (-5, -1)], SHADE, None)
        draw([(9, -22), (9, -37, 18, -43, 26, -47)], None, '#bb8265', 1.7)
    elif style == 'point':
        draw([(-22, 1), (-31, -17, -34, -31, -32, -52), (-29, -103), (-29, -123, -6, -123, -7, -103),
              (-6, -63), (6, -72, 17, -64, 17, -56), (29, -59, 37, -53, 36, -41),
              (55, -32, 39, -14, 25, 0)])
        draw([(-31, -48), (-31, -12, -21, -4, -15, -4), (24, -8), (36, -21), (-13, -11, -30, -33, -31, -48)], SHADE, None)
        draw([(32, -41), (4, -56, -15, -53, -13, -42), (-10, -32, 11, -36, 14, -25)], None)
        draw([(16, -57), (16, -49)], None)
    elif style == 'thumb':
        draw([(-24, 0), (-37, -9, -52, -12, -47, -27), (-55, -33, -51, -43, -44, -45),
              (-53, -54, -45, -65, -32, -64), (-35, -72, -29, -80, -6, -77),
              (0, -87, 0, -99, 2, -106), (10, -124, 33, -105, 20, -71),
              (43, -50, 43, -25, 23, 1)])
        draw([(-45, -26), (-12, -16, 14, -23, 35, -42), (35, -17, 28, -9, 22, -3), (-20, 1)], SHADE, None)
        for left, top in ((-32, -64), (-44, -45), (-47, -27)):
            draw([(left, top), (left + 6, top + 1, left + 15, top + 1)], None, '#985f48', 1.7)
    elif style == 'palm':
        draw([(-18, 8), (-30, -3, -42, -10, -67, -15), (-97, -23, -96, -40, -73, -38),
              (-92, -50, -80, -60, -65, -54), (-58, -66, -36, -55, -13, -46),
              (6, -57, 33, -62, 27, -45), (23, -38, 12, -36, 13, -32), (32, -20, 25, 2, 19, 5)])
        draw([(-81, -32), (-42, -16, 3, -24, 16, -32), (24, -19, 18, -8, 11, -4), (-22, -4)], SHADE, None)
        draw([(-74, -38), (-58, -36, -52, -32)], None, '#ba8064', 1.7)
        draw([(-65, -54), (-52, -51, -38, -46)], None, '#ba8064', 1.7)
        draw([(-15, -45), (-22, -38, -27, -39)], None, '#ba8064', 1.7)
    else:
        draw([(-26, 0), (-53, -27, -44, -54, -32, -59), (-26, -72, -14, -71, -6, -65),
              (4, -79, 19, -69, 21, -62), (44, -62, 42, -35, 35, -26), (32, -16, 26, -8, 24, 0)])
        draw([(-39, -34), (-25, -13, 12, -17, 33, -25), (20, -1), (-23, 1)], SHADE, None)
        draw([(35, -38), (20, -53, -10, -54, -9, -41), (-8, -32, 9, -33, 15, -27)], None)
        draw([(-24, -61), (-24, -45)], None, '#bc866d', 1.6)
    draw([(-38, 14), (-50, 4, -42, -13, -30, -10), (-28, -21, -14, -20, -8, -12),
          (0, -21, 12, -18, 16, -11), (28, -20, 40, -13, 37, -2), (51, 0, 45, 14, 39, 19)], '#fffaf4')
    draw([(-41, 3), (-5, 11, 26, 7, 39, 2), (44, 39), (5, 49, -27, 45, -45, 37)], SLEEVE)
    draw([(-43, 29), (-12, 39, 23, 36, 42, 29), (42, 36), (5, 47, -27, 44, -43, 36)], '#fff9f2', INK, 1.7)
    for center in (-27, -16):
        cv2.circle(sprite, ((ANCHOR[0] + center) * 2, (ANCHOR[1] + 19) * 2), 6, color('#eed8a3'), -1, cv2.LINE_AA)
    return sprite


def arms(motion, seconds):
    end = 1.65 if motion == 'bye' else 2.75
    phase = max(0, min(1, (seconds - 0.04) / 0.5, (end - seconds) / 0.51))
    lift = (1 - math.cos(phase * math.pi)) / 2
    if not lift:
        return []
    wave = math.sin((seconds - 0.45) * math.tau * 1.55)
    swing = math.cos((seconds - 0.5) * math.tau / 1.5)
    poses = []
    for side, (base, _) in enumerate(SHOULDERS):
        if motion not in DOUBLE and side != int(motion == 'point_right'):
            continue
        direction = 1 if side else -1
        reach, high, angle = 97, 396, 6
        if motion in ('wave', 'bye'):
            style, high, angle = 'open', 380, 10 + 22 * wave
        elif motion in ('point_left', 'point_right'):
            style, reach, high, angle = 'point', 100 + 7 * swing, 404, 67
        elif motion == 'point_up':
            style, reach, high, angle = 'point', 85, 374 - 11 * swing, 0
        elif motion in ('thumb', 'agree'):
            style, reach, high = 'thumb', 70, 397 + 8 * swing
        elif motion in ('palms', 'compare', 'welcome'):
            style, reach, high, angle = 'palm', 91, 416, 15
            if motion == 'compare':
                high += direction * 36 * swing
            elif motion == 'welcome':
                reach += 28 * (1 - swing)
                high -= 30 * (1 - swing)
                angle += 9 * (1 - swing)
        elif motion == 'stop':
            style, high, reach, angle = 'open', 397, 67, -5
        elif motion == 'cheers':
            style, high, reach, angle = 'fist', 405 - 31 * wave, 72, -12
        else:
            continue
        wrist = base + direction * (28 + (reach - 28) * lift)
        poses.append((side, style, round(wrist, 2), round(664 + (high - 664) * lift, 2),
                      round(-direction * (angle * lift + 22 * (1 - lift)), 2)))
    return poses


def draw_arm(image, side, style, wrist_x, wrist_y, angle):
    base = np.array(SHOULDERS[side]) * 2
    wrist = np.array([wrist_x, wrist_y]) * 2
    rotation = cv2.getRotationMatrix2D((0, 0), angle, 1.0)
    elbow = base + np.array([48 if side else -48, 43])
    cuff = np.rint(wrist + rotation[:, :2] @ (0, 58)).astype(int)
    for radius, fill in ((49, INK), (46, SLEEVE)):
        cv2.polylines(image, [np.int32([base, elbow, cuff])], False, color(fill), radius * 4, cv2.LINE_AA)
    cv2.line(image, elbow + (-10, 45), cuff + (-10, 38), color(DARK), 38, cv2.LINE_AA)
    cv2.line(image, elbow + (-18, -28), cuff + (-18, -32), color(LIGHT), 27, cv2.LINE_AA)
    if side:
        rotation[:, 0] *= -1
    start = np.maximum(0, wrist.astype(int) - 264)
    end = np.minimum(image.shape[1::-1], wrist.astype(int) + 264)
    if np.any(end <= start):
        return
    rotation[:, 2] = wrist - start - rotation[:, :2] @ (np.array(ANCHOR) * 2)
    overlay = cv2.warpAffine(hand(style), rotation, tuple(end - start))
    region = image[start[1]:end[1], start[0]:end[0]]
    cv2.copyTo(overlay[:, :, :3], overlay[:, :, 3], region)
