import argparse
import inspect
import json
import math
import os
import subprocess
import sys
import wave
from pathlib import Path

from motions import NAMES as MOTION_NAMES, choose as choose_motion


MOODS = {"calm", "curious", "happy"}
VIEWS = {"full", "pip", "off"}
INPUT_KEYS = {"text", "sub", "mood", "alpha", "pause_ms", "shot"}
SHOT_KEYS = {"view", "clip", "left", "top", "size", "motion"}


def _model_dir(tts: Path) -> Path:
    local = tts / "checkpoints_2"
    return local if local.is_dir() else tts / "checkpoints"


def reference_audio(assets: Path) -> Path:
    speaker = assets / "speaker.wav"
    alternate = assets / "speaker.mp3"
    if (not speaker.is_file() or not speaker.stat().st_size) and alternate.is_file():
        return alternate
    return speaker


def required_files(tts: Path) -> set[Path]:
    checkpoints = _model_dir(tts)
    cache = checkpoints / "hf_cache"
    return {
        tts / "indextts/infer_v2.py",
        checkpoints / "config.yaml",
        checkpoints / "gpt.pth",
        checkpoints / "s2mel.pth",
        checkpoints / "bpe.model",
        checkpoints / "wav2vec2bert_stats.pt",
        checkpoints / "feat1.pt",
        checkpoints / "feat2.pt",
        cache / "semantic_codec_model.safetensors",
        cache / "campplus_cn_common.bin",
        cache / "bigvgan" / "config.json",
        cache / "bigvgan" / "bigvgan_generator.pt",
        cache / "w2v-bert-2.0" / "config.json",
        cache / "w2v-bert-2.0" / "model.safetensors",
        cache / "w2v-bert-2.0" / "preprocessor_config.json",
    }


def _integer(value, name, minimum, maximum):
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise ValueError(f"{name} 必须是 {minimum} 到 {maximum} 的整数")
    return value


def load_lines(script: Path) -> list[dict]:
    try:
        source = json.loads(script.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError(f"无法读取脚本 JSON：{error}") from error
    if not isinstance(source, list) or not source:
        raise ValueError("脚本必须是非空 JSON 数组")

    lines = []
    for index, item in enumerate(source, 1):
        label = f"第 {index} 句"
        if not isinstance(item, dict) or set(item) - INPUT_KEYS:
            raise ValueError(f"{label}必须是只含受支持字段的对象")
        text = item.get("text")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"{label} text 必须是非空字符串")
        subtitle = item.get("sub", text)
        if not isinstance(subtitle, str) or not subtitle.strip():
            raise ValueError(f"{label} sub 必须是非空字符串")
        if "mood" in item and (not isinstance(item["mood"], str) or item["mood"] not in MOODS):
            raise ValueError(f"{label} mood 必须是 calm、curious 或 happy")
        alpha = item.get("alpha", 0.55)
        if isinstance(alpha, bool) or not isinstance(alpha, (int, float)) or not 0 <= alpha <= 1 or not math.isfinite(alpha):
            raise ValueError(f"{label} alpha 必须是 0 到 1 之间的有限数字")
        pause = _integer(item.get("pause_ms", 400), f"{label} pause_ms", 0, 10000)
        line = {"text": text, "sub": subtitle, "alpha": float(alpha), "pause_ms": pause}
        if "mood" in item:
            line["mood"] = item["mood"]

        if "shot" in item:
            shot = item["shot"]
            if (not isinstance(shot, dict) or set(shot) - SHOT_KEYS
                    or not isinstance(shot.get("view"), str) or shot["view"] not in VIEWS):
                raise ValueError(f"{label} shot 必须是含合法 view 的受支持对象")
            clean_shot = {"view": shot["view"]}
            motion = shot.get("motion", "auto")
            if not isinstance(motion, str) or motion not in MOTION_NAMES:
                raise ValueError(f"{label} shot.motion 必须是 {', '.join(MOTION_NAMES)} 之一")
            if "clip" in shot:
                clean_shot["clip"] = _integer(shot["clip"], f"{label} shot.clip", 1, 999)
                if motion != "auto":
                    raise ValueError(f"{label} shot.motion 不能与自备 clip 同时使用")
            elif shot["view"] != "off":
                clean_shot["motion"] = choose_motion(text) if motion == "auto" else motion
            elif motion != "auto":
                clean_shot["motion"] = motion
            for key in ("left", "top"):
                if key in shot:
                    clean_shot[key] = _integer(shot[key], f"{label} shot.{key}", 0, 16384)
            if "size" in shot:
                clean_shot["size"] = _integer(shot["size"], f"{label} shot.size", 1, 16384)
            line["shot"] = clean_shot
        lines.append(line)
    return lines


def _duration(path: Path) -> float:
    with wave.open(str(path), "rb") as audio:
        if audio.getnframes() < 1 or audio.getframerate() < 1:
            raise ValueError(f"没有可用的旁白音频：{path.name}")
        return audio.getnframes() / audio.getframerate()


def _ffmpeg(ffmpeg: Path, arguments: list[str]) -> None:
    subprocess.run([str(ffmpeg), "-n", "-hide_banner", "-loglevel", "error", *arguments], check=True)


def _silence(ffmpeg: Path, output: Path, duration: float) -> None:
    _ffmpeg(ffmpeg, [
        "-f", "lavfi", "-t", f"{duration:.3f}", "-i", "anullsrc=r=48000:cl=stereo",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(output),
    ])


def _srt_timestamp(seconds: float) -> str:
    milliseconds = round(seconds * 1000)
    hours, milliseconds = divmod(milliseconds, 3_600_000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    whole_seconds, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02d}:{minutes:02d}:{whole_seconds:02d},{milliseconds:03d}"


def generate(args) -> None:
    script = args.script.resolve(strict=True)
    output = args.out.resolve()
    assets = args.assets.resolve(strict=True)
    tts = args.tts.resolve(strict=True)
    ffmpeg = args.ffmpeg.resolve(strict=True)
    if not script.is_file() or not assets.is_dir() or not tts.is_dir() or not ffmpeg.is_file():
        raise ValueError("script、assets、tts 或 ffmpeg 路径类型不正确")
    if output.exists():
        raise ValueError(f"输出目录已存在，拒绝覆盖：{output}")

    lines = load_lines(script)
    speaker = reference_audio(assets)
    emotions = {line["mood"]: assets / f"emo_{line['mood']}.wav" for line in lines if "mood" in line}
    missing = sorted(path for path in required_files(tts) | {speaker, *emotions.values()}
                     if not path.is_file() or not path.stat().st_size)
    if missing:
        raise ValueError("缺少本地文件（不会下载）：\n" + "\n".join(str(path) for path in missing))

    model_dir = _model_dir(tts)
    output.mkdir(parents=True, exist_ok=False)
    parts = output / "parts"
    parts.mkdir()
    cache = output / ".cache"
    os.environ.update({
        "HF_HOME": str(cache / "huggingface"),
        "HF_HUB_CACHE": str(cache / "huggingface" / "hub"),
        "HF_HUB_OFFLINE": "1",
        "HF_DATASETS_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "MODELSCOPE_OFFLINE": "1",
        "MODELSCOPE_CACHE": str(cache / "modelscope"),
        "TORCH_HOME": str(cache / "torch"),
        "HF_HUB_DISABLE_TELEMETRY": "1",
        "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True",
    })
    sys.path.insert(0, str(tts))
    import torch
    from indextts.infer_v2 import IndexTTS2

    parameters = inspect.signature(IndexTTS2).parameters
    if not {"aux_paths", "use_qwen_emo"} <= parameters.keys():
        raise RuntimeError(
            "IndexTTS2 接口不兼容：需要 infer_v2.IndexTTS2 支持 aux_paths 和 use_qwen_emo。"
            "不支持这些参数的旧版本无法保证离线运行；本工具不会修改模型源码。"
        )
    if not torch.cuda.is_available():
        raise RuntimeError("当前 PyTorch 环境未检测到 CUDA 设备")
    aux_paths = {
        "w2v_bert": str(model_dir / "hf_cache" / "w2v-bert-2.0"),
        "semantic_codec": str(model_dir / "hf_cache" / "semantic_codec_model.safetensors"),
        "campplus": str(model_dir / "hf_cache" / "campplus_cn_common.bin"),
        "bigvgan": str(model_dir / "hf_cache" / "bigvgan"),
    }
    engine = IndexTTS2(
        cfg_path=str(model_dir / "config.yaml"), model_dir=str(model_dir),
        use_fp16=True, device="cuda:0", use_qwen_emo=False, aux_paths=aux_paths,
    )

    timeline = []
    shots = []
    cursor = 0.25
    for index, line in enumerate(lines, 1):
        raw = parts / f"{index:03d}_raw.wav"
        clean = parts / f"{index:03d}.wav"
        emotion = {}
        if "mood" in line:
            emotion = {"emo_audio_prompt": str(emotions[line["mood"]]), "emo_alpha": line["alpha"]}
        engine.infer(
            spk_audio_prompt=str(speaker), text=line["text"], output_path=str(raw),
            use_emo_text=False, max_text_tokens_per_segment=180, interval_silence=180, verbose=False,
            **emotion,
        )
        _ffmpeg(ffmpeg, [
            "-i", str(raw), "-af",
            "silenceremove=start_periods=1:start_duration=0:start_threshold=-45dB,areverse,"
            "silenceremove=start_periods=1:start_duration=0:start_threshold=-45dB,areverse,"
            "aresample=48000,aformat=channel_layouts=stereo",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(clean),
        ])
        duration = _duration(clean)
        record = {**line, "wav": f"parts/{index:03d}.wav", "start": round(cursor, 3), "end": round(cursor + duration, 3)}
        timeline.append(record)
        if "shot" in line:
            shots.append({"at": 0 if index == 1 else record["start"], **line["shot"]})
        cursor += duration + line["pause_ms"] / 1000

    silence = parts / "silence.wav"
    _silence(ffmpeg, silence, 0.25)
    sequence = [silence]
    for index, line in enumerate(lines, 1):
        sequence.append(parts / f"{index:03d}.wav")
        pause = line["pause_ms"] / 1000
        if pause:
            pause_file = parts / f"pause_{index:03d}.wav"
            _silence(ffmpeg, pause_file, pause)
            sequence.append(pause_file)
    concat = parts / "concat.ffconcat"
    concat.write_text("ffconcat version 1.0\n" + "".join(f"file {path.name}\n" for path in sequence), encoding="utf-8")
    _ffmpeg(ffmpeg, [
        "-f", "concat", "-safe", "1", "-i", str(concat), "-af", "loudnorm=I=-16:LRA=11:TP=-1.0",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(output / "voice.wav"),
    ])

    (output / "lines.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
    subtitles = [
        f"{index}\n{_srt_timestamp(line['start'])} --> {_srt_timestamp(line['end'])}\n{line['sub']}"
        for index, line in enumerate(timeline, 1)
    ]
    (output / "voice.srt").write_text("\n\n".join(subtitles) + "\n", encoding="utf-8")
    if shots:
        (output / "shots.json").write_text(json.dumps(shots, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"已生成 {len(timeline)} 句配音：{output}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="可选的本地 IndexTTS 2.0 配音工具，需要 Python 3.11、CUDA PyTorch 和 FFmpeg。",
        epilog=(
            "使用 assets/speaker.wav（可备选 speaker.mp3）。仅显式 mood 需要对应 emo_{mood}.wav。"
            "可见 shot 无 clip 时自动按 text 选择 motion，也可手动指定动作；无 shot 时保持纯配音。"
            "支持 checkpoints_2 或 checkpoints 中完整的本地模型与 hf_cache；不会下载。"
            "要求 infer_v2.IndexTTS2 支持 aux_paths/use_qwen_emo。"
            "不保证所有历史版本或其他分支兼容，也不会修改模型源码。"
        ),
    )
    parser.add_argument("--script", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--ffmpeg", required=True, type=Path)
    parser.add_argument("--tts", required=True, type=Path)
    args = parser.parse_args()
    try:
        generate(args)
    except (ImportError, OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"voice: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
