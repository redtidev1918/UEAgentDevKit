# CLI and results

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
