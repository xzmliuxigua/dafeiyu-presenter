# 大肥鱼讲解 · Dafeiyu Presenter

导入一段旁白，让大肥鱼跟着音量开口讲解。内置 24 个动作，包括挥手、点赞、指引、两手比较和告别。

这是采用 [Agent Skills](https://agentskills.io) 目录结构的通用技能，不是 Codex 插件。Antigravity、Codex、Claude Code 等支持该格式的 Agent 可读取同一份 `SKILL.md` 并调用本地脚本；不支持自动发现技能、但能读取本地文件并执行终端命令的 Agent，也可以按路径使用。不依赖 OpenAI API、Codex 登录或专有工具。

| 你想做什么 | 下载后怎么用 |
| --- | --- |
| 现在就试 | 下载 [Dafeiyu.html](https://github.com/xzmliuxigua/dafeiyu-presenter/releases/latest/download/Dafeiyu.html)，用桌面 Chrome 或 Edge 打开，选动作、导入旁白、导出视频。无需安装 Python。 |
| 拖进剪映或 Premiere | 解压 [24 段 MP4 动作包](https://github.com/xzmliuxigua/dafeiyu-presenter/releases/latest/download/dafeiyu-clips.zip)，按预览图挑选 `clips/` 中的编号。每段 3 秒，1080p、24 fps、深青色背景、无音轨。 |
| 用 Agent 或导出 1080p | 解压 [完整 Skill](https://github.com/xzmliuxigua/dafeiyu-presenter/releases/latest/download/dafeiyu-presenter.zip)，按下方步骤运行。所有动作已内置，无需另下素材包。 |

![大肥鱼先全屏出镜，再切到口型示意图右侧的圆窗](examples/preview.gif)

浏览器版完全在本机运行。可先用 5 秒合成测试音试听。导出时保持标签页可见，切到后台会取消录制。导出为 720p 有声视频，优先 WebM，具体格式取决于浏览器。需要叠加录屏、字幕、1080p MP4 或透明 MOV 时请用 Python 版。

## 24 个动作

[查看编号、使用场景和动作名称](MOTIONS.md)。动作由程序驱动公开示例形象生成，不重画角色眼睛。仓库不含私人视频、音色或模型权重。

![24 个内置动作对照图](examples/motions.jpg)

## Python 版快速开始

安装 Python 3.11 并解压完整 Skill。在 Windows 上双击 `Start-Windows.cmd` 可生成样片，也可以把一段旁白拖到它上面。macOS 和 Linux 在解压目录运行 `python3 start.py`，传入旁白时用 `python3 start.py voice.wav`。首次启动会联网安装依赖到项目 `.venv`，系统找不到 FFmpeg 时会安装 `imageio-ffmpeg`。样片写入 `demo/`，讲解视频写入音频所在目录，重名时自动追加数字。

如需选择具体动作，先运行启动器，再用项目虚拟环境的 Python 执行以下命令。Windows 可将 `python` 换成 `.\.venv\Scripts\python.exe`，macOS 和 Linux 换成 `.venv/bin/python`。

```sh
python scripts/presenter.py motions
python scripts/presenter.py demo --motion welcome --out welcome.mp4
python scripts/presenter.py render --audio voice.wav --motion point_left --out result.mp4
```

只给旁白时，默认的 `auto` 会在常用讲解动作间每 3 秒轮换，不分析音频里的词义。要逐句指定动作，请在镜头表里写 `motion`。使用可选的本地配音时，[script.json](examples/script.json) 中各句的可见 `shot` 可按中英文关键词自动选择动作。手动指定动作时，以指定值为准。

## 手动安装与源码构建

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

## 在不同 Agent 中安装

将完整项目放入下表对应目录，使 `SKILL.md` 直接位于 `dafeiyu-presenter/` 下，而不是再套一层同名目录。表中项目目录相对于工作区根目录，`~` 代表用户主目录，在 Windows 上通常是 `%USERPROFILE%`。

| 客户端 | 仅当前项目 | 用户级安装 |
| --- | --- | --- |
| Antigravity App / CLI / IDE | `.agents/skills/dafeiyu-presenter/` | `~/.gemini/config/skills/dafeiyu-presenter/` |
| Codex | `.agents/skills/dafeiyu-presenter/` | `~/.agents/skills/dafeiyu-presenter/` |
| Claude Code | `.claude/skills/dafeiyu-presenter/` | `~/.claude/skills/dafeiyu-presenter/` |

Antigravity 和 Codex 可以共用同一项目下的 `.agents/skills/dafeiyu-presenter/`。Antigravity 的旧版 IDE 目录 `.agent/skills/`、`~/.gemini/antigravity/skills/` 仍有兼容支持，新安装优先使用表中的路径。客户端版本不同，自动发现位置可能变化，依据各自官方文档核对：[Antigravity](https://antigravity.google/docs/skills/)、[Codex](https://developers.openai.com/codex/skills/)、[Claude Code](https://code.claude.com/docs/en/skills)。此表说明技能格式和发现路径，不代表已对所有客户端逐一完成端到端测试。

保留完整目录中的脚本、示例和文档，不要覆盖已有的同名技能。`agents/openai.yaml` 只提供 Codex 的可选界面信息，其他客户端无需读取它，也不需要改成 Codex 格式。请在最终安装目录执行快速开始中的虚拟环境和依赖安装步骤，避免复制其他路径下的 `.venv`。渲染需要读取素材、写入输出及执行终端命令的权限；首次安装依赖需要联网，配好后渲染可在本机离线执行。可选 IndexTTS 配音另需自行准备环境和授权声音。

安装后重新开启会话，附上录屏和旁白。无需指定客户端专属的调用符号，可以直接说：

> 使用 dafeiyu-presenter 技能讲解这段录屏。先按技能说明检查环境；已确认的制作方案沿用，未确认部分遵守当前项目的视频审批流程。正式制作时先全屏说清用途，开始操作后切到右下角，加中文字幕。遮挡按钮时隐藏圆窗。

在 Codex 中仍可用 `$dafeiyu-presenter` 显式选择；Claude Code 中可用 `/dafeiyu-presenter`。自然语言能否自动触发由客户端决定。

### 未自动发现技能的 Agent

不必为每个客户端复制或改写一套技能。将完整目录放到 Agent 能访问的位置，提供实际绝对路径：

> 先读取「技能目录的绝对路径/SKILL.md」，再按其中说明处理我的录屏和旁白。脚本和示例相对于这份 SKILL.md 所在目录解析，不要依赖当前工作目录；输入和输出使用我的项目绝对路径。

核心功能也可以不经过 Agent，直接运行前面的 `python scripts/presenter.py` 命令。只有普通聊天、不能读取本地文件或执行命令的客户端，无法独立完成本机渲染。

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
