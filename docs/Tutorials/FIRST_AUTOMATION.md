# 第一次原生测试

使用 UE 5.8。把 [BlankBlueprint](https://github.com/redtidev1918/UEAgentDevKit/tree/v0.2.0/Examples/BlankBlueprint) 的 `.uproject` 与 `profile.json` 放在同一目录，或使用 sdist 中的示例。PyPI wheel 安装 CLI 后，需单独取得示例文件。关闭同工程的编辑器后，从包含 Examples 的目录执行。

```powershell
$profile = '.\Examples\BlankBlueprint\profile.json'
ueagent doctor --profile $profile
$run = ueagent run --native --profile $profile
$run
ueagent check-report (Join-Path $run[0] 'Automation/index.json') --test System.Core.Serialization.CbField.None
```

测试使用引擎内置用例。若运行失败，检查 `$LASTEXITCODE` 和运行目录中的日志。首行是运行目录，最后的 JSON 含 `status`。解释见 [CLI 与报告](/Reference/CLI.md)。

## 接入自己的工程

把项目、目标和测试换成真实名称。纯蓝图且无显式目标时可直接运行原生测试。C++ 模块需要对应的 Visual Studio 工具链和 Windows SDK。

```powershell
ueagent run --native --project .\MyGame.uproject --test MyGame.Smoke --target MyGameEditor --timeout 600
```

## 录制与对比试玩

按 [Scenario](../Reference/PROJECT_PROFILE.md#scenario) 配好采集插件和项目输入。分别录制改动前后的场景，然后用同一组时间点比较画面。

```powershell
ueagent media compare before.mp4 after.mp4 --seconds 1 2 3 --run .
```

产物中包含并排画面、源帧和 `media.json`。从 `index.html` 查看对应截图。

## 实测结果

UE 5.8.4 上用 PyPI 版 0.2.0 运行示例。以下是 result.json 的节选。check-report 重新读取已导出的报告后也返回 PASS。

```json
{
  "status": "PASS",
  "test": "System.Core.Serialization.CbField.None",
  "scope": "Editor Automation / NullRHI",
  "editor_exit": 0
}
```
