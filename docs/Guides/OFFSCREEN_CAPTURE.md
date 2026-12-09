# 动作录屏掉帧时，怎样保留连续画面？

窗口录制依赖墙钟时间。游戏渲染、桌面抓屏和编码同时占用 GPU、CPU 或磁盘时，录屏可能在动作中间漏帧。要定位瓶颈，需要另采帧耗时和编码器统计。若目标是看清动作过程，可以让模拟每次只推进一步，先把画面写到磁盘，结束后再编码。

## 先选成熟采集方案

先用短样本比较现成路径，再决定是否自研：

- 外部打包窗口：先试 OBS 的指定窗口采集，并核对游戏音频、冻结检测和帧时间戳。
- PIE 视口与主混音：优先试工程已有的 UE 内部录制器；确认连续帧和音画同步达标。
- 确定性画面或重负载下的精确状态：使用固定步长离屏逐帧导出，但不能把它当作实时帧率证明。
- 只有现成录制器无法同时满足原生 UMG/Slate、游戏混音和连续实时帧率时，才考虑 `FFrameGrabber` + 有界 SPSC + FFmpeg/NVENC。

每种候选方案都先做短时端到端验证，并记录不采用其他方案的原因。不要默认从未压缩 BGRA 直写磁盘或碎片拼接开始。

## 从输入到成片

1. 在隔离测试工程中固定地图、起点、输入和随机种子。运行前用 `ueagent hygiene preflight` 检查目标卷容量。Windows UE 5.8 的启动参数示例为 `UnrealEditor-Cmd.exe Demo.uproject /Game/Maps/Demo -game -RenderOffscreen -d3d12 -UseFixedTimeStep -FPS=30 -ForceRes -ResX=1280 -ResY=720 -NoScreenMessages`。保持渲染设备启用。UE 的 `LaunchEngineLoop.cpp` 读取固定步长和 FPS 参数；每次模拟推进 1/30 秒，写一帧 PNG 可以花更长时间。
2. 在游戏自己的输入回放中复现动作。只需场景时可以用 `-DumpMovie`；要保留原生界面时，在测试代码内以不同文件名调用 `FScreenshotRequest::RequestScreenshot(Name, true, false)`。每帧最多一个待处理请求，留出最后一帧写盘时间。将帧号、输入、动作前后状态写入日志。按落盘编号核对有没有断号或被其他截图请求覆盖。
3. 选择完整、连续的动作区间。例如从 `Frame00020.png` 开始取 90 帧，运行 `ffmpeg -framerate 30 -start_number 20 -i Frame%05d.png -frames:v 90 -c:v libx264 -pix_fmt yuv420p -movflags +faststart clip.mp4`。预期成片 3 秒；先全片解码，再按实际帧数核对时长。
4. 在动作主体处比较相邻帧，并打开起点、中途、结尾和状态发生变化的画面。水波、光照或界面计时器也会引起像素差异；确认人物或目标确实在移动，日志里的状态变化与画面吻合。保存代表帧、输入、日志与成片 SHA-256；清理原则见[存储与恢复](HYGIENE.md)。

**逐帧导出证明的是画面内容，不是实时帧率。** 图注可写「Windows 离屏逐帧回放，按 30 fps 合成」。要回答目标硬件能否实时跑到 30 fps，另用相同场景的实时帧耗时记录。

## 与一镜到底实时直采的分工

完整演示应优先采用**一镜到底连续拍摄**（开局界面 → 进入玩法 → 核心过程 → 结算 → 退出），禁止用碎片片段拼接——拼接会让操作看起来跳帧，也掩盖了状态连续性。仅允许对纯等待段做倍速标注、叠字幕与提取封面帧。

当硬件具备 30 fps 实时渲染余量且需要**同步采集原声**时，优先按 **OBS Studio（硬件编码 + obs-websocket 远程启停）→ UE Movie Render Queue（确定性离屏渲染）** 的成熟方案选型；仅在当前会话因桌面捕获权限受限（如 WGC/DDA/GDI 返回访问拒绝）无法走桌面录制时，才回退到视口直采方案：

1. 在独立运行命令中关闭编辑器后台限速与 Slate 节流（`-ini:EditorPerProjectUserSettings:[/Script/UnrealEd.EditorPerformanceSettings]:bThrottleCPUWhenNotForeground=False`、`-ExecCmds="t.MaxFPS 30,Slate.bAllowThrottling 0"`），避免窗口无前台焦点时被锁定在 ~10 fps。
2. 用 `FFrameGrabber` 异步抓回 `FSceneViewport`（含原生 UMG/Slate 界面），游戏线程仅将像素缓冲 `MoveTemp` 入**有界 SPSC 队列**，由独立后台线程经管道直接喂给硬件编码器（如 `ffmpeg -c:v h264_nvenc`）。这样可将持续磁盘写入从约 110 MB/s（未压缩 BGRA）降到压缩视频的低吞吐，避免大体积写盘拖垮磁盘或引发内存交换冻结。队列容量必须按分辨率和内存预算明确设置，并记录当前/峰值帧数与字节数；不能使用无界队列，否则编码器一旦跟不上，原始 BGRA 会持续堆积并耗尽内存。
3. 不允许静默丢帧。队列满、帧号或墙钟时间戳断档、管道写入失败、编码进程异常退出，都应将整次录制标记为失败并重录；不要通过丢帧伪装实时流畅。游戏线程不能等待编码器完成磁盘写入；若后台消费速度不足，应停止本轮、降低编码负载或调整采集参数后重新预检。
4. 正式长录制前确认 FFmpeg 构建包含 `h264_nvenc`、驱动可初始化编码器，并先做短时 30 fps 样本。记录帧号、单调墙钟时间戳、队列峰值、FFmpeg 退出码和音频录制起点。只有编码进程正常退出、成片完整解码、帧数/时长与记录一致、音画同步通过且 SHA-256 已保存，才能将临时文件标记为最终成片。
5. 同时开启 `UAudioMixerBlueprintLibrary::StartRecordingOutput` 录制同场 WAV 音轨并记录精确的墙钟起点，后期按 `frames.csv` 的墙钟时间戳与音轨对齐合成。
6. **证据分工**：实时 `FFrameGrabber` + 原声连续录制证明流畅度、实时节奏与音画行为；固定步长离屏逐帧导出证明复杂判定或重负载下的确定性画面内容。两者互补，成片图注应如实标明采集方式。
