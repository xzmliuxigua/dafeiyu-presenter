"""Bootstrap the local environment and render a presenter demo or narration."""

import os
from pathlib import Path
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parent
ENVIRONMENT = ROOT / ".venv"
REQUIREMENTS = ROOT / "requirements.txt"


def _python(environment):
    return environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def _is_python_311(executable):
    result = subprocess.run(
        [str(executable), "-c", "import sys; print(sys.version_info[:2] == (3, 11))"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode == 0 and result.stdout.strip() == "True"


def _python_311():
    if _is_python_311(sys.executable):
        return Path(sys.executable)
    candidates = []
    if os.name == "nt" and shutil.which("py"):
        result = subprocess.run(
            ["py", "-3.11", "-X", "utf8", "-c", "import sys; print(sys.executable)"],
            cwd=ROOT,
            capture_output=True,
            encoding="utf-8",
            check=False,
        )
        if result.returncode == 0 and result.stdout.strip():
            candidates.append(result.stdout.strip())
    for command in ("python3.11", "python3", "python"):
        executable = shutil.which(command)
        if executable:
            candidates.append(executable)
    for candidate in candidates:
        if _is_python_311(candidate):
            return Path(candidate)
    raise RuntimeError("Python 3.11 is required. Install Python 3.11 and run this launcher again.")


def _install(command):
    result = subprocess.run(command, cwd=ROOT, check=False)
    if result.returncode:
        raise RuntimeError(f"Setup command failed with exit code {result.returncode}: {command!r}")


def _ensure_environment():
    interpreter = _python(ENVIRONMENT)
    if not interpreter.is_file():
        if ENVIRONMENT.exists():
            raise RuntimeError(f"The project environment is incomplete: {ENVIRONMENT}. Repair or remove it first.")
        print("Creating project-local Python 3.11 environment...", flush=True)
        _install([str(_python_311()), "-m", "venv", str(ENVIRONMENT)])
    if not _is_python_311(interpreter):
        raise RuntimeError(f"The project environment must use Python 3.11: {interpreter}")
    imports = subprocess.run(
        [str(interpreter), "-c", "import cv2, numpy, PIL"],
        cwd=ROOT,
        capture_output=True,
        check=False,
    )
    if imports.returncode:
        print("Installing project-local rendering dependencies...", flush=True)
        _install([str(interpreter), "-m", "pip", "install", "--timeout", "60", "-r", str(REQUIREMENTS)])
    return interpreter


def _ensure_ffmpeg(interpreter):
    configured = os.environ.get("DAFEIYU_FFMPEG")
    if configured:
        if not shutil.which(os.path.expanduser(configured)):
            raise RuntimeError(f"DAFEIYU_FFMPEG does not point to an executable: {configured}")
        return os.environ.copy()
    if shutil.which("ffmpeg"):
        return os.environ.copy()
    availability = subprocess.run(
        [str(interpreter), "-c", "import imageio_ffmpeg"],
        cwd=ROOT,
        capture_output=True,
        check=False,
    )
    if availability.returncode:
        print("Installing a project-local FFmpeg binary...", flush=True)
        _install([str(interpreter), "-m", "pip", "install", "--timeout", "60", "imageio-ffmpeg"])
    return os.environ.copy()


def _available(path):
    index = 1
    candidate = path
    while candidate.exists() or candidate.is_symlink():
        index += 1
        candidate = path.with_name(f"{path.stem}-{index}{path.suffix}")
    return candidate


def _render_command(arguments):
    renderer = ROOT / "scripts" / "presenter.py"
    if len(arguments) > 1:
        raise ValueError("Provide at most one narration audio file.")
    if arguments:
        audio = Path(arguments[0]).expanduser().resolve(strict=True)
        if not audio.is_file():
            raise ValueError(f"The narration path is not a file: {audio}")
        output = _available(audio.with_name(f"{audio.stem}_大肥鱼讲解.mp4"))
        print(f"Rendering narration: {audio}", flush=True)
        print(f"Output: {output}", flush=True)
        return [str(renderer), "render", "--audio", str(audio), "--out", str(output)]
    output = _available(ROOT / "demo" / "dafeiyu-demo.mp4")
    print("Rendering the built-in five-second demo...", flush=True)
    print(f"Output: {output}", flush=True)
    return [str(renderer), "demo", "--out", str(output)]


def main(arguments=None):
    arguments = sys.argv[1:] if arguments is None else arguments
    try:
        render = _render_command(arguments)
        interpreter = _ensure_environment()
        environment = _ensure_ffmpeg(interpreter)
        command = [str(interpreter), "-B", "-X", "utf8", *render]
        return subprocess.run(command, cwd=ROOT, env=environment, check=False).returncode
    except (OSError, RuntimeError, ValueError) as error:
        print(f"Dafeiyu Presenter: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
