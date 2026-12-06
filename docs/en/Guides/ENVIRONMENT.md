# Environment and file associations

### Git LFS projects

By default, `ueagent setup` reports Git LFS and filter status. Explicitly use `ueagent setup --install-lfs` to install through Homebrew on Mac or WinGet on Windows. Use `ueagent setup --init-lfs` to initialize user Git filters with the official conflict safeguards. Existing hooks and authentication are preserved. With smudge enabled, a normal clone checks out LFS objects automatically.

`ueagent doctor --project PROJECT` reports unresolved Unreal asset pointers. Inspect missing objects and disk requirements with `ueagent hygiene lfs-audit PROJECT --current`. After authorizing recovery, run `ueagent hygiene lfs-audit PROJECT --recover` to check the worktree and cache volumes, pull through Git LFS from origin, then verify the assets. Use `git lfs fsck --dry-run` for a separate integrity check.


```powershell
ueagent doctor --project .\MyGame.uproject
ueagent association
```

`doctor` reads `EngineAssociation` and the local engine registration. Use `--engine` to select an explicit engine root. Inspect `missing` and the project’s editor state before building or running Automation.

Default `association` is read-only. On macOS it reports the Launch Services handler and bundle ID. Use Finder’s Get Info > Open with to inspect or change the default app. Use `ueagent association --wizard` to review and confirm Windows changes when repair is needed. Open the intended project afterwards to verify the repaired association end to end.

If Automation produced no report, check `editor.log` and `console.log`. Read `build.log` when a native build was needed. If an editor is already open, close the intended instance and leave other projects running.

## macOS Apple Silicon

Use arm64 Python 3.11+, UE for Mac, and an Xcode version supported by that engine. Complete Xcode first-launch setup and check that `xcrun metal --version` succeeds. Install Xcode’s Metal Toolchain component if it is missing. Set `--engine` or `UE5_ROOT` to the installation root containing `Engine/`. A numeric `EngineAssociation` must match the engine's major and minor version. Without an explicit root, the CLI checks the Epic Launcher manifest, Unreal's `Install.ini` registry and the default install directory. Use `--engine` if several installations match.

Run these commands from the DevKit checkout. Copy the descriptor and source on the first run and reuse the same disposable host afterwards. Close all Unreal Editor instances first. On macOS, the process check reports editor PIDs, and the isolated run requires all editors to be closed.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .

drive="/Volumes/ExternalSSD"
engine="$drive/Epic Games/UE_5.8"
host="$drive/UEAgentLabs/AgentDevTestHost"
# Keep build output, reports, temporary files, and the local UE cache on the SSD.
export UEAGENT_ARTIFACTS="$drive/UEAgentLabs/Artifacts"
export TMPDIR="$drive/UEAgentLabs/tmp"
mkdir -p "$TMPDIR" "$UEAGENT_ARTIFACTS" "$drive/UEAgentLabs/DDC" "$drive/UEAgentLabs/ZenData"
mkdir -p "$host"
ueagent hygiene preflight "$host" --peak-gib 2
if [ ! -f "$host/AgentDevTestHost.uproject" ]; then
  cp Tools/TestHost/AgentDevTestHost.uproject "$host/"
  ditto Tools/TestHost/Source "$host/Source"
fi
ueagent doctor --project "$host/AgentDevTestHost.uproject" --engine "$engine" --verbose
ueagent run --native --project "$host/AgentDevTestHost.uproject" --engine "$engine" \
  --editor-arg="-ZenDataPath=$drive/UEAgentLabs/ZenData" \
  --editor-arg="-LocalDataCachePath=$drive/UEAgentLabs/DDC" \
  --test DevKit.Observation.ActorLocation --timeout 900
```

`doctor` reports the project, version, tool paths, and `missing`. The run prints the report directory first. For acceptance, confirm `PASS` in `result.json` and `Success` for the exact test in `Automation/index.json`. Keep `report.md`, `environment.json`, `build.log`, and `editor.log`. Set `run` to the reported directory to recheck with `ueagent check-report "$run/Automation/index.json" --test DevKit.Observation.ActorLocation`. This Editor Automation / NullRHI test reads back an actor position from C++. Keep Automation logs for acceptance review.
