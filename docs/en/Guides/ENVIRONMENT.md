# Environment and file associations

```powershell
ueagent doctor --project .\MyGame.uproject
ueagent association
```

`doctor` reads `EngineAssociation` and the local engine registration. Use `--engine` to select an explicit engine root. Inspect `missing` and the project’s editor state before building or running Automation.

Default `association` is read-only. On macOS it reports the Launch Services handler and bundle ID. Use Finder’s Get Info > Open with to inspect or change the default app. Use `ueagent association --wizard` to review and confirm Windows changes when repair is needed. Open the intended project afterwards to verify the repaired association end to end.

If Automation produced no report, check `editor.log` and `console.log`. Read `build.log` when a native build was needed. Close the intended editor on Windows. On macOS, close all Unreal Editor instances before an isolated run.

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

## Git LFS projects {#git-lfs}

Use a Git worktree with access to `origin`. With Git installed, plain `ueagent setup` reports the LFS executable, filter status and skip-smudge environment flag. Explicitly use `ueagent setup --install-lfs` when installation is needed. It calls Homebrew on Mac and WinGet on Windows. Reopen the shell if the installer changed PATH. Use `ueagent setup --init-lfs` to initialize user filters with Git LFS conflict checks and leave repository hooks intact. A normal clone checks out LFS objects when smudge is enabled and the remote is accessible.

1. Run `ueagent doctor --project PROJECT` with the actual .uproject path. Quote paths containing spaces. Check `lfs.unresolved_assets`. The scan covers `.uasset`, `.umap`, `.ubulk` and `.uexp` pointers in project and plugin Content directories. Connect, native Automation and package builds stop when those pointers remain.
2. Run `ueagent hygiene lfs-audit PROJECT --current`. Open the printed JSON report for `missing_objects`, deduplicated `download_bytes`, `pending_paths`, `checkout_bytes` and `object_cache`. A complete cache can still leave pointers in the checkout. Use `ueagent hygiene volumes PATH1 PATH2` to identify the checkout and cache volumes and `hygiene preflight --peak-gib N PATH` to check headroom when needed.
3. Authorize recovery with `ueagent hygiene lfs-audit PROJECT --recover`. It budgets the checkout and object cache volumes before downloading, combining both estimates when they share a volume. Insufficient space stops recovery. It pulls current checkout objects from `origin` with existing credentials and cache, ignoring LFS fetch path filters for this pull. Keep the existing clone.
4. Confirm `PASS` and no missing objects or pending paths in the recovery report, then rerun `doctor`. Recovery runs read-only `git lfs fsck --dry-run` and verifies checkout SHA-256 digests. You can run the fsck command separately at the repo root. Pointer detection also works in exported trees. Recovery requires a Git repository and access to its LFS remote.
