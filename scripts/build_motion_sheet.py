import argparse
from pathlib import Path

import cv2
from PIL import Image, ImageDraw, ImageFont

import lips
import mascot
import motions


ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT, GAP = 320, 180, 4
LABEL_HEIGHT = 36
BACKGROUND = '#0a303e'
LABEL_COLOR = '#f1f7f9'
TEXT_COLOR = '#244356'


def font(size):
    candidates = (
        Path('C:/Windows/Fonts/msyh.ttc'),
        Path('/System/Library/Fonts/PingFang.ttc'),
        Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'),
        Path('/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc'),
    )
    for candidate in candidates:
        if candidate.is_file():
            return ImageFont.truetype(str(candidate), size=size)
    return ImageFont.load_default()


def build(output):
    columns = 4
    rows = (len(motions.NAMES) - 1 + columns - 1) // columns
    sheet = Image.new('RGB', (columns * (WIDTH + GAP) + GAP, rows * (HEIGHT + LABEL_HEIGHT + GAP) + GAP), LABEL_COLOR)
    draw = ImageDraw.Draw(sheet)
    label_font = font(21)
    for number, (name, label) in enumerate(zip(motions.NAMES[1:], motions.LABELS[1:]), 1):
        x = GAP + ((number - 1) % columns) * (WIDTH + GAP)
        y = GAP + ((number - 1) // columns) * (HEIGHT + LABEL_HEIGHT + GAP)
        sample = round((0.49 if name == 'bounce' else 1.3) * lips.FPS)
        frame = mascot.frame(sample, 0, 0, name)
        frame = cv2.cvtColor(cv2.resize(frame, (WIDTH, HEIGHT), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
        sheet.paste(Image.fromarray(frame), (x, y))
        draw.text((x + WIDTH / 2, y + HEIGHT + LABEL_HEIGHT / 2), f'{number:02d}  {label}',
                  font=label_font, fill=TEXT_COLOR, anchor='mm')
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output, format='JPEG', quality=92, optimize=True, progressive=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='从实际渲染画面重建 24 个动作对照图')
    parser.add_argument('--out', type=Path, default=ROOT / 'examples' / 'motions.jpg')
    build(parser.parse_args().out)
