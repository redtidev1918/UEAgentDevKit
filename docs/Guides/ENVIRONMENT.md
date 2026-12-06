# 环境诊断与文件关联

```powershell
ueagent doctor --project .\MyGame.uproject
ueagent association
```

`doctor` 读取 `EngineAssociation` 和本机注册信息。需覆盖引擎时使用 `--engine` 指向安装根目录。确认 `missing` 以及同项目编辑器状态，再执行构建或 Automation。

默认 `association` 只读。在 macOS 上，命令通过 Launch Services 返回默认应用路径和 Bundle ID。用 Finder 的「显示简介 > 打开方式」检查或修改关联。确需修复时，通过 `ueagent association --wizard` 查看交互选项并确认 Windows 变更。修复后实际打开指定项目，单凭注册表输出只能确认关联配置。

若测试无报告，优先查看 `editor.log` 和 `console.log`。有原生构建时另外看 `build.log`。Windows 关闭目标工程编辑器。macOS 隔离运行前关闭全部 Unreal Editor 实例。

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

## Git LFS 工程 {#git-lfs}

使用 Git 工作树及可访问的 `origin`。已安装 Git 的环境中，`ueagent setup` 默认只读，报告 LFS 可执行文件、过滤器及跳过 smudge 的环境变量。需要安装时显式执行 `ueagent setup --install-lfs`，Mac 调用 Homebrew，Windows 调用 WinGet。安装后若找不到 LFS，重开终端刷新 PATH。用 `ueagent setup --init-lfs` 显式初始化用户过滤器。沿用 Git LFS 的冲突保护，不更新仓库钩子。启用 smudge 并能访问远端时，正常克隆会检出 LFS 对象。

1. 执行 `ueagent doctor --project PROJECT`。用实际 .uproject 路径替换 `PROJECT`，有空格时加引号。查看 `lfs.unresolved_assets`。检测范围包括 Content 和插件 Content 下的 `.uasset`、`.umap`、`.ubulk` 与 `.uexp` 指针。检测到指针时，连接、原生运行和打包构建入口会阻止启动。
2. 执行 `ueagent hygiene lfs-audit PROJECT --current`。命令输出 JSON 报告路径，报告包含 `missing_objects`、去重后的 `download_bytes`、`pending_paths`、`checkout_bytes` 和 `object_cache`。缓存完整时，工作树仍可能留有指针。用 `ueagent hygiene volumes PATH1 PATH2` 核对工作树和缓存所在卷，按需用 `hygiene preflight --peak-gib N PATH` 评估剩余空间。
3. 获得授权后执行 `ueagent hygiene lfs-audit PROJECT --recover`。恢复前分别检查工作树与缓存卷的预算，同卷合计。空间不足会中止。使用现有认证和缓存从 `origin` 拉取本次检出所需对象。本次拉取忽略 LFS 路径过滤器，无需重新克隆。
4. 确认恢复报告为 `PASS`，对象和待检出路径均已清零，再运行 `doctor`。恢复使用只读 `git lfs fsck --dry-run` 并核对工作树文件 SHA-256。也可在仓库根单独运行该 fsck 命令。归档中缺少 Git 工作树时，仍可检测 UE 指针，恢复需要可访问的 Git 仓库。
