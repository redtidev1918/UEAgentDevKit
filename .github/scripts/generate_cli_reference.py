"""Render the public CLI help in both language versions of the reference."""

import argparse
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
COMMANDS = ((), ("association",), ("doctor",), ("run",), ("check-report",), ("hygiene",))
HYGIENE = (
    "preflight", "volumes", "menu", "discover", "audit", "lfs-audit", "dedup",
    "plan", "archive", "verify", "restore", "release", "migration", "cache-review",
    "runs", "assets",
)
INTRO = {
    "": """# CLI 与结果格式

## 公开入口

使用 `doctor`、`run --native`、`check-report`、`association` 和 `hygiene`。
`doctor --mcp-url` 需要安装 MCP 可选依赖。
帮助还列出历史入口 `pie`、`uap-lab`、`media`、`inspector`、`windows`。
公开分发包缺少这些入口需要的模块。旧 `doctor --mcp` 和未指定 `--native` 的运行流程依赖未分发的集成源码。使用 [公开 MCP 探测](/Guides/MCP.md) 和 [原生测试](/Tutorials/FIRST_AUTOMATION.md)。

## Automation 结果

`run`、`check-report` 在 `PASS` 时退出 0，其他结果退出 1。参数解析错误通常为 2。报告匹配精确 `fullTestPath`。`NOT_RUN` 表示未匹配到用例，`FAIL` 表示报告中有失败，`ERROR` 表示结果不明确或运行出错。仅有报告还需核对正常 Editor 退出。
`run` 依次输出运行目录与 JSON 结果。快速定位可查看 `result.json`、`report.md`、`editor.log` 及 `Automation/index.json`。治理命令常输出 JSON 报告路径，预检直接输出 JSON。查看 [副作用与验收](/Agent/VERIFICATION.md)。

## 参数帮助

以下输出由公开 CLI 生成。
""",
    "en": """# CLI and results

## Public entry points

Use `doctor`, `run --native`, `check-report`, `association` and `hygiene`.
`doctor --mcp-url` needs the MCP extra.
Help also lists legacy `pie`, `uap-lab`, `media`, `inspector` and `windows` entries whose runtime modules are absent from the public distribution.
Legacy `doctor --mcp` and runs without `--native` depend on integration source outside the distribution. Use [public MCP probing](/en/Guides/MCP.md) and [native Automation](/en/Tutorials/FIRST_AUTOMATION.md).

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
