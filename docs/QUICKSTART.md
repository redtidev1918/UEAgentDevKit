# 快速开始

准备 Windows、Python 3.11+ 和项目所需的 Unreal Engine。安装工具后，将示例中的工程路径替换为你的 .uproject 文件。

```powershell
uv tool install ueagentdevkit
ueagent --help
ueagent doctor --project .\MyGame.uproject
```

核对输出中的 `project`、`engine` 和 `missing`。使用 PyPI 工具可直接诊断自己的工程。

没有 uv 时可在虚拟环境安装。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install ueagentdevkit
.\.venv\Scripts\ueagent.exe --help
```

用 `uv tool upgrade ueagentdevkit` 升级，用 `uv tool uninstall ueagentdevkit` 卸载。使用虚拟环境时，以该环境的 Python 执行 `-m pip install -U ueagentdevkit` 或 `-m pip uninstall ueagentdevkit`。

接下来运行[第一次原生测试](/Tutorials/FIRST_AUTOMATION.md)。
