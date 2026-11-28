"""Render the public CLI help in both language versions of the reference."""

import argparse
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
COMMANDS = ((), *((name,) for name in ("setup", "connect", "association", "doctor", "run",
    "check-report", "pie-lab", "pie", "uap-lab", "record", "mux", "media", "timeline", "compare",
    "inspector", "windows", "pck", "hygiene")))
HYGIENE = (
    "preflight", "volumes", "menu", "discover", "audit", "lfs-audit", "dedup",
    "plan", "archive", "verify", "restore", "release", "migration", "cache-review",
    "runs", "assets",
)
INTRO = {
    "": """# CLI 与结果格式

## 公开入口

功能对齐分支使用 `ueagent setup` 检查依赖，使用 `ueagent connect MyGame.uproject` 连接编辑器。
录制与媒体导出使用 `ueagentdevkit[media]`，窗口清单使用 `ueagentdevkit[windows]`。

## Automation 结果

`run`、`check-report` 在 `PASS` 时退出 0，其他结果退出 1。参数解析错误通常为 2。报告匹配精确 `fullTestPath`。`NOT_RUN` 表示未匹配到用例，`FAIL` 表示报告中有失败，`ERROR` 表示结果不明确或运行出错。仅有报告还需核对正常 Editor 退出。
`run` 依次输出运行目录与 JSON 结果。快速定位可查看 `result.json`、`report.md`、`editor.log` 及 `Automation/index.json`。治理命令常输出 JSON 报告路径，预检直接输出 JSON。查看 [副作用与验收](/Agent/VERIFICATION.md)。

## 参数帮助

以下输出由公开 CLI 生成。
""",
    "en": """# CLI and results

## Public entry points

On the feature parity branch, use `ueagent setup` to inspect dependencies and `ueagent connect MyGame.uproject` to connect.
Recording and media export use `ueagentdevkit[media]`. Window inspection uses `ueagentdevkit[windows]`.

## Automation results

`run` and `check-report` return 0 on `PASS` and 1 otherwise. Argument parsing normally returns 2. Reports match the exact `fullTestPath`. `NOT_RUN` signals no matching test, `FAIL` a failed case in the report, and `ERROR` ambiguous output or execution failure. Check normal editor exit as well as the report.
`run` prints the run directory and then its result JSON. Inspect `result.json`, `report.md`, `editor.log` and `Automation/index.json`. Hygiene commands often print a JSON report path. Preflight prints JSON directly. See [side effects and verification](/en/Agent/VERIFICATION.md).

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
            cwd=ROOT, text=True, encoding="utf-8",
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
