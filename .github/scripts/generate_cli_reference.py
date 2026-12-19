"""Render the public CLI help in both language versions of the reference."""

import argparse
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
COMMANDS = ((), *((name,) for name in ("setup", "connect", "association", "doctor", "run", "resources",
    "check-report", "pie-lab", "pie", "scenario", "verify-animation", "uap-lab", "record", "mux", "media", "timeline", "compare",
    "inspector", "windows", "pck", "hygiene", "perf")),
    *(("perf", name) for name in ("analyze", "compare")),
    *(("resources", name) for name in ("plan", "build", "status", "history", "hold", "acknowledge", "wrap")),
    *(("media", name) for name in ("record", "compare", "check-frames", "windows", "window", "analyze", "compare-video")))
HYGIENE = (
    "preflight", "volumes", "menu", "discover", "audit", "lfs-audit", "dedup",
    "plan", "archive", "verify", "restore", "release", "migration", "cache-review",
    "runs", "assets", "package-build", "package-status", "package-accept", "package-reject",
)
INTRO = {
    "": """# CLI 与结果格式

## 公开入口

用 `ueagent --version` 查看当前命令的 DevKit 版本，成功时退出码为 0。安装版读取包元数据，源码入口 `python ueagent.py --version` 读取同目录的 `pyproject.toml`。无需打开工程。

使用 `ueagent setup` 检查依赖，使用 `ueagent connect MyGame.uproject` 连接编辑器。

Win64 UE 5.9 默认 Codex 客户端使用 Epic MCP。用 `--capability blueprint --asset /Game/Folder/BP_Name` 读取蓝图。可加 `--no-register`。隔离诊断另加 `--provider epic-mcp --epic-preview`，禁用安装与注册，仅此模式允许用 `--mcp-port`（1–65535）校验运行中端口。见[实测步骤](../Guides/MCP.md#win64-ue-59-隔离预览)。

录制与媒体导出使用 `ueagentdevkit[media]`，窗口清单使用 `ueagentdevkit[windows]`。

在 Apple Silicon 上，使用 `ueagent doctor` 和 `ueagent run --native` 时请指定工程与引擎。见 [macOS 配置和验收步骤](../Guides/ENVIRONMENT.md#macos-apple-silicon)。

Win64 自动安装目录提供 PinWright 1.0.0（UE 5.4）、Monolith 0.25.0（UE 5.7/5.8）和 UmgMcp 1.0.12（UE 5.8）。目标编辑器应关闭，下载的插件包需通过哈希和 Build ID 校验。`--build-source` 允许 UAT 编译固定版本的 BlueprintMCP（UE 5.4）。用 `--no-install` 只使用本机安装。

请求 `blueprint` 或 `animgraph` 时可用 `--asset` 指定读回目标。只有实际读回通过才返回零。提供方状态见 [支持矩阵](./COMPATIBILITY.md)。

使用 `ueagent scenario MyGame.uproject --profile Tools/UEAgent/playtest.json` 启动渲染 PIE；日常开发可加 `--no-record --no-evidence` 和 `--endpoint` 跳过录制与重复连接探测。准备步骤与 JSON 字段见 [试玩 Scenario](./PROJECT_PROFILE.md#scenario)。

```powershell
ueagent media compare before.mp4 after.mp4 --start 0 --end 10 --interval 0.5 --after-offset 0.25 --run .
```

`--run` 指向已有输出目录。可以指定 `--seconds 0.5 1.0 2.5` 代替范围。偏移量加到各自视频的时间，输出包括原始帧、并排 PNG、`index.html` 和 `media.json`。

## Automation 结果

`run`、`check-report` 在 `PASS` 时退出 0，其他结果退出 1。参数解析错误通常为 2。选择器匹配完整 `fullTestPath` 或以组名加点开头的用例。`result.json` 的 `cases` 和 `counts` 记录逐例结果与计数。`NOT_RUN` 表示未匹配到用例，`FAIL` 表示报告中有失败，`ERROR` 表示结果不明确或运行出错。仅有报告还需核对正常 Editor 退出。
`run` 依次输出运行目录与 JSON 结果。快速定位可查看 `result.json`、`report.md`、`editor.log` 及 `Automation/index.json`。治理命令常输出 JSON 报告路径，预检直接输出 JSON。查看 [副作用与验收](/Agent/VERIFICATION.md)。

使用 `--expect-tests JSON` 指定必跑用例完整名称的非空数组。严格结果分列 `raw_status`、`completeness` 和 `artifact`。离线 `check-report` 用 `--evidence RUN_FOLDER` 核对同一运行目录的凭据。缺少凭据时产物为 `UNVERIFIED`。见[完整示例](/Agent/VERIFICATION.md#strict-automation)。

## 参数帮助

以下输出由公开 CLI 生成。
""",
    "en": """# CLI and results

## Public entry points

Run `ueagent --version` to print the DevKit version and exit with code 0. The installed command reads package metadata. From a checkout, `python ueagent.py --version` reads the adjacent `pyproject.toml`. Neither requires a project.

Use `ueagent setup` to inspect dependencies and `ueagent connect MyGame.uproject` to connect.

On Win64 UE 5.9 the default Codex client uses Epic MCP. Use `--capability blueprint --asset /Game/Folder/BP_Name` for graphs and optionally `--no-register`. Add `--provider epic-mcp --epic-preview` for isolated diagnostics without installation or registration. Only this mode accepts `--mcp-port` (1–65535) to check a running listener. See [examples](../Guides/MCP.md#win64-ue-59-preview).

Recording and media export use `ueagentdevkit[media]`. Window inspection uses `ueagentdevkit[windows]`.

On Apple Silicon, use an explicit project and engine with `ueagent doctor` and `ueagent run --native`. See the [macOS setup and verification guide](../Guides/ENVIRONMENT.md#macos-apple-silicon).

The Win64 catalog provides PinWright 1.0.0 for UE 5.4, Monolith 0.25.0 for UE 5.7/5.8, and UmgMcp 1.0.12 for UE 5.8. Installation requires the target editor to be closed and checks the package hash and Build ID. Use `--build-source` to authorize a pinned BlueprintMCP UAT build for UE 5.4 or `--no-install` to use existing installs only.

For `blueprint` or `animgraph`, use `--asset` to select a readback target. A capability request exits with zero only after readback passes. See the [support matrix](./COMPATIBILITY.md).

Run `ueagent scenario MyGame.uproject --profile Tools/UEAgent/playtest.json` to start rendered PIE; pass `--no-record --no-evidence` and `--endpoint` in routine work to skip recording and redundant connection discovery. See [Playtest Scenario](./PROJECT_PROFILE.md#scenario) for setup and JSON fields.

```powershell
ueagent media compare before.mp4 after.mp4 --start 0 --end 10 --interval 0.5 --after-offset 0.25 --run .
```

`--run` points to an existing output directory. Use `--seconds 0.5 1.0 2.5` for explicit points. Independent offsets are added to each clip's time. Output includes original frames, side-by-side PNGs, `index.html`, and `media.json`.

## Automation results

`run` and `check-report` return 0 on `PASS` and 1 otherwise. Argument parsing normally returns 2. Selectors match a full `fullTestPath` or descendants of a group followed by a dot. The run writes individual verdicts and totals to `cases` and `counts` in `result.json`. `NOT_RUN` signals no matching test, `FAIL` a failed case in the report, and `ERROR` ambiguous output or execution failure. Check normal editor exit as well as the report.
`run` prints the run directory and then its result JSON. Inspect `result.json`, `report.md`, `editor.log` and `Automation/index.json`. Hygiene commands often print a JSON report path. Preflight prints JSON directly. See [side effects and verification](/en/Agent/VERIFICATION.md).

Use `--expect-tests JSON` with a nonempty array of exact required paths. Strict results separate `raw_status`, `completeness` and `artifact`. Offline `check-report` uses `--evidence RUN_FOLDER` to check the original run's receipt. Missing evidence leaves the artifact `UNVERIFIED`. See the [worked example](/en/Agent/VERIFICATION.md#strict-automation).

## Argument help

The output below is generated from the public CLI.
""",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    sections = []
    for words in (*COMMANDS, *(("hygiene", name) for name in HYGIENE)):
        output = subprocess.check_output(
            [sys.executable, str(ROOT / "ueagent.py"), *words, "--help"],
            cwd=ROOT, text=True, encoding="utf-8", env=dict(os.environ, COLUMNS="80"),
        ).rstrip().replace("usage: ueagent.py", "usage: ueagent")
        command = " ".join(("ueagent", *words, "--help"))
        sections.append(f"### `{command}`\n\n```text\n{output}\n```")
    stale = False
    for locale, intro in INTRO.items():
        path = ROOT / "docs" / locale / "Reference" / "CLI.md"
        expected = intro + "\n" + "\n\n".join(sections) + "\n"
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != expected:
                print(f"Regenerate {path.relative_to(ROOT)} with {Path(__file__).name}")
                stale = True
        else:
            path.write_text(expected, encoding="utf-8", newline="\n")
    return int(stale)


if __name__ == "__main__":
    raise SystemExit(main())
