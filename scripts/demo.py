"""Build the audio signal, diagram and timeline for the local demo."""

import json
from pathlib import Path
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont


WIDTH, HEIGHT, RATE, DURATION = 1920, 1080, 48000, 5
PIP_LEFT, PIP_TOP, PIP_SIZE = 1438, 356, 430


def _background(signal):
    rows, columns = np.mgrid[:HEIGHT, :WIDTH].astype(np.float32)
    glow = np.exp(-((columns - 840) / 920) ** 2 - ((rows - 400) / 730) ** 2)
    falloff = rows / HEIGHT
    image = np.stack((7 + 7 * glow - 3 * falloff,
                      41 + 49 * glow - 13 * falloff,
                      57 + 58 * glow - 12 * falloff), axis=-1).clip(0, 255).astype(np.uint8)
    canvas = Image.fromarray(image)
    draw = ImageDraw.Draw(canvas, "RGBA")
    draw.ellipse((893, 257, 1863, 1227), outline=(138, 234, 223, 22), width=3)
    draw.ellipse((972, 336, 1784, 1148), outline=(138, 234, 223, 15), width=2)
    draw.text((105, 155), "Audio to Lip Sync", font=ImageFont.load_default(size=100), fill="#effbf7")
    draw.text((110, 280), "A local demo with a synthetic audio signal", font=ImageFont.load_default(size=42), fill="#c6dedd")
    for bounds, label in (((105, 402, 675, 740), "Audio input"), ((867, 402, 1372, 740), "Mouth movement")):
        draw.rounded_rectangle(bounds, radius=27, fill=(7, 41, 55, 220), outline=(113, 214, 207, 145), width=3)
        draw.text((bounds[0] + 34, 439), label, font=ImageFont.load_default(size=50), fill="#effbf7")
    peaks = np.max(np.abs(signal.reshape(48, -1)), axis=1)
    for number, peak in enumerate(peaks):
        left = 141 + number * 10
        height = 4 + round(67 * peak / peaks.max())
        draw.rounded_rectangle((left, 602 - height, left + 5, 602 + height), radius=2, fill="#69dacf")
    draw.line((708, 571, 813, 571), fill="#79e3d5", width=6)
    draw.polygon(((811, 555), (837, 571), (811, 587)), fill="#79e3d5")
    for center, mouth_width, mouth_height, label in ((968, 46, 6, "Rest"), (1119, 48, 25, "Open"), (1270, 29, 45, "Round")):
        draw.ellipse((center - 55, 542, center + 55, 652), fill="#58c9cc", outline="#92ecdf", width=3)
        draw.ellipse((center - mouth_width // 2, 597 - mouth_height // 2,
                      center + mouth_width // 2, 597 + mouth_height // 2), fill="#123b50")
        draw.text((center, 684), label, font=ImageFont.load_default(size=30), fill="#c6dedd", anchor="mm")
    return canvas


def _signal():
    count = RATE * DURATION
    output = np.zeros(count, dtype=np.float64)
    syllables = (0.22, 0.40, 0.57, 1.15, 1.34, 1.52, 2.25, 2.43,
                 2.62, 2.80, 3.55, 3.73, 3.91, 4.09, 4.27)
    for number, start in enumerate(syllables):
        length = round(RATE * (0.105 if number % 4 != 3 else 0.13))
        first = round(start * RATE)
        phase = np.arange(length, dtype=np.float64) / RATE
        frequency = 145 + (number * 17) % 85
        envelope = np.minimum(1, phase / 0.015) * np.minimum(1, (length / RATE - phase) / 0.032)
        envelope = np.maximum(envelope, 0)
        carrier = (0.71 * np.sin(2 * np.pi * frequency * phase)
                   + 0.22 * np.sin(4 * np.pi * frequency * phase + 0.3)
                   + 0.07 * np.sin(6 * np.pi * frequency * phase + 0.1))
        output[first:first + length] += carrier * envelope * 0.082
    return output


def build(folder: Path) -> tuple[Path, Path, Path]:
    """Create standalone demo audio, artwork and full-frame/PiP shot timings."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    audio_path = folder / "audio.wav"
    background_path = folder / "background.png"
    shots_path = folder / "shots.json"
    signal = _signal()
    pcm = np.round(signal * 32767).astype("<i2")
    with wave.open(str(audio_path), "wb") as audio:
        audio.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        audio.writeframes(pcm.tobytes())
    _background(signal).save(background_path)
    shots_path.write_text(json.dumps([
        {"at": 0, "view": "full"},
        {"at": 2.1, "view": "pip", "size": PIP_SIZE, "left": PIP_LEFT, "top": PIP_TOP},
    ], indent=2), encoding="utf-8")
    return audio_path, background_path, shots_path
