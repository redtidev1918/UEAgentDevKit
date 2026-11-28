# 环境诊断与文件关联


```powershell
ueagent doctor --project .\MyGame.uproject
ueagent association
```

`doctor` 读取 `EngineAssociation` 和本机注册信息。需覆盖引擎时使用 `--engine` 指向安装根目录。确认 `missing` 以及同项目编辑器状态，再执行构建或 Automation。

默认 `association` 只读。确需修复时，通过 `ueagent association --wizard` 查看交互选项并确认 Windows 变更。修复后实际打开指定项目，单凭注册表输出只能确认关联配置。

若测试无报告，优先查看 `editor.log` 和 `console.log`。有原生构建时另外看 `build.log`。已有 Editor 时关闭正确实例，避免结束其他项目进程。
