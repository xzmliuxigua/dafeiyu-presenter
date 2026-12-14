# 大肥鱼讲解 · Dafeiyu Presenter

给一段旁白，让大肥鱼开口讲解。可以全屏开场，演示操作时切到录屏上的圆形画中画，也可以添加中文字幕、导出透明 MOV。

![大肥鱼先全屏出镜，再切到口型示意图右侧的圆窗](examples/preview.gif)

可以作为 [Codex Skill](#安装为-codex-skill) 调用，也可以单独运行 Python 工具。默认使用去掉原背景的大肥鱼示例图，根据音频调整口型。公开版不含原始视频、私人动作库、音色或模型权重。

## 快速开始

准备 Python 3.11 和包含 `libx264`、`aac`、`qtrle`、`pcm_s16le` 编码器的 [FFmpeg](https://ffmpeg.org/download.html)。把 `ffmpeg` 加入 `PATH`。如果使用未加入 `PATH` 的 FFmpeg，设置 `DAFEIYU_FFMPEG` 指向其可执行文件。

```sh
git clone https://github.com/xzmliuxigua/dafeiyu-presenter.git
cd dafeiyu-presenter
```

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/presenter.py doctor
.\.venv\Scripts\python.exe scripts/presenter.py demo --out demo.mp4
```

**macOS / Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/presenter.py doctor
.venv/bin/python scripts/presenter.py demo --out demo.mp4
```

打开 `demo.mp4` 查看 5 秒 1080p 样片。合成测试音驱动口型，画面在 2.1 秒切换到圆窗。装好依赖后可在 CPU 上离线渲染。默认导出 H.264 MP4，已有文件不会被覆盖。

## 安装为 Codex Skill

将项目文件放到 `~/.agents/skills/dafeiyu-presenter/`，使 `SKILL.md` 直接位于该目录。仅供当前项目使用时可放到项目根目录下的 `.agents/skills/dafeiyu-presenter/`。保留 `scripts/`、`agents/` 和 `examples/`，不要覆盖已有的同名技能。请在最终安装目录执行快速开始中的虚拟环境和依赖安装步骤，避免复制其他路径下的 `.venv`。

在 Codex 中打开新会话，附上录屏和旁白，即可这样调用。

> 用 $dafeiyu-presenter 讲解这段录屏。先全屏说清用途，开始操作后切到右下角，加中文字幕。遮挡按钮时隐藏圆窗。

## 使用自己的动作片段

后续命令中的 `python` 指上述虚拟环境的解释器。未激活时，Windows 上用 `.\.venv\Scripts\python.exe`，macOS 和 Linux 上用 `.venv/bin/python`。

把有权使用的 1920×1080 片段放在仓库外。设置 `DAFEIYU_ASSETS` 指向含 `clips` 子目录的素材库。例如，编号 `34` 对应 `clips/c34_1080p.mp4`，编号 `1` 对应 `clips/c01_1080p.mp4`。

**Windows PowerShell**

```powershell
$env:DAFEIYU_ASSETS = 'C:\path\to\your\assets'
python scripts/presenter.py demo --clip 34 --out fish-demo.mp4
```

**macOS / Linux**

```sh
export DAFEIYU_ASSETS="$HOME/media/dafeiyu"
python scripts/presenter.py demo --clip 34 --out fish-demo.mp4
```

编号范围为 1 至 999。省略 `--clip` 即可使用内置大肥鱼。两种方式均使用示例图板和合成测试音。

## 用真实稿件渲染

把剪辑完成的录屏和干净旁白保存在工作区，然后用镜头卡指定何时全屏、画中画或隐藏角色。时间以秒计，从旁白开始算起。

```powershell
python scripts/presenter.py render --audio voice.wav --background screen.mp4 --shots examples/shots.json --captions examples/lines.json --out explained.mp4
```

`screen.mp4` 可以换成静态图片。背景视频原声会被忽略，输出时长由旁白决定。示例时间轴需要至少 3.6 秒的音频，使用自己的稿件时请调整以下两个文件。

- [shots.json](examples/shots.json) 中的 `at` 指镜头开始的秒数，`view` 可选全屏 `full`、圆窗 `pip` 或隐藏 `off`。`left`、`top` 为圆窗左上角的像素坐标，`size` 为直径。每条镜头从命令行默认值开始，按需设置 `clip` 切换动作。
- [lines.json](examples/lines.json) 中的 `start` 和 `end` 为字幕起止秒数，`sub` 为单行字幕。按时间顺序填写，各条不要重叠。

只需要带透明背景的圆窗时，省略 `--background` 并输出 MOV。

```sh
python scripts/presenter.py render --audio voice.wav --view pip --size 320 --left 1520 --top 552 --out presenter.mov
```

自有正面角色图可用 `--avatar face.png --mouth X Y`。图片需为 1920×1080，将 `X Y` 换成嘴部中心的像素坐标。画中画会裁取画面正中央的正方形区域。

## 可选本地配音

已有旁白可跳过这一节。从文字生成配音需要兼容的 [IndexTTS](https://github.com/index-tts/index-tts) 本地环境、CUDA 版 PyTorch 和授权参考音频。`voice` 依赖支持 `aux_paths` 和 `use_qwen_emo` 两个初始化参数的 `IndexTTS2` 实现。部分上游版本不支持这两个参数。

`DAFEIYU_TTS` 指向源码目录，默认使用该目录下的 `.venv`，也可用 `DAFEIYU_TTS_PYTHON` 指定 Python 3.11 解释器。请预先准备 `checkpoints_2/` 或 `checkpoints/` 中的模型配置、权重和完整 `hf_cache/`。工具不会下载缺失的文件。`doctor --voice` 检查配音文件是否存在，不加载模型或验证 CUDA 和接口兼容性。

```powershell
$env:DAFEIYU_ASSETS = 'C:\path\to\your\assets'
$env:DAFEIYU_TTS = 'C:\path\to\IndexTTS'
python scripts/presenter.py doctor --voice
python scripts/presenter.py voice --script examples/script.json --out voice-output
python scripts/presenter.py render --audio voice-output/voice.wav --shots voice-output/shots.json --captions voice-output/lines.json --background screen.mp4 --out explained.mp4
```

配音参考文件名为 `speaker.wav` 或 `speaker.mp3`。参考旁白、可选情绪音频 `emo_calm.wav`、`emo_curious.wav`、`emo_happy.wav`、语音稿和模型缓存均由用户自行提供，工具不会下载或自动采集素材。情绪音频只在稿件明确写入 `mood` 时需要。

## 限制

- 请使用与旁白时长对齐的最终录屏。工具不会自动操作软件窗口或验证功能，按钮、步骤与结果需要按实际界面核对。
- 动作视频的自动追踪只扫描画面中央的 `x=754–1154, y=620–790` 区域，依赖偏暖的明亮肤色。固定机位的角色定位不准时可用 `--mouth X Y` 指定嘴部中心并检查效果。
- 口型依据音量和过零率变化开合，不能复现完整音素或逐字同步，也不能可靠追踪任意真人脸部。
- 字幕及 `--label` 名牌需要支持所用字符的字体。用 `DAFEIYU_FONT` 可指定字体文件。
- 透明 MOV 的 `full` 镜头会覆盖整个画幅。叠加到录屏时可从 `pip` 开始。

## 许可

代码按 [MIT 许可](LICENSE) 发布。`examples/dafeiyu.jpg` 和 `examples/preview.gif` 用于演示，角色形象不在代码许可范围内。转载或用于其他产品前请核实形象使用权限。IndexTTS、模型、声音及用户提供的素材分别遵守各自的使用条件。
