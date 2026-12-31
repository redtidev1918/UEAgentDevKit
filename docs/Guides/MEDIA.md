# 视觉与媒体

## 用 OBS 录制公开玩家演示

### 运行层级选择（Windows 公开演示默认推荐 Packaged Development）

在 Windows 上录公开演示，优先用 Development 独立包。调试时用编辑器，验收正式发行包时用 Shipping。下面列出三种运行方式各适合什么任务。

| 运行层级 | 适用场景 | 说明 |
| --- | --- | --- |
| **Level 1：Editor Runtime**（`UnrealEditor -game` / PIE） | 开发调试（Blueprint / AnimBP / Niagara / 快速功能验证） | 未烘焙模式启动时主线程同步执行 `AssetRegistryGather`（实测可达 ~27 s）并加载编辑器插件，易出现窗口黑屏与 OBS Hook 重试；仅作为经过验证的备用录制路径。 |
| **Level 2：Packaged Development**（Win64 Development 独立包） | **Windows 公开玩家演示默认推荐** | 读取已烘焙的 `AssetRegistry.bin` 与 `.pak`（初始化 `< 0.01 s`，实测数秒进入主菜单），无需启动编辑器、保留调试日志能力，窗口与单应用音频采集稳定。 |
| **Level 3：Packaged Shipping**（Win64 Shipping 独立包） | 最终交付与发布验收 | 校验真实发行构建的启动、性能与端到端行为。 |

1. 在 OBS Studio 绑定实际游戏窗口与游戏声。优先选择平台支持的硬件编码器。Windows NVIDIA 环境优先 NVENC，Apple Silicon 使用 OBS 提供的 Apple VideoToolbox 硬件编码，其他环境按设备能力选择。分辨率和帧率按项目交付规格设置。Windows RTX 3060 示例使用了 NVENC 和 30 fps。[OBS 硬件编码说明](https://obsproject.com/kb/hardware-encoding)
2. 开录前逐镜头标出玩家输入、菜单入口和可用视角。使用实际游戏构建和正常游戏状态。删除需调试视角、直接调用游戏函数、瞬移、注入状态或绕过菜单的镜头。录制脚本只控制 OBS，游戏由玩家操作。
3. 录一小段样本（此例用 15 秒），涵盖菜单、游戏动作及对应声音。完整解码，检查黑帧、冻结、音画同步、帧间隔与 OBS 渲染／编码漏帧。发现问题先修复采集源或配置。Windows 可用仓库的 `scripts/obs-player-sample.ps1` 调用现有 `media record` 命令。
4. 从菜单经玩法到结算，OBS 全程一次启动、一次停止。保存原始文件、构建提交、输入时间点、OBS 日志、起止时间和 SHA-256。[四级验收](../Agent/VERIFICATION.md)

### 录制前的只读检查

开游戏或 OBS 前，分别确认这次要录的包、存档和 OBS 配置，并记下结果。包没变，沿用有效的指纹核对记录，不用在同一轮再算一遍。

新局使用独立用户目录时跳过旧档搜索。必须续档时，只查项目指定的存档目录本层，不递归扫打包目录或用户数据根目录。给存档查询设实际执行期限，例如 10 秒；进度通知超时不会结束命令。超时只停这条查询，报告步骤和路径，不关游戏、不停已有录制，也不因此重打包。

## UE 冷启动与 OBS 窗口捕获

编辑器可执行文件以 `-game` 启动时，进程存在不代表游戏窗口已创建，更不代表已经有可捕获的首帧。启动期间可能先创建黑色顶层 `UnrealWindow`，随后在 `FEngineLoop::Init()` 中同步加载编辑器模块、插件和未烘焙项目的 Asset Registry。主线程尚未进入正常消息循环时，窗口可能长时间无法重绘或响应拖动；这不应直接归因于 OBS、Shader 编译或 GPU 性能。

一次 UE 5.8 项目实测中，`UnrealEditor.exe -game` 的 `AssetRegistryGather` 耗时约 27.17 秒，`FEngineLoop::Init()` 完成约 36 秒，地图就绪约 36.3 秒。移除 `-NoSplash` 后，UE 启动闪屏约 1.27 秒出现，但初始化和地图就绪耗时基本不变。该数据是特定工程与机器的诊断案例，不是引擎性能保证。

录制前应将游戏启动与 OBS 录制分离，并按以下阶段确认就绪：

1. 游戏进程已启动且仍存活。
2. 出现属于该 PID 的可见顶层 `UnrealWindow`；不要把 `SplashScreenClass` 启动画面当作游戏窗口。
3. 窗口客户区尺寸与目标分辨率一致。
4. 引擎已完成初始化、地图已就绪，且首帧确实呈现；窗口不再处于 hung 状态。
5. 再配置或验证 OBS 的精确窗口视频源和同一目标进程的音频源，完成 15 秒样本后才开始正式录制。

不要在 UE 冷启动和 Asset Registry 扫描期间反复尝试 Game Capture Hook。进程存在、HWND 出现、窗口尺寸正确和首帧呈现是不同状态，必须分别验证。仅看到启动闪屏或黑色窗口不能开始录制。

对于编辑器启动的 `-game`，保留启动闪屏（不要仅为隐藏加载过程而使用 `-NoSplash`），并先独立启动、等待就绪，再复用现有窗口进行 sample/record。若本机已有可用的 Win64 Development 独立包，可优先评估使用 Cook/Stage 后的游戏进程；但必须先验证包与当前源码/资产基线一致、主菜单和关键玩法正常、音频及窗口捕获正常。打包不是无需验证的自动修复，也不能假定所有项目都会瞬间启动。

捕获方式应按目标进程和实际 D3D12 窗口验证。Game Capture Hook 失败时，不要在同一轮同时更改 RHI、编码器、分辨率和 OBS 配置。可在专用 OBS 场景中单独评估 Windows Graphics Capture（WGC），并显式选择 WGC 方法（当前诊断要求 `method=2`，避免 Auto 回退到 BitBlt）；记录源表面尺寸、预览画面、音频目标和完整解码结果。当前交互录制的自动场景准备路径使用 Game Capture，WGC 需要显式配置/验证，不能假定自动准备会替换为 WGC。

## 半自动交互录制（Windows）

现有 `ueagent media record --seconds` 继续用于 15 秒试录。正式试玩使用 `--interactive` 交互式录制模式，复用 OBS WebSocket、窗口校验和输出分析，不另写一套录制器。游戏由玩家操作；可执行文件、启动参数、OBS 场景、输出目录和停止热键由项目侧 JSON 配置提供（示例见 `scripts/obs-interactive-record.example.json`；OBS 密码只通过 `OBS_PASSWORD` 环境变量传入，不写入配置或日志）。

~~~powershell
# 15 秒试录（复用固定时长模式与同一份项目配置）
ueagent media record --config my-game.json --seconds 15

# 交互式正式录制：确认 OBS 已在录且计时与字节数推进后才提示「可以开始玩」
ueagent media record --config my-game.json --interactive

# 无需切回 OBS，随时查询当前录制状态，或作为备用方式安全停录本会话
ueagent media record-status --run C:\CaptureRuns\MyGame
ueagent media record-stop --run C:\CaptureRuns\MyGame
~~~

1. **准备与试录。** 确认进程和窗口、OBS 捕获源、可写输出目录及空间。OBS 正在录别的内容、窗口匹配不唯一或采集源不符时，直接拒绝开录，也不改现用配置。回看 15 秒样本；检查黑屏／冻结、可读画面及已知有声动作，不能只看有没有音轨。
2. **开录后再叫玩家开始。** 在游戏主菜单开录。查询 OBS，确认正在录制且计时与输出字节数均在增长后，才报告「🔴 已开录，可以开始玩！」。期间通过 `ueagent media record-status` 提供状态查询，区分未录、准备中、试录、正式录制、正在收尾、正在写文件、已完成、待复核及失败。
3. **由玩家结束。** Windows 默认注册全局热键 `ctrl+shift+f9`（游戏在前台有焦点时生效），或使用显式停止命令 `ueagent media record-stop`。收到信号后留默认 2 秒收尾再停；不按固定时长或猜测画面自动停。重复按热键或重复停录只执行一次 `StopRecord`；WebSocket 短暂断开时自动重连并先查询 OBS 实际状态，只有能确认仍属于本会话时才继续控制，不能确认时保留原片、标为 `NEEDS_REVIEW`，不停别人的录制。
4. **停录后验文件。** 等 OBS 停止且文件写完，完整解码，检查黑屏、冻结和静音，报告输出路径、时长、SHA-256 及未通过项。每次录制生成独立会话目录与记录，不记录凭据、不覆盖之前的素材。

平台边界：全局停止热键目前仅在 Windows 实测支持；macOS 保留现有 `--seconds` 路径，不宣称支持未实测的交互停止键。

## 剪辑录制

完整版保持原始顺序，仅允许纯等待段加速并标明倍速、叠加字幕及提取干净的封面。失败后从头重录，每次单独保留。精华版从已验收完整版取一个连续区间。FFmpeg 拼接可用于宣传混剪、画面对比或诊断片段。

固定步长导出和视口诊断见[采集方法](OFFSCREEN_CAPTURE.md)。

### 检查、对照和剪辑游戏画面

安装 media 可选依赖，把 FFprobe 加入 PATH，或将 `FFPROBE` 设为其可执行文件。源码安装用 `python -m pip install ".[media,windows]"`。窗口采集会在开始前核对可执行文件、PID、可见的 Unreal HWND。编辑器可先用 `ueagent windows --project PROJECT` 定位。打包版使用 Binaries/Win64 中实际运行的游戏程序。每个客户端分别选择 HWND 和输出目录。窗口采集输出无声视频；原有 PIE 录制可采集视口和游戏主混音。

~~~powershell
# 启用独占 OBS 的 WebSocket 鉴权，在当前会话设置 OBS_PASSWORD。
# 关闭全部全局桌面音频和麦克风，选取唯一窗口标题，优先级设为标题必须匹配。
# 从 WebSocket 读取两种源的设置时，确认 priority=1。此检查需要 0.8.1 或更高版本。
# Game Capture 指定单个窗口，Window Capture 显式选择 Windows Graphics Capture。
ueagent media windows --exe "$exe"
ueagent media record --scene Game --exe "$exe" --pid $gamePid --hwnd $hwnd --seconds 15 --run .
ueagent media window --exe "$exe" --pid $gamePid --hwnd $hwnd --seconds 8 --width 1280 --fps 30 --run .
ueagent media analyze first.mp4 --run .
ueagent media compare-video first.mp4 side.mp4 --before-offset 1.2 --after-offset 2.4 --seconds 3 --labels "Player" "Side" --speed 0.5 --run .
~~~

先在两份日志里找到同一个事件，再选偏移量。画面内时钟显示导出视频的已播放时长。动作速度变化时分段对齐。先读缩略图，再按黑帧、冻结与静音提示检查具体区间。功能结果以游戏断言核对。在 `media.json` 旁记录输入、事件、构建和本地成片路径。

在 macOS 上安装当前 DevKit 对应的 media 扩展，例如运行 `uv tool install "ueagentdevkit[media]"`。验收表里的 v0.11.0 是历史记录，不要求安装旧版。为运行 `ueagent` 的应用及 OBS 启用「屏幕与系统音频录制」权限，并让 UE 窗口保持可见。`media windows --exe` 传入 `Contents/MacOS` 内的可执行文件，再将返回的数字窗口 ID 作为 `--hwnd`。OBS 使用只有一个「macOS 屏幕采集」源的专用场景，选择「窗口采集」和该窗口，取消该源静音并禁用全局音频输入，录制目录须与 `--run` 位于同一卷。独立的 `media window` 在 macOS 15 以上使用 ScreenCaptureKit，采集窗口所属应用的音频。录制时长、冻结检测与音画对齐状态见功能对等矩阵。 独立录制器不会激活自身应用。遇到冻结告警时，对照 ScreenCaptureKit 源状态、原生文件和成片的帧数与时间戳。音画同步用多组配对画面和游戏声音标记核对。任一标记缺失时保留该区间的帧与日志，验收状态记为未完成。

进一步剪辑直接使用 FFmpeg。下例将两个诊断片段拼接到新文件。支持 libass 的版本可用 `subtitles=captions.srt` 加字幕。转场、音频混合与音量、叠加和多画面可用 `xfade`、`amix`、`volume`、`blend` 和 `xstack`。需要暂停或恢复诊断录制时，用只含指定窗口和游戏音频的独占 OBS 实例。obsws-python 的请求客户端提供 `start_record`、`get_record_status`、`pause_record`、`resume_record` 和 `stop_record`，停止后保存返回的路径。遇到共享实例或正在进行的录制时停止操作。

~~~powershell
ffmpeg -n -ss 1 -t 2 -i game.mp4 -ss 5 -t 2 -i game.mp4 -filter_complex "[0:v][1:v]concat=n=2:v=1:a=0[out]" -map "[out]" -c:v libx264 -pix_fmt yuv420p demo.mp4
ueagent media analyze demo.mp4 --run .
~~~

### 查找某一帧或一次切镜

FFmpeg 的 select 从零开始编号解码帧。可变帧率视频之间用呈现时间对齐。下面分别提取第 42 号帧、前四秒的编码关键帧，以及超过阈值的场景变化画面。对长片先限制时间区间，再核对时间戳与相邻帧。

~~~powershell
ffmpeg -n -i game.mp4 -vf "select=eq(n\,42)" -frames:v 1 frame42.png
ffmpeg -n -skip_frame nokey -i game.mp4 -t 4 -fps_mode vfr key-%03d.png
ffmpeg -n -i game.mp4 -t 4 -vf "select=gt(scene\,0.35),showinfo" -fps_mode vfr scene-%03d.png
~~~

半透明叠加与逐像素差异需要先统一裁剪、宽高比、分辨率、事件偏移和帧率。两路对齐后交给 `blend=all_opacity=0.5` 或 `blend=all_mode=difference`。解释差异时同时检查机位、照明和动画阶段。[FFmpeg 过滤器](https://ffmpeg.org/ffmpeg-filters.html)


> FFmpeg concat 禁止用于一镜到底玩家演示完整版；不同场次拼接成连续试玩一律禁止。
