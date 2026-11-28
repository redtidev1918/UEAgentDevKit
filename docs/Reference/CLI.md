# CLI 与结果格式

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

### `ueagent --help`

```text
usage: ueagent [-h]
                  {association,uap-lab,inspector,windows,media,hygiene,pie,doctor,run,check-report}
                  ...

Win64 UE project inspection, isolated Automation, and offline report
validation.

positional arguments:
  {association,uap-lab,inspector,windows,media,hygiene,pie,doctor,run,check-report}
    association         Inspect the Windows .uproject file association as JSON
    uap-lab             Build the pinned UnrealAgentPlayer and exercise a
                        disposable rendered host
    pie                 Run rendered PIE movement and evidence capture in a
                        dedicated test host

options:
  -h, --help            show this help message and exit
```

### `ueagent association --help`

```text
usage: ueagent association [-h] [--wizard | --launcher-reports-error]

options:
  -h, --help            show this help message and exit
  --wizard              Open the interactive diagnosis and repair wizard
  --launcher-reports-error
                        Record that Epic still shows the file association
                        warning
```

### `ueagent doctor --help`

```text
usage: ueagent doctor [-h] [--project PROJECT] [--profile PROFILE]
                         [--engine ENGINE] [--mcp | --mcp-url MCP_URL]

options:
  -h, --help         show this help message and exit
  --project PROJECT
  --profile PROFILE  Read project, engine and Automation defaults from JSON
  --engine ENGINE
  --mcp              Include read-only upstream plugin and listener inventory
  --mcp-url MCP_URL  List tools at an explicit loopback endpoint
```

### `ueagent run --help`

```text
usage: ueagent run [-h] [--project PROJECT] [--profile PROFILE]
                      [--engine ENGINE] [--test TEST] [--target TARGET]
                      [--native] [--timeout TIMEOUT]

options:
  -h, --help         show this help message and exit
  --project PROJECT
  --profile PROFILE  Read project, engine and Automation defaults from JSON
  --engine ENGINE
  --test TEST
  --target TARGET
  --native           Use UE Automation without the optional MCP provider
  --timeout TIMEOUT  Seconds per stage
```

### `ueagent check-report --help`

```text
usage: ueagent check-report [-h] --test TEST index

positional arguments:
  index

options:
  -h, --help   show this help message and exit
  --test TEST
```

### `ueagent hygiene --help`

```text
usage: ueagent [-h]
                  {preflight,volumes,menu,discover,audit,lfs-audit,dedup,plan,archive,verify,restore,release,migration,cache-review,runs,assets}
                  ...

UEAgentDevKit project hygiene CLI and interactive menu.

positional arguments:
  {preflight,volumes,menu,discover,audit,lfs-audit,dedup,plan,archive,verify,restore,release,migration,cache-review,runs,assets}
    preflight           Check peak incremental space before a manual build or
                        capture
    volumes             Snapshot free space on source, archive and restore
                        volumes

options:
  -h, --help            show this help message and exit
```

### `ueagent hygiene preflight --help`

```text
usage: ueagent preflight [-h] --peak-gib PEAK_GIB path

positional arguments:
  path

options:
  -h, --help           show this help message and exit
  --peak-gib PEAK_GIB
```

### `ueagent hygiene volumes --help`

```text
usage: ueagent volumes [-h] paths [paths ...]

positional arguments:
  paths

options:
  -h, --help  show this help message and exit
```

### `ueagent hygiene menu --help`

```text
usage: ueagent menu [-h] [target]

positional arguments:
  target

options:
  -h, --help  show this help message and exit
```

### `ueagent hygiene discover --help`

```text
usage: ueagent discover [-h] [target]

positional arguments:
  target

options:
  -h, --help  show this help message and exit
```

### `ueagent hygiene audit --help`

```text
usage: ueagent audit [-h] [target]

positional arguments:
  target

options:
  -h, --help  show this help message and exit
```

### `ueagent hygiene lfs-audit --help`

```text
usage: ueagent lfs-audit [-h] [--verify-content] [target]

positional arguments:
  target

options:
  -h, --help        show this help message and exit
  --verify-content
```

### `ueagent hygiene dedup --help`

```text
usage: ueagent dedup [-h] [target]

positional arguments:
  target

options:
  -h, --help  show this help message and exit
```

### `ueagent hygiene plan --help`

```text
usage: ueagent plan [-h] target

positional arguments:
  target

options:
  -h, --help  show this help message and exit
```

### `ueagent hygiene archive --help`

```text
usage: ueagent archive [-h] target

positional arguments:
  target

options:
  -h, --help  show this help message and exit
```

### `ueagent hygiene verify --help`

```text
usage: ueagent verify [-h] target

positional arguments:
  target

options:
  -h, --help  show this help message and exit
```

### `ueagent hygiene restore --help`

```text
usage: ueagent restore [-h] target

positional arguments:
  target

options:
  -h, --help  show this help message and exit
```

### `ueagent hygiene release --help`

```text
usage: ueagent release [-h] --approve APPROVE target

positional arguments:
  target

options:
  -h, --help         show this help message and exit
  --approve APPROVE
```

### `ueagent hygiene migration --help`

```text
usage: ueagent migration [-h] target restored

positional arguments:
  target
  restored

options:
  -h, --help  show this help message and exit
```

### `ueagent hygiene cache-review --help`

```text
usage: ueagent cache-review [-h] target

positional arguments:
  target

options:
  -h, --help  show this help message and exit
```

### `ueagent hygiene runs --help`

```text
usage: ueagent runs [-h]

options:
  -h, --help  show this help message and exit
```

### `ueagent hygiene assets --help`

```text
usage: ueagent assets [-h] target

positional arguments:
  target

options:
  -h, --help  show this help message and exit
```
