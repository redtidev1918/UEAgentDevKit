# 环境诊断与文件关联

### Git LFS 工程

默认 `ueagent setup` 只读报告 Git LFS 安装与过滤器状态。需要安装时显式执行 `ueagent setup --install-lfs`，Mac 使用 Homebrew，Windows 使用 WinGet。用 `ueagent setup --init-lfs` 初始化 Git 用户过滤器。初始化沿用官方冲突保护。现有钩子和认证配置保持原样。启用 smudge 后，正常克隆自动检出 LFS 对象。

`ueagent doctor --project PROJECT` 报告未恢复的 UE 包指针。用 `ueagent hygiene lfs-audit PROJECT --current` 查看当前检出缺失对象和容量。获得授权后执行 `ueagent hygiene lfs-audit PROJECT --recover`，按实际工作树及对象缓存卷预检，再通过官方 Git LFS 从 origin 恢复和校验。可用 `git lfs fsck --dry-run` 单独检查完整性。


```powershell
ueagent doctor --project .\MyGame.uproject
ueagent association
```

`doctor` 读取 `EngineAssociation` 和本机注册信息。需覆盖引擎时使用 `--engine` 指向安装根目录。确认 `missing` 以及同项目编辑器状态，再执行构建或 Automation。

默认 `association` 只读。在 macOS 上，命令通过 Launch Services 返回默认应用路径和 Bundle ID。用 Finder 的「显示简介 > 打开方式」检查或修改关联。确需修复时，通过 `ueagent association --wizard` 查看交互选项并确认 Windows 变更。修复后实际打开指定项目，单凭注册表输出只能确认关联配置。

若测试无报告，优先查看 `editor.log` 和 `console.log`。有原生构建时另外看 `build.log`。已有 Editor 时关闭正确实例，避免结束其他项目进程。

## macOS Apple Silicon

先完成 Xcode 首次启动配置，并确认 `xcrun metal --version` 可运行。若缺少 Metal Toolchain，请通过 Xcode 安装该组件。

使用 arm64 Python 3.11+、Mac 版 UE 和该引擎版本支持的 Xcode。`--engine` 指向包含 `Engine/` 的安装根目录，也可设置 `UE5_ROOT`。项目的数字 `EngineAssociation` 必须匹配 UE 主次版本。省略引擎路径时会核对 Epic Launcher 清单、Unreal 的 `Install.ini` 安装登记及默认安装目录。匹配到多个安装时用 `--engine` 指定。

在 DevKit 源码根目录运行以下命令。首次仅复制测试宿主的描述文件与源码，以后复用同一宿主。开始前关闭所有 Unreal Editor 实例。macOS 的进程检查会列出编辑器 PID，隔离运行需要编辑器全部关闭。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .

drive="/Volumes/ExternalSSD"
engine="$drive/Epic Games/UE_5.8"
host="$drive/UEAgentLabs/AgentDevTestHost"
# 将构建输出、报告、临时文件和 UE 本地缓存保存在 SSD。
export UEAGENT_ARTIFACTS="$drive/UEAgentLabs/Artifacts"
export TMPDIR="$drive/UEAgentLabs/tmp"
mkdir -p "$TMPDIR" "$UEAGENT_ARTIFACTS" "$drive/UEAgentLabs/DDC" "$drive/UEAgentLabs/ZenData"
mkdir -p "$host"
ueagent hygiene preflight "$host" --peak-gib 2
if [ ! -f "$host/AgentDevTestHost.uproject" ]; then
  cp Tools/TestHost/AgentDevTestHost.uproject "$host/"
  ditto Tools/TestHost/Source "$host/Source"
fi
ueagent doctor --project "$host/AgentDevTestHost.uproject" --engine "$engine" --verbose
ueagent run --native --project "$host/AgentDevTestHost.uproject" --engine "$engine" \
  --editor-arg="-ZenDataPath=$drive/UEAgentLabs/ZenData" \
  --editor-arg="-LocalDataCachePath=$drive/UEAgentLabs/DDC" \
  --test DevKit.Observation.ActorLocation --timeout 900
```

`doctor` 输出工程、版本、工具路径和 `missing`。运行命令先打印报告目录。验收时核对 `result.json` 为 `PASS`，`Automation/index.json` 中指定用例为 `Success`，并保留 `report.md`、`environment.json`、`build.log` 和 `editor.log`。`ueagent check-report "$run/Automation/index.json" --test DevKit.Observation.ActorLocation` 可复查结果，其中 `run` 是该目录。此测试使用 Editor Automation / NullRHI，范围为 C++ 测试中的 Actor 坐标读回。保留 Automation 日志供验收复查。
