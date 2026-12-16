import argparse
import base64
import json
from pathlib import Path

import cv2
import gestures
import mascot
import motions


ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / 'web'


def asset(image, extension='jpg'):
    ok, encoded = cv2.imencode('.' + extension, image)
    if not ok:
        raise ValueError('无法编入角色素材')
    mime = 'jpeg' if extension == 'jpg' else extension
    return f'data:image/{mime};base64,' + base64.b64encode(encoded).decode('ascii')


def timeline(name):
    frames = []
    for index in range(mascot.PERIOD):
        matrix, smile, arms, active = mascot.pose(index, name)
        transform = matrix.T.reshape(-1).round(5).tolist()
        frames.append([transform, round(smile, 3), arms])
    return {'relaxed': active, 'frames': frames}


def build(output):
    data = {
        'portrait': 'data:image/jpeg;base64,' + base64.b64encode(mascot.PORTRAIT.read_bytes()).decode('ascii'),
        'relaxed': asset(mascot.relaxed()),
        'hands': {name: asset(gestures.hand(name), 'png') for name in ('open', 'point', 'thumb', 'palm', 'fist')},
        'poses': {name: timeline(name) for name in motions.NAMES[1:]},
        'sequence': mascot.SEQUENCE,
        'shoulders': gestures.SHOULDERS,
        'anchor': gestures.ANCHOR,
    }
    options = []
    for number, (name, label) in enumerate(zip(motions.NAMES, motions.LABELS)):
        prefix = f'<span>{number:02d}</span>' if number else ''
        selected = ' checked' if not number else ''
        options.append(f'<label><input type="radio" name="motion" value="{name}"{selected}>{prefix}{label}</label>')
    template = (WEB / 'index.template.html').read_text(encoding='utf-8')
    script = '\n'.join((WEB / source).read_text(encoding='utf-8') for source in ('draw.js', 'player.js'))
    data_json = json.dumps(data, separators=(',', ':'))
    page = template.replace('{{controls}}', '\n'.join(options)).replace('{{script}}', script).replace('{{data}}', data_json)
    with output.open('x', encoding='utf-8') as html:
        html.write(page)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='将动作和播放器打包为单文件离线工具')
    parser.add_argument('--out', type=Path, default=ROOT / 'Dafeiyu.html')
    build(parser.parse_args().out)
