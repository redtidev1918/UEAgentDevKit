# 采集方法与证据范围

## A. 用 OBS Studio 录制公开玩家演示

用 OBS Studio 采集目标游戏窗口和游戏声。玩家通过正式版本的菜单、输入和可用视角完成操作。若 OBS 未能采集，先修复采集配置再继续正式录制。短样本、编码器选择、时间戳和一镜到底要求见[媒体指南](MEDIA.md)。

Movie Render Queue 用于离线渲染预先编排的序列和电影镜头。[Epic Movie Render Pipeline](https://dev.epicgames.com/documentation/unreal-engine/movie-render-pipeline-in-unreal-engine?lang=en-US)

## B. 用固定步长离屏导出验证画面

要逐帧看同一个动作，或自动检查画面，在隔离工程中使用下面的固定步长方法。这里可以用测试输入和夹具。输出标为技术验证。

1. 在隔离测试工程中固定地图、起点、输入和随机种子。运行前用 `ueagent hygiene preflight` 检查目标卷容量。Windows UE 5.8 的启动参数示例为 `UnrealEditor-Cmd.exe Demo.uproject /Game/Maps/Demo -game -RenderOffscreen -d3d12 -UseFixedTimeStep -FPS=30 -ForceRes -ResX=1280 -ResY=720 -NoScreenMessages`。保持渲染设备启用。UE 的 `LaunchEngineLoop.cpp` 读取固定步长和 FPS 参数；每次模拟推进 1/30 秒，写一帧 PNG 可以花更长时间。
2. 在游戏自己的输入回放中复现动作。只需场景时可以用 `-DumpMovie`；要保留原生界面时，在测试代码内以不同文件名调用 `FScreenshotRequest::RequestScreenshot(Name, true, false)`。每帧最多一个待处理请求，留出最后一帧写盘时间。将帧号、输入、动作前后状态写入日志。按落盘编号核对有没有断号或被其他截图请求覆盖。
3. 选择完整、连续的动作区间。例如从 `Frame00020.png` 开始取 90 帧，运行 `ffmpeg -framerate 30 -start_number 20 -i Frame%05d.png -frames:v 90 -c:v libx264 -pix_fmt yuv420p -movflags +faststart clip.mp4`。预期成片 3 秒；先全片解码，再按实际帧数核对时长。
4. 在动作主体处比较相邻帧，并打开起点、中途、结尾和状态发生变化的画面。水波、光照或界面计时器也会引起像素差异；确认人物或目标确实在移动，日志里的状态变化与画面吻合。保存代表帧、输入、日志与成片 SHA-256；清理原则见[存储与恢复](HYGIENE.md)。

按 30 fps 编码说明的是播放帧率。实时性能需另外采集目标构建和硬件的帧耗时。

## C. 用 `FFrameGrabber` 实时读回视口

PIE、UMG/Slate 读回、采集时钟分析和音画事件对齐，优先使用已有的引擎内采集。这里读回正在运行的视口。上一节的固定步长方法推进的是受控模拟。

已有技术采集无法提供诊断所需数据时，再考虑 `FFrameGrabber`、有界 SPSC 队列和编码器的专项实现。在游戏线程之外编码，记录帧号和单调采集时间；队列溢出或编码异常即判本轮失败。对照画面、游戏事件和音频提示，报告当次采集的帧间隔和音画偏移。[验收条件](../Agent/VERIFICATION.md)
