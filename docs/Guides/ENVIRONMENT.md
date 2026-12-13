# 环境诊断与文件关联

> 职责边界：本页覆盖**系统环境、工具链、文件关联与平台配置**。具体运行故障排障见[诊断指南](DIAGNOSTICS.md)，存储与迁移安全规范见[工程管理](HYGIENE.md)，支持范围见[兼容性矩阵](../Reference/COMPATIBILITY.md)。

```powershell
ueagent doctor --project .\MyGame.uproject
ueagent association
```

`doctor` 读取 `EngineAssociation` 和本机注册信息。需覆盖引擎时使用 `--engine` 指向安装根目录。确认 `missing` 以及同项目编辑器状态，再执行构建或 Automation。

默认 `association` 只读。在 macOS 上，命令通过 Launch Services 返回默认应用路径和 Bundle ID。用 Finder 的「显示简介 > 打开方式」检查或修改关联。确需修复时，通过 `ueagent association --wizard` 查看交互选项并确认 Windows 变更。修复后实际打开指定项目，单凭注册表输出只能确认关联配置。

若测试无报告，优先查看 `editor.log` 和 `console.log`。有原生构建时另外看 `build.log`。Windows 关闭目标工程编辑器。macOS 隔离运行前关闭全部 Unreal Editor 实例。

在 Windows 上执行过外置盘迁移（如 exFAT → NTFS 格式化与归档恢复）后，若 Epic Games Launcher 更新或追加引擎目标平台时遇到 `IS-0002-DP-06` 等安装目录权限异常，先按 [NTFS ACL 与 UE 引擎安装恢复](HYGIENE.md#ntfs-acl-ue-recovery) 执行只读 ACL 与日志排查，再决定是否调整权限。

## macOS Apple Silicon

如果 `doctor` 报告 `Not executable`，先在 Epic Launcher 验证安装，再用 `ls -l` 检查报错文件和磁盘挂载权限。只对已核实来源且缺少执行位的程序恢复用户执行权限。不要递归修改整个引擎。

CLI 会读取 Epic Launcher 的 `com.epicgames.eglv2/installations.jsonl`，按安装 ID 核对最后一条记录，只选已安装完成的 Mac 引擎。若指定 `--engine` 后能看到版本号，但 `missing` 仍列出 UnrealBuildTool 或 UnrealEditor，请先在 Epic Launcher 完成安装。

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

## Windows Android 工具链与无设备构建 {#windows-android}

> 适用条件：Windows x64 宿主为 UE 5.x 项目配置 Android ARM64 构建环境；具体版本要求以对应 UE 版本的官方 Android Requirements 为准（UE 5.8 对应 OpenJDK 21、Android NDK `r27c`、SDK 35、Build Tools 35.0.1）。

- **环境核验**：确认引擎目录已安装 `Engine/Binaries/Android`，设置 `ANDROID_HOME`、`NDKROOT`、`JAVA_HOME` 并将 `platform-tools`（`adb`）加入 `PATH`，随后执行 UBT `-Mode=ValidatePlatforms -OutputSDKs -AllPlatforms` 核对 `##PlatformValidate: Android VALID <NDK>`。
- **Gradle 临时盘符**：Windows 上 UE 调用 Gradle 打 APK 时，为绕过 260 字符路径与命令行长度限制，会自动使用 `subst` 映射一个未占用的临时盘符（常见为 `Z:`）指向 `Intermediate/Android/arm64/gradle`；构建结束后自动解除，并非新增物理磁盘。
- **本机代理与 ZenStore Cook 阻塞**：UE 5.8 在 `BaseGame.ini` 默认开启 `bUseZenStore=True`；若本机代理将主机名解析到 Fake-IP 段（`198.18.0.0/15`），Cook 阶段可能卡在 ZenStore 连接且 UAT 的 `-nozenstore` 无法反向关闭。可在不改动仓库配置与全局代理的前提下，清理残留 `Saved/Cooked/<Target>/ue.projectstore`，并在 `BuildCookRun` 传入 `-AdditionalCookerOptions=-ini:Game:[/Script/UnrealEd.ProjectPackagingSettings]:bUseZenStore=False` 回退至非 ZenStore 路径。
- **单 APK 打包（`bPackageDataInsideApk=True`）默认 Stage 路径限制**：UE 5.8 的 `MakeApk` 在启用 `bPackageDataInsideApk=True` 时固定从默认路径 `Saved/StagedBuilds/<Flavor>.obb` 读取待内嵌资源；若 `BuildCookRun` 传入自定义 `-stagingdirectory`，`MakeApk` 会因找不到默认路径而静默跳过数据内嵌。应保留默认 Stage 路径，仅通过 `-archive -archivedirectory=<目标目录>` 归档完整单 APK，并检查 APK 内是否存在 `assets/main.obb.png`（注：大体积单 APK 适用于直接分享与本地安装，商店发行仍应使用 AAB）。
- **三层验收边界**：缺少真机不应阻塞 **无设备构建**（ARM64 C++ 编译、Shader 编译、地图 Cook 与 APK 打包）；**模拟器**可辅助基础启动与 UI 验证；**实机**用于最终 GPU 渲染、帧时间、内存、温控、触控与物理局域网验收。

## Git LFS 工程 {#git-lfs}

运行 `ueagent setup`，检查 Git LFS 是否已安装、过滤器是否已配置，以及环境变量是否让 Git 跳过 smudge。这项检查是只读的。

- 需要安装时，执行 `ueagent setup --install-lfs`。Windows 使用 WinGet，macOS 使用 Homebrew。安装后若仍找不到 `git lfs`，重新打开终端刷新 PATH。
- 需要初始化用户级 LFS 过滤器时，执行 `ueagent setup --init-lfs`。Git LFS 会检查配置冲突并保留仓库钩子。启用 smudge 且远端可访问时，正常克隆会检出 LFS 对象。

对已有的检出目录，将命令中的 `PROJECT` 换成实际的 `.uproject` 路径。

1. 执行 `ueagent doctor --project "PROJECT"`，查看 `lfs.unresolved_assets`。检测覆盖工程和插件 Content 目录下的 `.uasset`、`.umap`、`.ubulk` 与 `.uexp` 指针。仍有这些指针时，连接、原生测试和打包入口会中止。
2. 执行 `ueagent hygiene lfs-audit "PROJECT" --current`，打开输出的 JSON 报告。用 `missing_objects` 和 `download_bytes` 核对缺失对象与去重后的下载量，用 `pending_paths` 和 `checkout_bytes` 核对待写入文件及大小。缓存齐全时，工作树仍可能留有指针。根据 `object_cache`，用 `ueagent hygiene volumes PATH1 PATH2` 确认工作树和缓存所在的卷，再用 `ueagent hygiene preflight --peak-gib N PATH` 检查余量。
3. 获得下载授权后，执行 `ueagent hygiene lfs-audit "PROJECT" --recover`。恢复前会核对两个卷的余量。同卷时合计预算，空间不足则中止。命令沿用现有认证和缓存，从 `origin` 拉取当前检出所需的对象。本次拉取忽略 LFS 路径过滤器，无需重新克隆。
4. 确认报告为 `PASS`，且缺失对象和待检出路径均已清零，再运行 `doctor`。恢复会执行 `git lfs fsck --dry-run` 并核对恢复文件的 SHA-256。也可在仓库根目录单独执行这条只读 fsck 命令。

导出的工程也能检测指针。恢复需要 Git 工作树及可访问的 LFS 远端。
