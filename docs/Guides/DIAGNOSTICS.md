# 诊断运行中的游戏

## 按问题选择诊断方法

| 要回答的问题 | 第一步 | 要保留的证据 |
| --- | --- | --- |
| 哪段 C++ 在实际运行？ | 让 UBT 为编辑器目标生成编译数据库，用 Agent 的 clangd 查定义和引用，再沿地图与类默认值找到实际消费者。 | 引擎、目标、源文件、诊断 |
| 卡在了哪条线程？ | 在问题动作前后录制 Insights Trace，无界面导出计时器。显示帧间隔用 PresentMon；需要定位某次绘制时再打开 RenderDoc。 | Trace、事件边界和筛选后的 CSV |
| 另一名玩家看到了变化吗？ | 运行游戏已有联机用例或 Gauntlet 节点，启动服务端和两个客户端，断言各自拥有的 Pawn、权威与远端状态，再断开一人。 | 各角色日志、构建、地图、传输方式、输入与断言 |
| 游戏用了哪个资产？ | 在 Editor Python 查询 Asset Registry，载入指定资产，读骨架和材质槽，再从正式地图或 Pawn 确认引用。修改后重启读回。 | 对象路径、重启读回值 |
| 能恢复这份输入吗？ | 做 Hygiene 空间预检与归档验证。使用独立 restic 仓库时执行 `restic check --read-data`，恢复到新目录，比较两份文件的 SHA-256。 | 快照 ID、恢复路径和哈希 |

### 索引 UE 模块，导出性能统计

PowerShell 中将 `$engine` 设为引擎根目录，`$project` 设为工程文件绝对路径，`$run` 设为新证据目录。将编辑器目标名和 `$source` 替换为项目实际值。UBT 提供 UHT 生成头和 UE 宏的编译参数。检查 clangd 日志是否命中了该文件的编译命令。

~~~powershell
& "$engine/Engine/Build/BatchFiles/Build.bat" -Mode=GenerateClangDatabase MyGameEditor Win64 Development "-Project=$project" "-OutputDir=$run"
clangd "--compile-commands-dir=$run" "--check=$source"
~~~

在执行测试的进程添加 `-trace=frame,cpu,gpu -tracefile=...`，用绝对路径执行下例，打开 CSV 核对计数和时间单位。比较前后两次性能时应固定输入、地图、构建配置、分辨率和预热区间。固定步长与截图读回会影响帧时间。

~~~powershell
"TimingInsights.ExportTimerStatistics `"$run/timers.csv`"" | Set-Content "$run/export.rsp" -Encoding ascii
& "$engine/Engine/Binaries/Win64/UnrealInsights.exe" "-OpenTraceFile=$run/game.utrace" -NoUI -AutoQuit "-ExecOnAnalysisCompleteCmd=@=$run/export.rsp"
~~~

PresentMon 2.x 可用 `--process_id PID --timed 15 --terminate_after_timed --output_file frames.csv`；引擎附带的 1.8 使用单横杠选项。选择同一交换链、同一游戏阶段内大于零的帧间隔，按毫秒排序，用最近秩计算 P95、P99。报告中写明 1% Low 的算法，例如用 1000 除以最慢 1% 帧间隔的均值。本次账号启动 ETW 会话时被拒绝。需要检查具体 Draw Call 或渲染目标时，用 RenderDoc 手动检查事件和管线状态。[PresentMon CLI](https://github.com/GameTechDev/PresentMon/blob/main/README-ConsoleApplication.md) · [Insights 导出](https://dev.epicgames.com/community/learning/knowledge-base/lwx6/unreal-engine-unreal-insights-automated-trace-analysis-and-csv-export) · [Gauntlet](https://dev.epicgames.com/documentation/en-us/unreal-engine/running-gauntlet-tests-in-unreal-engine)

### 在自己的工程复做诊断

- **Gameplay C++。** 在 clangd 客户端指定 UBT 生成的编译数据库。从真实类头文件跳到一个重写方法的定义，从第二个源文件查引用，再用类型层次打开引擎基类。在 `Intermediate/Build/.../Inc/<Module>/UHT/*.gen.cpp` 中找到反射包装调用并跳回游戏函数，记录文件和行号。导航失败时先用 UBT/UHT 构建目标，再判断是否需要改源码。
- **帧耗时。** 用同一构建、输入和实时模式运行两次，保留两份事件文件与 Trace。在上面的响应文件中写入 `TimingInsights.ExportTimingEvents "D:/run/ticks.csv" -threads=GameThread -timers=FEngineLoop::Tick -columns=StartTime,EndTime`。Windows 下引号内的路径使用正斜杠。按动作区间选择连续引擎帧，计算墙钟间隔，分别报告 GPU 查询和整段 Trace 的 Tick 分布。两个区间对齐后即可结束，缺失的时钟单独注明。
- **打包联机。** 先执行 `RunUAT.bat RunUnreal -project=GAME.uproject -build=STAGED_DIRECTORY -platform=Win64 -configuration=Development -test=UE.BootTest`。再替换为 `-test=UE.NetworkAutomation.ListenServer -map=/Game/Maps/YOUR_MAP -clientip=127.0.0.1`。保留各角色日志。工程负责提供测试输入，断言两个不同所有者、权威和远端位移，并在断言完成后显式退出。两人加入后节点超时只证明建立了连接。项目已有打包测试提供同类断言和退出机制时，可直接使用。
- **开发效率取证。** 修复前后用 `ueagent run --project GAME.uproject --native --test Full.Test.Name` 运行同一用例。用可重复的 `--editor-arg` 与项目测试脚本的插件配置对齐。二进制未变时加 `--skip-build`。从每次运行的 `commands.jsonl` 统计构建和测试，保留失败与通过的 UE 报告，并写明实际读到的界面、游戏状态或工作量。帧率或开发效率收益需要单独的可比基线。

### 复现低分辨率场景

在一次性 D3D12 游戏宿主中启用 UE 的 RenderDoc 插件，将插件的二进制路径指向官方工具安装目录，以 `-AttachRenderDoc` 启动并等待游戏 HUD 出现。本例在 960×540 窗口设置 `r.ScreenPercentage 50` 后执行 `renderdoc.CaptureFrame`。保存 Saved/RenderDocCaptures 中的 RDC 和 SHA-256。缩略图保留画面症状，XML 保留真实 D3D12 命令。

~~~powershell
renderdoccmd thumb -o frame.png $capture
renderdoccmd convert -f $capture -o frame.xml -c xml
Get-FileHash -Algorithm SHA256 $capture
~~~

在 `RSSetViewports` 中读取 Width 与 Height，或在 RenderDoc 事件浏览器选中绘制调用并检查光栅器视口。保留抓帧和测量结果。本例的 XML 约 0.8 GB，可从 RDC 再生成。

### 查找某一帧或一次切镜

FFmpeg 的 select 从零开始编号解码帧。可变帧率视频之间用呈现时间对齐。下面分别提取第 42 号帧、前四秒的编码关键帧，以及超过阈值的场景变化画面。对长片先限制时间区间，再核对时间戳与相邻帧。

~~~powershell
ffmpeg -n -i game.mp4 -vf "select=eq(n\,42)" -frames:v 1 frame42.png
ffmpeg -n -skip_frame nokey -i game.mp4 -t 4 -fps_mode vfr key-%03d.png
ffmpeg -n -i game.mp4 -t 4 -vf "select=gt(scene\,0.35),showinfo" -fps_mode vfr scene-%03d.png
~~~

半透明叠加与逐像素差异需要先统一裁剪、宽高比、分辨率、事件偏移和帧率。两路对齐后交给 `blend=all_opacity=0.5` 或 `blend=all_mode=difference`。解释差异时同时检查机位、照明和动画阶段。[FFmpeg 过滤器](https://ffmpeg.org/ffmpeg-filters.html)

### 检查实际交付目录

使用项目现有的 RunUAT BuildCookRun 或 BuildGraph 脚本和既定地图清单、构建配置。启动打包目录内的可执行文件，记录哈希，从正式入口验收。Gauntlet 使用项目节点名运行 `RunUAT RunUnreal -project=... -build=... -test=...`，节点负责指定角色和游戏通过条件。每个客户端单独保留日志。复制问题可启用 Network Insights，只有引擎事件不足以解释传输现象时再按需用 TShark。

发布时可以对指定源码或交付目录执行上游工具。`gitleaks git . --redact` 检查历史中的凭据，`syft dir:STAGE -o spdx-json=sbom.json` 生成交付目录软件清单，`osv-scanner scan source -r STAGE` 检查支持的依赖清单。报告保存在本地，许可证结果与上游声明逐项核对。这些命令属于操作指南。[Gitleaks](https://github.com/gitleaks/gitleaks) · [Syft](https://github.com/anchore/syft) · [OSV-Scanner](https://google.github.io/osv-scanner/usage/scan-source)

### 检查资产与移植依据

先看工程源码、导入设置和引用数据。Editor Python 中用 `unreal.AssetRegistryHelpers.get_asset_registry()` 按类枚举资产，载入指定网格，用 `mesh.get_editor_property("skeleton")` 和 `mesh.get_editor_property("materials")` 读取骨架与材质。动画变更要核对源曲线、重定向、压缩求值和实际 Pawn 上的姿态。外部交换文件输出到新目录。需要 Blender 时可用 `blender --background --factory-startup --python inspect_asset.py -- input.fbx` 执行工程自己的检查脚本；此项仅提供操作指导。

移植研究记录原版修订、许可证、源码函数或资源路径、实测输入与行为。游戏资产与研究结果保存在获授权的工程。已有 PCK Inspector 可读取其支持的包。只有源码或元数据无法回答具体问题时才选格式专用工具。本次已验证工作流没有使用动态插桩或二进制反编译。

### 检查、对照和剪辑游戏画面

安装 media 可选依赖，把 FFprobe 加入 PATH，或将 `FFPROBE` 设为其可执行文件。源码安装用 `python -m pip install ".[media,windows]"`。窗口采集会在开始前核对可执行文件、PID、可见的 Unreal HWND。编辑器可先用 `ueagent windows --project PROJECT` 定位。打包版使用 Binaries/Win64 中实际运行的游戏程序。每个客户端分别选择 HWND 和输出目录。窗口采集输出无声视频；原有 PIE 录制可采集视口和游戏主混音。

~~~powershell
# 启用独占 OBS 的 WebSocket 鉴权，在当前会话设置 OBS_PASSWORD。
# 关闭全部全局桌面音频和麦克风，选取唯一窗口标题，优先级设为标题必须匹配。
# 从 WebSocket 读取两种源的设置时，确认 priority=1。此检查需要 0.8.1 或更高版本。
# Game Capture 指定单个窗口，Window Capture 显式选择 Windows Graphics Capture。
ueagent media windows --exe "$exe"
ueagent media record --scene Game --exe "$exe" --pid $gamePid --hwnd $hwnd --seconds 8 --run .
ueagent media window --exe "$exe" --pid $gamePid --hwnd $hwnd --seconds 8 --width 1280 --fps 30 --run .
ueagent media analyze first.mp4 --run .
ueagent media compare-video first.mp4 side.mp4 --before-offset 1.2 --after-offset 2.4 --seconds 3 --labels "Player" "Side" --speed 0.5 --run .
~~~

先在两份日志里找到同一个事件，再选偏移量。画面内时钟显示导出视频的已播放时长。动作速度变化时分段对齐。先读缩略图，再按黑帧、冻结与静音提示检查具体区间。功能结果以游戏断言核对。在 `media.json` 旁记录输入、事件、构建和本地成片路径。

进一步剪辑直接使用 FFmpeg。下例裁出两段无声画面并拼接到新文件。支持 libass 的版本可用 `subtitles=captions.srt` 加字幕。转场、音频混合与音量、叠加和多画面可用 `xfade`、`amix`、`volume`、`blend` 和 `xstack`。需要随时暂停或恢复时，用只含指定窗口和游戏音频的独占 OBS 实例。obsws-python 的请求客户端提供 `start_record`、`get_record_status`、`pause_record`、`resume_record` 和 `stop_record`，停止后保存返回的路径。遇到共享实例或正在进行的录制时停止操作。

~~~powershell
ffmpeg -n -ss 1 -t 2 -i game.mp4 -ss 5 -t 2 -i game.mp4 -filter_complex "[0:v][1:v]concat=n=2:v=1:a=0[out]" -map "[out]" -c:v libx264 -pix_fmt yuv420p demo.mp4
ueagent media analyze demo.mp4 --run .
~~~
