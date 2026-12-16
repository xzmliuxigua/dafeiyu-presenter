import argparse
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile

import cv2
import lips
import mascot
import motions
from presenter import FFMPEG
from build_motion_sheet import build as build_motion_sheet


def export(output):
    if not FFMPEG:
        raise SystemExit('请安装 FFmpeg 或设置 DAFEIYU_FFMPEG')
    cv2.setNumThreads(2)
    root = Path(__file__).resolve().parents[1]
    motion_sheet = root / 'examples' / 'motions.jpg'
    build_motion_sheet(motion_sheet)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as folder:
        archive = Path(folder) / 'motions.zip'
        with ZipFile(archive, 'x') as bundle:
            for number, motion in enumerate(motions.NAMES[1:], 1):
                path = Path(folder) / f'c{number:02d}_1080p.mp4'
                command = [FFMPEG, '-nostdin', '-v', 'error', '-n', '-f', 'rawvideo', '-pix_fmt', 'bgr24',
                           '-s:v', '1920x1080', '-framerate', str(lips.FPS), '-i', 'pipe:0', '-an',
                           '-c:v', 'libx264', '-crf', '15', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path]
                with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
                    with process.stdin:
                        for index in range(mascot.PERIOD):
                            process.stdin.write(memoryview(mascot.frame(index, 0, 0, motion)))
                if process.returncode:
                    raise SystemExit(f'FFmpeg 导出 {motion} 失败')
                bundle.write(path, f'clips/{path.name}')
                print(path.name, motion, flush=True)
            bundle.write(root / 'MOTIONS.md', 'MOTIONS.md')
            bundle.write(motion_sheet, 'motions.jpg')
        with output.open('xb') as destination:
            destination.write(archive.read_bytes())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='从内置大肥鱼生成无声循环 MP4')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.suffix.lower() != '.zip' or args.out.exists():
        parser.error('请指定新的 .zip 路径')
    export(args.out)
