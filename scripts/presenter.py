import argparse
import importlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from motions import NAMES as MOTION_NAMES


HERE = Path(__file__).resolve().parent
ASSETS = Path(os.getenv('DAFEIYU_ASSETS') or HERE.parent / 'assets').expanduser().resolve()
FFMPEG = shutil.which(os.path.expanduser(os.getenv('DAFEIYU_FFMPEG') or 'ffmpeg'))
if not FFMPEG and not os.getenv('DAFEIYU_FFMPEG'):
    try:
        import imageio_ffmpeg
        FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError, RuntimeError):
        pass
WIDTH, HEIGHT = 1920, 1080


def clip_path(number):
    return ASSETS / 'clips' / f'c{number:02d}_1080p.mp4'


def text_font(size):
    from PIL import ImageFont
    custom = os.getenv('DAFEIYU_FONT')
    candidates = [Path(custom).expanduser()] if custom else [
        Path(os.getenv('WINDIR', '')) / 'Fonts' / 'msyhbd.ttc',
        '/System/Library/Fonts/PingFang.ttc', '/System/Library/Fonts/STHeiti Medium.ttc',
        '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',
        '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
    ]
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(str(path), size)
    raise ValueError('字幕或名牌需要字体，请设置 DAFEIYU_FONT 指向支持所用文字的字体文件')


def voice_paths():
    if not os.getenv('DAFEIYU_TTS'):
        raise ValueError('可选配音需设置 DAFEIYU_TTS 指向 IndexTTS 2 源码目录')
    root = Path(os.environ['DAFEIYU_TTS']).expanduser().resolve()
    default = root / '.venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    python = Path(os.getenv('DAFEIYU_TTS_PYTHON') or default).expanduser().absolute()
    if not python.is_file():
        raise FileNotFoundError(f'找不到配音解释器 {python}，请指定 DAFEIYU_TTS_PYTHON')
    return root, python


def doctor(with_voice):
    for module in ('numpy', 'cv2', 'PIL.Image', 'lips', 'demo'):
        importlib.import_module(module)
    import mascot
    mascot.portrait()
    encoders = subprocess.check_output([FFMPEG, '-hide_banner', '-encoders'])
    for codec in (b'libx264', b'aac', b'qtrle', b'pcm_s16le'):
        if not any(line.split()[1:2] == [codec] for line in encoders.splitlines()):
            raise ValueError(f'FFmpeg 缺少编码器 {codec.decode()}')
    print(f'渲染环境 OK，FFmpeg {FFMPEG}')
    if with_voice:
        from voice import required_files, reference_audio
        root, python = voice_paths()
        paths = required_files(root) | {reference_audio(ASSETS)}
        missing = sorted(str(path) for path in paths if not path.is_file() or not path.stat().st_size)
        if missing:
            raise ValueError('缺少本地配音文件\n' + '\n'.join(missing))
        print(f'配音文件 OK，解释器 {python}，未加载 CUDA 或模型')
    return 0


def voice_command(args):
    root, python = voice_paths()
    command = [python, '-B', '-X', 'utf8', HERE / 'voice.py', '--script', args.script.resolve(),
               '--out', args.out.resolve(), '--assets', ASSETS, '--ffmpeg', Path(FFMPEG).absolute(), '--tts', root]
    subprocess.run(command, cwd=root, check=True)


def timeline(args, count, fps):
    defaults = dict(view=args.view, clip=args.clip, left=args.left, top=args.top, size=args.size, motion=args.motion)
    entries = [{'at': 0}]
    if args.shots:
        entries = json.loads(args.shots.read_text(encoding='utf-8-sig'))
        if not isinstance(entries, list) or not entries or not all(isinstance(entry, dict) for entry in entries):
            raise ValueError('shots.json 应为非空镜头数组')
        if entries[0].get('at') != 0:
            entries.insert(0, {'at': 0})
    shots = []
    for entry in entries:
        unknown = entry.keys() - defaults.keys() - {'at'}
        if unknown:
            raise ValueError(f'未知镜头字段 {sorted(unknown)}')
        start = entry.get('at')
        if type(start) not in (int, float) or not math.isfinite(start) or start < 0:
            raise ValueError(f'镜头起点无效 {start}')
        first = round(start * fps)
        if first >= count or (shots and first <= shots[-1][0]):
            raise ValueError(f'镜头超出音轨、乱序或同帧重复 {start}s')
        shot = defaults | entry
        if shot['view'] not in ('full', 'pip', 'off'):
            raise ValueError(f'未知出镜方式 {shot["view"]}')
        clip = shot['clip']
        if clip is not None and (type(clip) is not int or not 1 <= clip <= 999):
            raise ValueError('动作编号应为 1 到 999 的整数')
        if shot['motion'] not in MOTION_NAMES:
            raise ValueError(f'未知内置动作 {shot["motion"]}，可选 {", ".join(MOTION_NAMES)}')
        if (clip or args.avatar) and shot['motion'] != 'auto' and shot['view'] != 'off':
            raise ValueError('内置 motion 只用于大肥鱼示例角色，请移除自备 clip 或 avatar')
        left, top, size = shot['left'], shot['top'], shot['size']
        if shot['view'] == 'pip':
            if not all(type(value) is int for value in (left, top, size)) or not (
                    96 <= size <= 960 and 8 <= left <= WIDTH - size - 8
                    and 8 <= top <= HEIGHT - size - (52 if args.label else 8)):
                raise ValueError(f'画中画尺寸或边界无效 {entry}')
        shots.append((first, shot))
    return shots


def badge(size, label):
    from PIL import Image, ImageDraw
    import numpy as np
    extent = size + 16
    ring = Image.new('RGBA', (extent * 3, extent * 3))
    ImageDraw.Draw(ring).ellipse((3, 3, extent * 3 - 4, extent * 3 - 4),
                                 fill=(6, 30, 45, 255), outline='#39d3b0', width=9)
    tile = Image.new('RGBA', (extent, size + (60 if label else 16)))
    tile.paste(ring.resize((extent, extent), Image.Resampling.LANCZOS))
    if label:
        font = text_font(23)
        if '\n' in label or '\r' in label or font.getlength(label) > size:
            raise ValueError('请缩短画中画名牌，保持单行并小于圆窗宽度')
        ImageDraw.Draw(tile).text((extent // 2, size + 22), label, anchor='mt',
                                  font=font, fill='#f8fcff',
                                  stroke_fill='#081623', stroke_width=1)
    mask = Image.new('L', (size * 3, size * 3))
    ImageDraw.Draw(mask).ellipse((0, 0, size * 3 - 1, size * 3 - 1), fill=255)
    alpha = np.asarray(mask.resize((size, size), Image.Resampling.LANCZOS))[:, :, None] / 255.0
    return np.array(tile)[:, :, [2, 1, 0, 3]].copy(), alpha.astype('float32')


def captions(path, count, fps):
    from PIL import Image, ImageDraw
    import numpy as np
    records = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(records, list) or not records:
        raise ValueError('请提供带有 start、end、sub 的 lines.json')
    font = text_font(39)
    end_frame = 0
    for record in records:
        if not isinstance(record, dict) or not isinstance(record.get('sub'), str):
            raise ValueError('字幕条目缺少 sub')
        start, end = record.get('start'), record.get('end')
        if not all(type(value) in (int, float) and math.isfinite(value) for value in (start, end)):
            raise ValueError('字幕时间必须为秒数')
        first, last = round(start * fps), round(end * fps)
        if not end_frame <= first < last <= count:
            raise ValueError(f'字幕时间重复或超出音轨 {start}–{end}')
        end_frame = last
        words = record['sub'].strip()
        if not words or '\n' in words or '\r' in words or font.getlength(words) > 1160:
            raise ValueError(f'请把第 {start} 秒的字幕拆成单行短句，每条约 29 个汉字以内')
        width = round(font.getlength(words)) + 80
        tile = Image.new('RGBA', (width, 84))
        draw = ImageDraw.Draw(tile)
        draw.rounded_rectangle((0, 0, width - 1, 83), 19, fill='#142f40')
        draw.text((width // 2, 38), words, font=font, fill='white', anchor='mm')
        yield first, last, np.array(tile)[:, :, [2, 1, 0, 3]].copy()


def captioned(stream, cues):
    import cv2
    cue = next(cues, None)
    for index, frame in enumerate(stream):
        if cue and index >= cue[1]:
            cue = next(cues, None)
        if cue and index >= cue[0]:
            tile = cue[2]
            left = (WIDTH - tile.shape[1]) // 2
            frame = frame.copy()
            cv2.copyTo(tile, tile[:, :, 3], frame[943:1027, left:left + tile.shape[1]])
        yield frame


def clip_frames(number, length):
    import cv2
    import lips
    capture = cv2.VideoCapture(str(clip_path(number)))
    try:
        count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        rate = capture.get(cv2.CAP_PROP_FPS)
        if not capture.isOpened() or count < 1 or not 0 < rate <= 240:
            raise ValueError(f'动作素材不可用 {clip_path(number)}')
        position = -1
        for offset in range(length):
            target = int(offset * rate / lips.FPS) % count
            if target < position:
                capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
                position = -1
            while position < target:
                valid, source = capture.read()
                if not valid or source.shape[:2] != (HEIGHT, WIDTH):
                    raise ValueError(f'动作解码失败或尺寸不符 {number}, 帧 {target}')
                position += 1
            yield source
    finally:
        capture.release()


def frames(args, shots, levels, roundness):
    import cv2
    import numpy as np
    import lips
    import mascot
    cv2.setNumThreads(2)
    avatar = None
    if args.avatar:
        avatar = cv2.imdecode(np.fromfile(args.avatar, dtype=np.uint8), cv2.IMREAD_COLOR)
        if avatar is None or avatar.shape[:2] != (HEIGHT, WIDTH):
            raise ValueError('请提供 1920×1080 的角色图片')
    canvas = np.zeros((HEIGHT, WIDTH, 4), dtype=np.uint8)
    for section, (first, shot) in enumerate(shots):
        last = shots[section + 1][0] if section + 1 < len(shots) else len(levels)
        canvas.fill(0)
        if shot['view'] == 'off':
            for index in range(first, last):
                yield canvas
            continue
        pip = shot['view'] == 'pip'
        if pip:
            size, left, top = shot['size'], shot['left'], shot['top']
            tile, alpha = badge(size, args.label)
            canvas[top-8:top-8+tile.shape[0], left-8:left+size+8] = tile
            square = canvas[top:top+size, left:left+size, :3]
            under = square.copy() * (1 - alpha)
        clip = clip_frames(shot['clip'], last - first) if shot['clip'] else None
        previous, misses = lips.INITIAL_CENTER, 0
        for index in range(first, last):
            source = next(clip) if clip else avatar
            if source is None:
                frame = mascot.frame(index - first, levels[index], roundness[index], shot['motion'], pip)
            else:
                frame = source
                center = args.mouth or lips.locate(source, previous)
                if center is None:
                    misses += 1
                else:
                    previous = center
                    if levels[index] > 0.09:
                        frame = source.copy()
                        lips.draw(frame, center, levels[index], roundness[index])
            if pip:
                face = cv2.resize(frame[:, 420:1500], (size, size), interpolation=cv2.INTER_AREA)
                square[:] = face * alpha + under
            else:
                cv2.cvtColor(frame, cv2.COLOR_BGR2BGRA, dst=canvas)
            yield canvas
        if clip:
            clip.close()
        if misses:
            print(f'第 {first}–{last - 1} 帧中未定位嘴部 {misses} 帧，可用 --mouth X Y 指定固定位置', flush=True)


def encode(args, stream, count, fps):
    output = args.out.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    command = [FFMPEG, '-nostdin', '-v', 'error', '-n', '-f', 'rawvideo', '-pix_fmt', 'bgra',
               '-s:v', f'{WIDTH}x{HEIGHT}', '-framerate', str(fps), '-i', 'pipe:0', '-i', args.audio.resolve()]
    if args.background:
        background = args.background.resolve(strict=True)
        if background.suffix.lower() in ('.jpg', '.jpeg', '.png', '.bmp', '.webp'):
            command.extend(['-loop', '1', '-framerate', str(fps)])
        filters = (f'[2:v:0]setpts=PTS-STARTPTS,fps={fps},scale={WIDTH}:{HEIGHT}:'
                   f'force_original_aspect_ratio=decrease:force_divisible_by=2,pad={WIDTH}:{HEIGHT}:'
                   '(ow-iw)/2:(oh-ih)/2,setsar=1,tpad=stop_mode=clone:stop=-1[screen];'
                   '[screen][0:v]overlay=shortest=1:format=auto,format=yuv420p[scene]')
        command.extend(['-i', background, '-filter_complex', filters, '-map', '[scene]'])
    else:
        command.extend(['-map', '0:v:0'])
    command.extend(['-map', '1:a:0', '-t', f'{count / fps:.8f}'])
    if output.suffix.lower() == '.mov':
        command.extend(['-c:v', 'qtrle', '-pix_fmt', 'argb', '-c:a', 'pcm_s16le'])
    else:
        command.extend(['-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart'])
    with tempfile.TemporaryDirectory(dir=output.parent) as folder:
        staged = Path(folder) / output.name
        with subprocess.Popen([*command, staged], stdin=subprocess.PIPE) as process:
            with process.stdin:
                for frame in stream:
                    process.stdin.write(memoryview(frame))
        if process.returncode:
            raise RuntimeError(f'FFmpeg 退出码 {process.returncode}')
        if output.exists():
            raise FileExistsError(output)
        staged.rename(output)
    print(f'{output}  {WIDTH}×{HEIGHT}  {fps} fps  {count} 帧  {count / fps:.3f} s')


def render(args):
    import lips
    suffix = args.out.suffix.lower()
    if suffix not in ('.mov', '.mp4'):
        raise ValueError('请选择 .mp4 或透明 .mov')
    if suffix == '.mov' and args.background:
        raise ValueError('透明 MOV 不需要背景，合成到背景时请输出 MP4')
    pcm = subprocess.check_output([FFMPEG, '-nostdin', '-v', 'error', '-i', args.audio.resolve(strict=True),
                                   '-map', '0:a:0', '-ac', '1', '-ar', str(lips.RATE), '-f', 's16le', 'pipe:1'])
    levels, roundness = lips.features(pcm)
    count = len(levels)
    shots = timeline(args, count, lips.FPS)
    if suffix == '.mp4' and not args.background and any(shot['view'] != 'full' for start, shot in shots):
        raise ValueError('画中画或隐藏角色时请提供 --background，或导出透明 .mov')
    clips = {shot['clip'] for start, shot in shots if shot['view'] != 'off' and shot['clip']}
    for number in clips:
        if not clip_path(number).is_file():
            raise FileNotFoundError(clip_path(number))
    if args.mouth:
        if not args.avatar and not clips:
            raise ValueError('--mouth 仅用于自备角色图片或动作视频')
        lips.validate_center(args.mouth, WIDTH, HEIGHT)
    stream = frames(args, shots, levels, roundness)
    if args.captions:
        stream = captioned(stream, captions(args.captions, count, lips.FPS))
    encode(args, stream, count, lips.FPS)


def run_demo(output, clip_number=None, motion='auto'):
    from demo import build
    if output.suffix.lower() != '.mp4':
        raise ValueError('示例请输出 .mp4')
    with tempfile.TemporaryDirectory() as folder:
        audio, background, shots = build(Path(folder))
        render(argparse.Namespace(out=output, audio=audio, background=background, shots=shots,
                                  view='full', clip=clip_number, motion=motion, avatar=None, mouth=None, label=None,
                                  captions=None, left=1650, top=744, size=220))


def main():
    parser = argparse.ArgumentParser(description='大肥鱼本地讲解工具')
    sub = parser.add_subparsers(dest='action', required=True)
    check = sub.add_parser('doctor', help='检查本机依赖，不启动配音模型')
    check.add_argument('--voice', action='store_true', help='同时检查可选配音文件')
    demo = sub.add_parser('demo', help='用内置角色和合成测试音制作本地示例')
    demo.add_argument('--out', type=Path, required=True, help='新 MP4 文件')
    demo.add_argument('--clip', type=int, help='使用你提供的本地 clips/cNN_1080p.mp4')
    voice = sub.add_parser('voice', help='按 JSON 稿件生成配音、分句时间和字幕')
    voice.add_argument('--script', type=Path, required=True)
    voice.add_argument('--out', type=Path, required=True, help='新建输出目录')
    video = sub.add_parser('render', help='从旁白生成全屏、画中画或透明视频')
    video.add_argument('--audio', type=Path, required=True, help='纯净旁白，无音乐及音效')
    video.add_argument('--out', type=Path, required=True, help='新 MP4 或透明 MOV 文件')
    video.add_argument('--background', type=Path, help='图片或视频，原声忽略，从第 0 秒开始对齐')
    video.add_argument('--shots', type=Path, help='逐镜头 JSON，可覆盖默认布局与动作')
    video.add_argument('--captions', type=Path, help='用配音的 lines.json 将单行字幕直接叠入画面')
    video.add_argument('--view', choices=['full', 'pip', 'off'], default='full')
    video.add_argument('--avatar', type=Path, help='用自备 1920×1080 角色图代替内置角色')
    video.add_argument('--clip', type=int, help='动作素材编号 1 到 999，优先于角色图')
    video.add_argument('--mouth', nargs=2, type=int, metavar=('X', 'Y'), help='自备素材的固定嘴部中心坐标')
    video.add_argument('--size', type=int, default=220)
    video.add_argument('--left', type=int, default=1650)
    video.add_argument('--top', type=int, default=744)
    video.add_argument('--label', help='圆窗下的单行名牌，默认不显示')
    sub.add_parser('motions', help='列出内置动作及其编号')
    for command in (demo, video):
        command.add_argument('--motion', choices=MOTION_NAMES, default='auto', help='大肥鱼内置动作，默认自动轮换')
    args = parser.parse_args()
    if args.action == 'motions':
        from motions import LABELS
        for number, (name, label) in enumerate(zip(MOTION_NAMES, LABELS)):
            print(f'{number:02d}  {name:12s} {label}')
        return 0
    if not FFMPEG:
        raise FileNotFoundError('找不到 FFmpeg，请加入 PATH 或将 DAFEIYU_FFMPEG 设为可执行文件路径')
    if args.action == 'demo' and args.clip is not None:
        if not 1 <= args.clip <= 999:
            raise ValueError('--clip 应为 1 到 999 的整数')
        if not clip_path(args.clip).is_file():
            raise FileNotFoundError(f'请先将有权使用的动作素材放到 {clip_path(args.clip)}，或设置 DAFEIYU_ASSETS')
    if args.action == 'doctor':
        return doctor(args.voice)
    if args.out.exists() or args.out.is_symlink():
        raise FileExistsError(f'请使用新输出路径，已有文件或目录 {args.out}')
    if args.action == 'voice':
        voice_command(args)
    elif args.action == 'demo':
        run_demo(args.out, args.clip, args.motion)
    else:
        render(args)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, ImportError, subprocess.CalledProcessError) as error:
        sys.exit(f'大肥鱼讲解失败 — {error}')
