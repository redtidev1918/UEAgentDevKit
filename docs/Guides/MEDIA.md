# 视觉与媒体

macOS 已在真实 UE 5.8.4 渲染 PIE 中运行共享 ViewportCapture 和主混音采集。工程和输出置于 SSD。视频导出成功后仍需记录实际源帧率和检测结果。首轮编码片尾触发冻结检测，引擎帧严格连续性未通过。见[平台实机矩阵](../Reference/FEATURE_PARITY.md)。

需要 PIE 视口与游戏混音时，使用工程内部采集。需要外部打包窗口时，使用下方绑定目标的 OBS 流程。保留输入身份、事件时间、抽帧图和已解码输出的哈希。一镜到底实时直采与离屏逐帧导出的适用范围、队列边界和验收条件见[连续录屏指南](OFFSCREEN_CAPTURE.md)。

### 连续玩家演示的 15 秒样本

在独立 OBS 场景中绑定游戏窗口与游戏音频，选择 NVIDIA NVENC H.264 和 30 fps。用 `scripts/obs-player-sample.ps1 -Executable <exe> -GamePid <pid> -Hwnd <hwnd> -Run <目录>` 运行已有的 `media record`。执行者在游戏窗口中操作，脚本只启动和停止 OBS。游戏采集若迟迟无法挂钩，先试 OBS 的 Windows Graphics Capture，再重验画面和音频。实时录制用 OBS 内部编码。原始 BGRA 写盘和旧式桌面抓屏会引入额外的带宽或兼容性问题。

样本应同时拍到菜单操作、角色动作和对应游戏声。完整解码，检查黑帧、冻结、音画同步和 OBS 渲染／编码漏帧，再开始长录。每个分镜先写清玩家按键、菜单入口与视角权限。正式录制从开局到结算只启动和停止一次，留存同一原始文件、开始与结束时间、SHA-256 及输入时间点。成片如加速等待段，字幕注明倍率。网页播放器掉帧、录制漏帧和游戏实时帧率各用对应环境测量。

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

在 v0.11.0，macOS 安装 `ueagentdevkit[media]==0.11.0`。为运行 `ueagent` 的应用及 OBS 启用「屏幕与系统音频录制」权限，并让 UE 窗口保持可见。`media windows --exe` 传入 `Contents/MacOS` 内的可执行文件，再将返回的数字窗口 ID 作为 `--hwnd`。OBS 使用只有一个「macOS 屏幕采集」源的专用场景，选择「窗口采集」和该窗口，取消该源静音并禁用全局音频输入，录制目录须与 `--run` 位于同一卷。独立的 `media window` 在 macOS 15 以上使用 ScreenCaptureKit，采集窗口所属应用的音频。录制时长、冻结检测与音画对齐状态见功能对等矩阵。 独立录制器不会激活自身应用。遇到冻结告警时，对照 ScreenCaptureKit 源状态、原生文件和成片的帧数与时间戳。音画同步用多组配对画面和游戏声音标记核对。任一标记缺失时保留该区间的帧与日志，验收状态记为未完成。

进一步剪辑直接使用 FFmpeg。下例裁出两段无声画面并拼接到新文件。支持 libass 的版本可用 `subtitles=captions.srt` 加字幕。转场、音频混合与音量、叠加和多画面可用 `xfade`、`amix`、`volume`、`blend` 和 `xstack`。需要随时暂停或恢复时，用只含指定窗口和游戏音频的独占 OBS 实例。obsws-python 的请求客户端提供 `start_record`、`get_record_status`、`pause_record`、`resume_record` 和 `stop_record`，停止后保存返回的路径。遇到共享实例或正在进行的录制时停止操作。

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


> FFmpeg concat is for ordinary editing/comparison/montage only. It must not be used for one-continuous-take player showcase videos.

## 玩家路径与证据分类纪律（2026-12-09）

先判断任务性质：技术验证还是公开玩家演示，再选工具。
- OBS 连续录制（NVENC、30 fps、带声、15 秒预检、一次启停、留原始文件/日志/SHA-256）：公开玩家演示首选，正常启动→真实菜单→正常输入→结算→退出。
- 固定步长离屏逐帧导出：技术验证/诊断证据，只证明画面与模拟结果，不证明实时帧率，禁止称实时 30 fps。
- FFrameGrabber 实时视口读回：技术采集手段（PIE/UMG 读回/诊断），不是玩家演示默认方案，禁止写成通用连续展示推荐。
- UE Automation/Scenario：自动化测试，证据标明性质，不能自动升级为玩家演示。
玩家路径：演示中每个动作须正常玩家可完成。禁止直接调用游戏函数改状态、Editor Python/Provider 改运行时、SetTouchLooking/AddTouchLookDelta 制造操作、脚本切无权摄像机、瞬移、改进度/资源/结果、绕过菜单、多场次拼接。无法玩家路径展示的镜头删除或标注技术演示。
预检：逐镜头核对入口、按键、菜单真实存在、默认视角可完成、摄像机权限、是否需内部函数、能否同一次 OBS 完成；15 秒样本由操作者在可见窗口执行正常操作，脚本只控录制。
FFmpeg 拼接仅普通混剪/对比/诊断/精华；一镜到底完整版禁拼接/替换/隐藏跳转，只许等待加速标注、字幕、封面；精华版只能从已验收完整版提取连续区间。
Probe/Fixture：Probe 是测试/观测辅助不等于玩家输入，--allow-project-probe 非只读保证；Fixture 改状态仅隔离测试；不得制造演示操作结果。
验收分级：Automation PASS ≠ Capture PASS ≠ Player Path PASS ≠ Showcase PASS。
选型纪律：先成熟方案（官方/原生/开源）后自研，自研须明确理由。
