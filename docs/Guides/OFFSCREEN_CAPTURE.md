# 动作录屏掉帧时，怎样保留连续画面？

窗口录制依赖墙钟时间。游戏渲染、桌面抓屏和编码同时占用 GPU、CPU 或磁盘时，录屏可能在动作中间漏帧。要定位瓶颈，需要另采帧耗时和编码器统计。若目标是看清动作过程，可以让模拟每次只推进一步，先把画面写到磁盘，结束后再编码。

## 从输入到成片

1. 在隔离测试工程中固定地图、起点、输入和随机种子。运行前用 `ueagent hygiene preflight` 检查目标卷容量。Windows UE 5.8 的启动参数示例为 `UnrealEditor-Cmd.exe Demo.uproject /Game/Maps/Demo -game -RenderOffscreen -d3d12 -UseFixedTimeStep -FPS=30 -ForceRes -ResX=1280 -ResY=720 -NoScreenMessages`。保持渲染设备启用。UE 的 `LaunchEngineLoop.cpp` 读取固定步长和 FPS 参数；每次模拟推进 1/30 秒，写一帧 PNG 可以花更长时间。
2. 在游戏自己的输入回放中复现动作。只需场景时可以用 `-DumpMovie`；要保留原生界面时，在测试代码内以不同文件名调用 `FScreenshotRequest::RequestScreenshot(Name, true, false)`。每帧最多一个待处理请求，留出最后一帧写盘时间。将帧号、输入、动作前后状态写入日志。按落盘编号核对有没有断号或被其他截图请求覆盖。
3. 选择完整、连续的动作区间。例如从 `Frame00020.png` 开始取 90 帧，运行 `ffmpeg -framerate 30 -start_number 20 -i Frame%05d.png -frames:v 90 -c:v libx264 -pix_fmt yuv420p -movflags +faststart clip.mp4`。预期成片 3 秒；先全片解码，再按实际帧数核对时长。
4. 在动作主体处比较相邻帧，并打开起点、中途、结尾和状态发生变化的画面。水波、光照或界面计时器也会引起像素差异；确认人物或目标确实在移动，日志里的状态变化与画面吻合。保存代表帧、输入、日志与成片 SHA-256；清理原则见[存储与恢复](HYGIENE.md)。

**逐帧导出证明的是画面内容，不是实时帧率。** 图注可写「Windows 离屏逐帧回放，按 30 fps 合成」。要回答目标硬件能否实时跑到 30 fps，另用相同场景的实时帧耗时记录。
