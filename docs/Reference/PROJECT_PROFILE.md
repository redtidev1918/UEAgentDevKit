# 工程配置与环境变量

Profile 仅接受 `project`（必填）、可选 `engine` 和 `automation`。后者只接受 `target` 与 `test`。路径相对 Profile 文件解析，CLI 中显式传入的参数优先。未知键或空字符串会报错。

```json
{
  "project": "MyGame.uproject",
  "automation": {
    "target": "MyGameEditor",
    "test": "MyGame.Smoke"
  }
}
```


| 环境变量 | 用途 |
| --- | --- |
| `UEAGENT_ARTIFACTS` | 覆盖运行结果与治理报告根目录 |
| `UEAGENT_RESERVE_GIB` | 最低保留空间阈值，默认 2 GiB |
| `UEAGENT_TARGET_GIB` | 目标余量，用于预检提醒 |

用 [CLI 参考](/Reference/CLI.md) 和 [Profile 源码](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tools/project_profile.py) 核对字段。
