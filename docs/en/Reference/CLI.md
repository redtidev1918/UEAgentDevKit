# CLI and results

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

`--expect-tests JSON` requires all exact paths in a nonempty array to run and pass. `--strict-identity` separately requires `VERIFIED`. Offline `--evidence RUN_FOLDER` also enables strict mode. Both modes reject `STALE`. See [results and exit codes](/en/Agent/VERIFICATION.md#strict-automation).

## Argument help

The output below is generated from the public CLI.

### `ueagent --help`

```text
usage: ueagent [-h] [--version]
                  {setup,connect,timeline,compare,pie-lab,mux,record,pck,association,resources,perf,uap-lab,inspector,windows,media,hygiene,pie,scenario,verify-animation,doctor,run,check-report}
                  ...

UE project inspection, isolated Automation, and offline report validation.

positional arguments:
  {setup,connect,timeline,compare,pie-lab,mux,record,pck,association,resources,perf,uap-lab,inspector,windows,media,hygiene,pie,scenario,verify-animation,doctor,run,check-report}
    setup               Inspect dependencies and configure local providers
    association         Inspect the .uproject file association as JSON
    resources           Plan builds, check load and review interruptions
    perf                Analyze and compare exported Unreal Insights CPU
                        events offline
    uap-lab             Build the pinned UnrealAgentPlayer and exercise a
                        disposable rendered host
    pie                 Run rendered PIE movement and evidence capture in a
                        dedicated test host
    scenario            Run a project-defined PIE scenario and collect
                        gameplay evidence
    verify-animation    Run Layered Blend, state-machine and Montage probes in
                        a disposable lab

options:
  -h, --help            show this help message and exit
  --version             Show the UEAgentDevKit version and exit
```

### `ueagent setup --help`

```text
usage: ueagent setup [-h] [--install-lfs] [--init-lfs]
                        [--umg-plugin UMG_PLUGIN] [--umg-alias UMG_ALIAS]
                        [--skills-dir SKILLS_DIR]
                        [--global | --global-status | --remove-global]
                        [--codex] [--capture-project CAPTURE_PROJECT]

options:
  -h, --help            show this help message and exit
  --install-lfs         Install official Git LFS through the platform package
                        manager
  --init-lfs            Initialize Git LFS filters without changing repository
                        hooks
  --umg-plugin UMG_PLUGIN
                        Locally installed UmgMcp.uplugin
  --umg-alias UMG_ALIAS
  --skills-dir SKILLS_DIR
                        Install DevKit agent skills into this directory
  --global              Install or update user skills and initialize local
                        experience
  --global-status       Report user integration paths and status without
                        writing
  --remove-global       Remove managed user integration and keep experience
                        and settings
  --codex               Include Codex instructions in a global operation
  --capture-project CAPTURE_PROJECT
                        Install and enable the source viewport capture plugin
```

### `ueagent connect --help`

```text
usage: connect_editor.py [-h] [--project PROJECT] [--provider PROVIDER]
                         [--widget WIDGET] [--asset ASSET] [--client CLIENT]
                         [--capability CAPABILITY] [--engine ENGINE]
                         [--local-ddc LOCAL_DDC] [--umg-alias UMG_ALIAS]
                         [--epic-preview] [--mcp-port MCP_PORT] [--dry-run]
                         [--no-register] [--auto-enable] [--no-install]
                         [--build-source] [--verbose]
                         [target]

Use the pinned upstream capability router and register an exact Codex
endpoint.

positional arguments:
  target                Unreal project descriptor

options:
  -h, --help            show this help message and exit
  --project PROJECT
  --provider PROVIDER
  --widget WIDGET       Read a known /Game widget tree from the matched UMG
                        instance
  --asset ASSET         Asset to read for --capability blueprint, animgraph or
                        niagara
  --client CLIENT
  --capability CAPABILITY
  --engine ENGINE
  --local-ddc LOCAL_DDC
                        Use an existing filesystem DDC directory on cold
                        launch
  --umg-alias UMG_ALIAS
                        Existing Codex stdio registration for UMG
  --epic-preview        Use isolated Win64 UE 5.9 Blueprint checks without
                        registration or installation
  --mcp-port MCP_PORT   Require this running Epic preview endpoint port
  --dry-run
  --no-register
  --auto-enable
  --no-install
  --build-source
  --verbose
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
                         [--verbose]

options:
  -h, --help         show this help message and exit
  --project PROJECT
  --profile PROFILE  Read project, engine and Automation defaults from JSON
  --engine ENGINE
  --mcp              Include read-only upstream plugin and listener inventory
  --mcp-url MCP_URL  List tools at an explicit loopback endpoint
  --verbose          Print full environment JSON instead of a concise summary
```

### `ueagent run --help`

```text
usage: ueagent run [-h] [--project PROJECT] [--profile PROFILE]
                      [--engine ENGINE]
                      [--build-policy {auto,conservative,balanced,performance}]
                      [--max-actions MAX_ACTIONS]
                      [--monitor {standard,minimal,off}] [--no-uba]
                      [--no-uba-detour] [--memory-warning-mib MIB] [--dry-run]
                      [--test TEST] [--expect-tests JSON] [--strict-identity]
                      [--target TARGET] [--native] [--skip-build]
                      [--editor-arg EDITOR_ARG] [--timeout TIMEOUT]

options:
  -h, --help            show this help message and exit
  --project PROJECT
  --profile PROFILE     Read project, engine and Automation defaults from JSON
  --engine ENGINE
  --build-policy {auto,conservative,balanced,performance}
  --max-actions MAX_ACTIONS
                        Explicit UBT action limit (default: UBT decides)
  --monitor {standard,minimal,off}
                        Resource sampling level
  --no-uba              Disable UBA for this Windows UE 5.9 build only
  --dry-run             Print a read-only JSON plan without invoking UE
  --test TEST
  --expect-tests JSON   Require every exact test path in a nonempty JSON array
  --strict-identity     Capture strict provenance and require a verified
                        native artifact
  --target TARGET
  --native              Use UE Automation without the optional MCP provider
  --skip-build          Compatibility flag. Native targets always receive an
                        incremental UBT check.
  --editor-arg EDITOR_ARG
                        Extra flag passed to UnrealEditor-Cmd (repeatable)
  --timeout TIMEOUT     Seconds per stage

Single-target UBT controls:
  These options apply only to compilation in resources plan/build or run
  --native.

  --no-uba-detour       Pass -UBANoDetour to this Windows UE 5.9 build only
  --memory-warning-mib MIB
                        Warn at or below this much available RAM without
                        stopping compilation (0 disables this warning)
```

### `ueagent resources --help`

```text
usage: ueagent resources [-h]
                         {plan,build,status,history,hold,acknowledge,wrap} ...

Read-only build plans, single-target compilation and explicit incident review.

positional arguments:
  {plan,build,status,history,hold,acknowledge,wrap}
    plan                Preview only
    build               Build one named UBT target
    status              Read live tasks and unresolved incidents
    history             Summarize the most recent 100 tasks
    hold                Persist a reported freeze without starting UE
    acknowledge         Resolve one incident without rerunning it
    wrap                Coordinate a trusted external non-build workflow

options:
  -h, --help            show this help message and exit
```

### `ueagent check-report --help`

```text
usage: ueagent check-report [-h] --test TEST [--expect-tests JSON]
                               [--strict-identity] [--evidence RUN_FOLDER]
                               index

positional arguments:
  index

options:
  -h, --help            show this help message and exit
  --test TEST
  --expect-tests JSON   Require every exact test path in a nonempty JSON array
  --strict-identity     Require strict provenance from the run containing
                        Automation/index.json
  --evidence RUN_FOLDER
                        Specify the original run directory and require strict
                        identity
```

### `ueagent pie-lab --help`

```text
usage: make_pie_lab.py [-h] --monolith MONOLITH [--name NAME]
                       [--graph-providers] [--movement-fixture]

Create an isolated content-only test host using a locally available Monolith
installation.

options:
  -h, --help           show this help message and exit
  --monolith MONOLITH  Path to the locally licensed Monolith.uplugin
  --name NAME          New directory and uproject name under Artifacts/Labs
  --graph-providers    Also enable locally installed Nwiro and UmgMcp
  --movement-fixture   Use the editable input-binding regression blueprint
```

### `ueagent pie --help`

```text
usage: pie_behavior.py [-h] --project PROJECT [--engine ENGINE]
                       [--profile PROFILE] [--min-cm MIN_CM]
                       [--ready-timeout READY_TIMEOUT]
                       [--fixture-bindings {on,off}]

Drive one Monolith PIE capture in an explicitly selected isolated test
project.

options:
  -h, --help            show this help message and exit
  --project PROJECT     Dedicated lab project; may launch an editor and load a
                        map
  --engine ENGINE       Explicit Unreal Engine root
  --profile PROFILE
  --min-cm MIN_CM
  --ready-timeout READY_TIMEOUT
  --fixture-bindings {on,off}
                        Set and compile the generated lab pawn's movement
                        binding
```

### `ueagent scenario --help`

```text
usage: scenario.py [-h] --profile PROFILE [--allow-project-probe]
                   [--local-ddc LOCAL_DDC] [--endpoint ENDPOINT] [--no-record]
                   [--mode {development,diagnosis,release}] [--no-video]
                   [--no-audio] [--no-assertions] [--no-evidence] [--verbose]
                   [--keep-editor]
                   project

Start rendered PIE, run a project scenario and collect synchronized gameplay
evidence.

positional arguments:
  project               Existing .uproject

options:
  -h, --help            show this help message and exit
  --profile PROFILE     Version 1 JSON scenario
  --allow-project-probe
                        Run the trusted Python probe named by the scenario
  --local-ddc LOCAL_DDC
                        Use an existing filesystem DDC directory on cold
                        launch
  --endpoint ENDPOINT   Reuse an already-verified loopback Monolith MCP
                        endpoint
  --no-record           Skip both video and audio recording
  --mode {development,diagnosis,release}
                        Development runs assertions only by default. Diagnosis
                        and release request capture and evidence.
  --no-video            Skip viewport video recording
  --no-audio            Skip master submix audio recording
  --no-assertions       Run steps without evaluating assertions
  --no-evidence         Skip extra evidence files and discard raw frames after
                        MP4 verification
  --verbose             Print full JSON result instead of a concise summary
  --keep-editor         Leave an editor this run cold-started open afterwards
```

### `ueagent verify-animation --help`

```text
usage: animation_runtime_verify.py [-h] [--local-ddc LOCAL_DDC] project

Run three isolated Monolith animation acceptance probes against engine
tutorial assets.

positional arguments:
  project               Disposable project copy under UEAGENT_ARTIFACTS/Labs

options:
  -h, --help            show this help message and exit
  --local-ddc LOCAL_DDC
                        Use an existing filesystem DDC directory on cold
                        launch
```

### `ueagent uap-lab --help`

```text
usage: ueagent [-h]
                  [--build-policy {auto,conservative,balanced,performance}]
                  [--max-actions MAX_ACTIONS]
                  [--monitor {standard,minimal,off}] [--dry-run]
                  [--engine ENGINE] [--min-cm MIN_CM] [--video] [--audio]
                  [--standalone-trace]

Build and exercise a pinned UnrealAgentPlayer in a private disposable
TestHost.

options:
  -h, --help            show this help message and exit
  --build-policy {auto,conservative,balanced,performance}
  --max-actions MAX_ACTIONS
                        Explicit UBT action limit (default: UBT decides)
  --monitor {standard,minimal,off}
                        Resource sampling level
  --dry-run             Print a read-only JSON plan without invoking UE
  --engine ENGINE
  --min-cm MIN_CM       Required Pawn displacement
  --video               Encode a timestamped clip of the PIE game's viewport
  --audio               Record the PIE master submix and mux it with the game
                        viewport
  --standalone-trace    Launch a bounded -game session and collect a CPU/frame
                        trace
```

### `ueagent record --help`

```text
usage: record.py [-h] [--seconds SECONDS] [--min-fps MIN_FPS] project

Record the selected project's live PIE viewport and master mix at wall-clock
speed.

positional arguments:
  project

options:
  -h, --help         show this help message and exit
  --seconds SECONDS
  --min-fps MIN_FPS  Fail the run if actual captured frames fall below this
                     rate
```

### `ueagent mux --help`

```text
usage: mux.py [-h] capture audio output

Mux timestamped PIE viewport frames and the output of the game's master
submix.

positional arguments:
  capture     Folder containing frames.csv and video.bgra
  audio       Matching stereo PCM master mix
  output

options:
  -h, --help  show this help message and exit
```

### `ueagent media --help`

```text
usage: ueagent [-h]
                  {windows,window,analyze,compare-video,record,record-status,record-stop,extract,compare,check-frames}
                  ...

Record, extract, or compare local video evidence.

positional arguments:
  {windows,window,analyze,compare-video,record,record-status,record-stop,extract,compare,check-frames}
    windows             List visible Unreal window IDs for an exact executable
    window              Record a specific Unreal window on Windows or macOS
    analyze             Probe, decode, hash and sample a clip
    compare-video       Render two event-aligned panels with elapsed time
    record              Record an OBS scene for a fixed duration or
                        interactively
    record-status       Show the current or latest interactive recording
                        status
    record-stop         Request a clean stop for an active recording owned by
                        this tool
    compare             Compare two clips at matching video time offsets
    check-frames        Validate capture or replay engine-frame continuity

options:
  -h, --help            show this help message and exit
```

### `ueagent timeline --help`

```text
usage: timeline.py [-h] --profile PROFILE --root ROOT --run-id RUN_ID --output
                   OUTPUT

Index the observations and images actually present in one saved run.

options:
  -h, --help         show this help message and exit
  --profile PROFILE
  --root ROOT
  --run-id RUN_ID
  --output OUTPUT
```

### `ueagent compare --help`

```text
usage: compare_behavior.py [-h] before after

Compare two completed movement runs with identical project, profile and input
path.

positional arguments:
  before
  after

options:
  -h, --help  show this help message and exit
```

### `ueagent inspector --help`

```text
usage: ueagent [-h] --project PROJECT --report REPORT [--role ROLE]
                  --snapshot SNAPSHOT [--baseline BASELINE] [--read]

options:
  -h, --help           show this help message and exit
  --project PROJECT
  --report REPORT
  --role ROLE
  --snapshot SNAPSHOT
  --baseline BASELINE
  --read
```

### `ueagent windows --help`

```text
usage: ueagent [-h] --project PROJECT

options:
  -h, --help         show this help message and exit
  --project PROJECT
```

### `ueagent pck --help`

```text
usage: godot_pck.py [-h] {summary,list,extract} ...

Generic read-only Godot PCK (v2/v3/v4) indexer and selective extractor.
Strictly read-only on source .pck files. Enforces path-traversal guards,
extraction byte budgets, and records SHA-256 digests for every read or
extracted entry. Contains zero game-specific hardcoding.

positional arguments:
  {summary,list,extract}
    summary             Print JSON summary of a Godot PCK
    list                List entry paths matching an optional prefix or suffix
    extract             Selectively extract entries under a byte budget

options:
  -h, --help            show this help message and exit
```

### `ueagent hygiene --help`

```text
usage: ueagent [-h]
                  {package-build,package-accept,package-reject,package-status,preflight,volumes,menu,discover,audit,lfs-audit,dedup,plan,archive,verify,restore,release,migration,cache-review,runs,assets}
                  ...

UEAgentDevKit project hygiene CLI and interactive menu.

positional arguments:
  {package-build,package-accept,package-reject,package-status,preflight,volumes,menu,discover,audit,lfs-audit,dedup,plan,archive,verify,restore,release,migration,cache-review,runs,assets}
    preflight           Check peak incremental space before a manual build or
                        capture
    volumes             Snapshot free space on source, archive and restore
                        volumes

options:
  -h, --help            show this help message and exit
```

### `ueagent perf --help`

```text
usage: ueagent perf [-h] {analyze,compare} ...

Compare event-aligned Unreal Insights exports, without opening a project.

positional arguments:
  {analyze,compare}
    analyze          Measure one event and its enclosing frame
    compare          Compare compatible sample medians (after minus before)

options:
  -h, --help         show this help message and exit
```

### `ueagent perf analyze --help`

```text
usage: ueagent perf analyze [-h] --frames FRAMES --events EVENTS --event EVENT
                            [--thread THREAD] [--frame-track FRAME_TRACK]
                            [--occurrence OCCURRENCE]
                            [--wait WAIT | --no-wait]
                            [--start-event START_EVENT] [--context CONTEXT]
                            [--output OUTPUT]

options:
  -h, --help            show this help message and exit
  --frames FRAMES
  --events EVENTS
  --event EVENT         Exact target timer name
  --thread THREAD
  --frame-track FRAME_TRACK
  --occurrence OCCURRENCE
                        One-based occurrence
  --wait WAIT
  --no-wait
  --start-event START_EVENT
                        Measure from an earlier timer start
  --context CONTEXT     Artifact and conditions JSON for comparison
  --output OUTPUT       Create a new JSON file instead of stdout
```

### `ueagent perf compare --help`

```text
usage: ueagent perf compare [-h] --before BEFORE [BEFORE ...] --after AFTER
                            [AFTER ...] [--output OUTPUT]

options:
  -h, --help            show this help message and exit
  --before BEFORE [BEFORE ...]
  --after AFTER [AFTER ...]
  --output OUTPUT       Create a new JSON file instead of stdout
```

### `ueagent resources plan --help`

```text
usage: ueagent resources plan [-h] [--engine ENGINE] --target TARGET
                              [--configuration {Development,Shipping,DebugGame}]
                              [--peak-gib PEAK_GIB] [--fresh] [--rebuild]
                              [--purpose {source,learn,feature,ab}]
                              [--evidence EVIDENCE]
                              [--build-policy {auto,conservative,balanced,performance}]
                              [--max-actions MAX_ACTIONS]
                              [--monitor {standard,minimal,off}] [--no-uba]
                              [--no-uba-detour] [--memory-warning-mib MIB]
                              [--dry-run]
                              project

positional arguments:
  project

options:
  -h, --help            show this help message and exit
  --engine ENGINE
  --target TARGET
  --configuration {Development,Shipping,DebugGame}
  --peak-gib PEAK_GIB
  --fresh               Treat this workspace as newly isolated
  --rebuild             Model a cold rebuild without cleaning
  --purpose {source,learn,feature,ab}
  --evidence EVIDENCE   Existing trace or executable for review
  --build-policy {auto,conservative,balanced,performance}
  --max-actions MAX_ACTIONS
                        Explicit UBT action limit (default: UBT decides)
  --monitor {standard,minimal,off}
                        Resource sampling level
  --no-uba              Disable UBA for this Windows UE 5.9 build only
  --dry-run             Print a read-only JSON plan without invoking UE

Single-target UBT controls:
  These options apply only to compilation in resources plan/build or run
  --native.

  --no-uba-detour       Pass -UBANoDetour to this Windows UE 5.9 build only
  --memory-warning-mib MIB
                        Warn at or below this much available RAM without
                        stopping compilation (0 disables this warning)
```

### `ueagent resources build --help`

```text
usage: ueagent resources build [-h] [--engine ENGINE] --target TARGET
                               [--configuration {Development,Shipping,DebugGame}]
                               [--peak-gib PEAK_GIB] [--fresh]
                               [--timeout TIMEOUT]
                               [--build-policy {auto,conservative,balanced,performance}]
                               [--max-actions MAX_ACTIONS]
                               [--monitor {standard,minimal,off}] [--no-uba]
                               [--no-uba-detour] [--memory-warning-mib MIB]
                               [--dry-run]
                               project

positional arguments:
  project

options:
  -h, --help            show this help message and exit
  --engine ENGINE
  --target TARGET
  --configuration {Development,Shipping,DebugGame}
  --peak-gib PEAK_GIB
  --fresh               Treat this workspace as newly isolated
  --timeout TIMEOUT
  --build-policy {auto,conservative,balanced,performance}
  --max-actions MAX_ACTIONS
                        Explicit UBT action limit (default: UBT decides)
  --monitor {standard,minimal,off}
                        Resource sampling level
  --no-uba              Disable UBA for this Windows UE 5.9 build only
  --dry-run             Print a read-only JSON plan without invoking UE

Single-target UBT controls:
  These options apply only to compilation in resources plan/build or run
  --native.

  --no-uba-detour       Pass -UBANoDetour to this Windows UE 5.9 build only
  --memory-warning-mib MIB
                        Warn at or below this much available RAM without
                        stopping compilation (0 disables this warning)
```

### `ueagent resources status --help`

```text
usage: ueagent resources status [-h]

options:
  -h, --help  show this help message and exit
```

### `ueagent resources history --help`

```text
usage: ueagent resources history [-h]

options:
  -h, --help  show this help message and exit
```

### `ueagent resources hold --help`

```text
usage: ueagent resources hold [-h]

options:
  -h, --help  show this help message and exit
```

### `ueagent resources acknowledge --help`

```text
usage: ueagent resources acknowledge [-h] --approved id

positional arguments:
  id

options:
  -h, --help  show this help message and exit
  --approved
```

### `ueagent resources wrap --help`

```text
usage: ueagent resources wrap [-h] --kind
                              {shader,cook,gauntlet,pie,obs,render,insights}
                              ...

positional arguments:
  command

options:
  -h, --help            show this help message and exit
  --kind {shader,cook,gauntlet,pie,obs,render,insights}
```

### `ueagent media record --help`

```text
usage: ueagent record [-h] [--config CONFIG] [--scene SCENE]
                         [--seconds SECONDS] [--interactive] [--hotkey HOTKEY]
                         [--no-hotkey] [--tail-seconds TAIL_SECONDS]
                         [--prepare-scene] [--window-timeout WINDOW_TIMEOUT]
                         [--port PORT] [--exe EXE] [--pid PID] [--hwnd HWND]
                         [--run RUN]

options:
  -h, --help            show this help message and exit
  --config CONFIG       JSON config with scene, exe, launch_args, run and
                        hotkey
  --scene SCENE
  --seconds SECONDS
  --interactive         Record until the player presses the stop hotkey or
                        runs record-stop
  --hotkey HOTKEY       Global stop hotkey on Windows (default: ctrl+shift+f9)
  --no-hotkey           Disable global stop hotkey and use record-stop instead
  --tail-seconds TAIL_SECONDS
                        Seconds to keep recording after stop is requested
                        (default: 2.0)
  --prepare-scene       Non-destructively bind the dedicated Windows OBS scene
                        to the target window
  --window-timeout WINDOW_TIMEOUT
                        Seconds to wait for a launched Unreal window (default:
                        90)
  --port PORT
  --exe EXE             Verify the dedicated OBS source against this Unreal
                        executable
  --pid PID
  --hwnd HWND
  --run RUN
```

### `ueagent media compare --help`

```text
usage: ueagent compare [-h] [--seconds SECONDS [SECONDS ...]]
                          [--start START] [--end END] [--interval INTERVAL]
                          [--before-offset BEFORE_OFFSET]
                          [--after-offset AFTER_OFFSET] --run RUN
                          before after

positional arguments:
  before                Clip for the left panel
  after                 Clip for the right panel

options:
  -h, --help            show this help message and exit
  --seconds SECONDS [SECONDS ...]
                        Video time offsets in seconds, in output order
  --start START         Time in seconds for the comparison range
  --end END             Time in seconds for the comparison range
  --interval INTERVAL   Time in seconds for the comparison range
  --before-offset BEFORE_OFFSET
                        Seconds to add to the left video
  --after-offset AFTER_OFFSET
                        Seconds to add to the right video
  --run RUN
```

### `ueagent media check-frames --help`

```text
usage: ueagent check-frames [-h] [--first FIRST] [--last LAST]
                               [--fixed-fps FIXED_FPS]
                               input

positional arguments:
  input

options:
  -h, --help            show this help message and exit
  --first FIRST         First sample frame, inclusive
  --last LAST           Last sample frame, inclusive
  --fixed-fps FIXED_FPS
                        Check the declared simulation step in per-frame replay
                        JSONL
```

### `ueagent media windows --help`

```text
usage: ueagent windows [-h] --exe EXE

options:
  -h, --help  show this help message and exit
  --exe EXE
```

### `ueagent media window --help`

```text
usage: ueagent window [-h] --exe EXE --pid PID --hwnd HWND [--fps 1..120]
                         [--width WIDTH]
                         [--encoder {libx264,h264_nvenc,h264_amf,h264_qsv}]
                         --seconds SECONDS --run RUN

options:
  -h, --help            show this help message and exit
  --exe EXE
  --pid PID
  --hwnd HWND
  --fps 1..120
  --width WIDTH
  --encoder {libx264,h264_nvenc,h264_amf,h264_qsv}
  --seconds SECONDS
  --run RUN
```

### `ueagent media analyze --help`

```text
usage: ueagent analyze [-h] --run RUN video

positional arguments:
  video

options:
  -h, --help  show this help message and exit
  --run RUN
```

### `ueagent media compare-video --help`

```text
usage: ueagent compare-video [-h] [--before-offset BEFORE_OFFSET]
                                [--after-offset AFTER_OFFSET]
                                [--labels LABELS LABELS] [--speed SPEED]
                                --seconds SECONDS --run RUN
                                before after

positional arguments:
  before
  after

options:
  -h, --help            show this help message and exit
  --before-offset BEFORE_OFFSET
  --after-offset AFTER_OFFSET
  --labels LABELS LABELS
  --speed SPEED
  --seconds SECONDS     Duration on the source timeline
  --run RUN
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
usage: ueagent lfs-audit [-h] [--verify-content | --current | --recover]
                            [target]

positional arguments:
  target

options:
  -h, --help        show this help message and exit
  --verify-content
  --current         Report current checkout coverage and missing Git LFS bytes
  --recover         Preflight, pull from origin and verify current Git LFS
                    assets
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

### `ueagent hygiene package-build --help`

```text
usage: ueagent package-build [-h]
                                [--build-policy {auto,conservative,balanced,performance}]
                                [--max-actions MAX_ACTIONS]
                                [--monitor {standard,minimal,off}] [--no-uba]
                                [--dry-run] [--engine ENGINE]
                                [--peak-gib PEAK_GIB] [--timeout TIMEOUT]
                                project

positional arguments:
  project

options:
  -h, --help            show this help message and exit
  --build-policy {auto,conservative,balanced,performance}
  --max-actions MAX_ACTIONS
                        Explicit UBT action limit (default: UBT decides)
  --monitor {standard,minimal,off}
                        Resource sampling level
  --no-uba              Disable UBA for this Windows UE 5.9 build only
  --dry-run             Print a read-only JSON plan without invoking UE
  --engine ENGINE
  --peak-gib PEAK_GIB   Override the policy estimate for this build
  --timeout TIMEOUT
```

### `ueagent hygiene package-status --help`

```text
usage: ueagent package-status [-h] project

positional arguments:
  project

options:
  -h, --help  show this help message and exit
```

### `ueagent hygiene package-accept --help`

```text
usage: ueagent package-accept [-h] --evidence EVIDENCE [--pin]
                                 project candidate

positional arguments:
  project
  candidate

options:
  -h, --help           show this help message and exit
  --evidence EVIDENCE
  --pin
```

### `ueagent hygiene package-reject --help`

```text
usage: ueagent package-reject [-h] project candidate

positional arguments:
  project
  candidate

options:
  -h, --help  show this help message and exit
```
