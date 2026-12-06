# UEAgentDevKit

[English](README.en.md) · [中文文档](https://redtidev1918.github.io/UEAgentDevKit/) · [下载](docs/download.md)

UEAgentDevKit 是给 Unreal Engine 项目用的命令行工具。你可以自己在终端运行，也可以让 Codex 这样的 AI 助手调用它。它能找到工程用的是哪个引擎、运行已有测试，以及重放一段操作来对比改动前后的游戏表现。

比如你改了角色移动蓝图，想知道按住 W 能不能往前走。你可以在改动前后各重放一次同样的输入，再看两段录像。在下面的演示里，同一张地图、同一段输入，改动前角色移动了 0 米，改动后移动了 16 米。

![同样按住 W，蓝图修改前角色原地不动，修改后向前移动](https://redtidev1918.github.io/UEAgentDevKit/demo/editor-demo.gif)

[对比截图](https://redtidev1918.github.io/UEAgentDevKit/demo/blueprint-before-after.png) · [运行记录](https://redtidev1918.github.io/UEAgentDevKit/Reference/parity-run.json)

## 第一次用，先检查你的工程

准备 Python 3.11 或更新版本，以及一个能在本机打开的 Unreal 工程。打开终端，进入放着 `.uproject` 文件的目录，把下面的 `MyGame.uproject` 换成你的文件名。

### Windows（PowerShell）

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install ueagentdevkit==0.11.0
.\.venv\Scripts\ueagent.exe doctor --project ".\MyGame.uproject"
```

### macOS（终端）

```sh
python3 -m venv .venv
./.venv/bin/python -m pip install ueagentdevkit==0.11.0
./.venv/bin/ueagent doctor --project "./MyGame.uproject"
```

这一步只检查工程，可以在关着编辑器时执行，也无需安装编辑器插件。看到 `engine` 指向你要用的 Unreal 安装目录、`missing` 是空数组，就说明工具找到了引擎及所需的工具。若 `lfs.unresolved_assets` 大于 0，先[恢复 Git LFS 资产](docs/Guides/ENVIRONMENT.md#git-lfs)。引擎路径不对时，按[快速开始](docs/QUICKSTART.md)手动指定。

## 检查完了，接下来做什么？

- **想跑一个测试？** 跟着[第一个原生测试](docs/Tutorials/FIRST_AUTOMATION.md)用示例宿主跑一次。自己的工程已有 Automation 测试时，按[快速开始](docs/QUICKSTART.md)填入测试全名。运行结束后看报告中的 `PASS`。
- **想让 AI 助手读取或修改蓝图？** 打开工程，按[编辑器连接指南](docs/Guides/MCP.md)装好并连接支持该操作的插件。先读一个现有蓝图属性，确认连的是正确的工程。[AI 助手配置与 Skills](docs/Agent/GETTING_STARTED.md)
- **想重放按键并对比画面？** 按[试玩场景指南](docs/Reference/PROJECT_PROFILE.md#scenario)指定地图、输入和通过条件，再用[录像对比指南](docs/Guides/MEDIA.md)检查两个版本的表现。

## 支持范围

v0.11.0 支持 Windows x64 和 Apple Silicon Mac。Apple Silicon 已用 UE 5.8.4 实测部分工作流，macOS 录制仍属实验性。Windows 本轮通过 CI，真实引擎结果来自历史验收。[引擎、插件与实机验收记录](docs/Reference/COMPATIBILITY.md)

[命令手册](docs/Reference/CLI.md) · [工程清理与备份](docs/Guides/HYGIENE.md) · [贡献指南](CONTRIBUTING.md) · [问题反馈](https://github.com/redtidev1918/UEAgentDevKit/issues) · [MIT 许可](LICENSE)
