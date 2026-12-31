# Environment and file associations

```powershell
ueagent doctor --project .\MyGame.uproject
ueagent association
```

Start with `doctor`. It uses `EngineAssociation` and your local engine registration to find Unreal. If it picks the wrong installation, pass `--engine` with the intended root. Check `missing` and whether the project is open in an editor before building or running Automation.

Default `association` is read-only. On macOS it reports the Launch Services handler and bundle ID. Use Finder’s Get Info > Open with to inspect or change the default app. Use `ueagent association --wizard` to review and confirm Windows changes when repair is needed. Open the intended project afterwards to verify the repaired association end to end.

If Automation produced no report, check `editor.log` and `console.log`. Read `build.log` when a native build was needed. Close the intended editor on Windows. On macOS, close all Unreal Editor instances before an isolated run.

## macOS Apple Silicon

If `doctor` reports `Not executable`, verify the installation in Epic Launcher, then check the named file with `ls -l` and inspect the volume mount options. Restore user execute permission only on verified binaries missing that bit. Avoid recursive permission changes.

The CLI reads the latest entry for each installation in Epic Launcher’s `com.epicgames.eglv2/installations.jsonl`. Only completed Mac engine entries qualify. If `doctor --engine` finds a version but lists UnrealBuildTool or UnrealEditor under `missing`, finish the installation in Epic Launcher before building.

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

## Android toolchain and device-free builds on Windows {#windows-android}

For Android ARM64 on a Windows x64 host, check Epic’s Android Requirements for your exact engine version. The UE 5.8 configuration recorded here used OpenJDK 21, NDK `r27c`, SDK 35 and Build Tools 35.0.1.

- **Check the toolchain.** Confirm the engine includes `Engine/Binaries/Android`, set `ANDROID_HOME`, `NDKROOT` and `JAVA_HOME`, and add `platform-tools` (`adb`) to `PATH`. UBT's `-Mode=ValidatePlatforms -OutputSDKs -AllPlatforms` should report `##PlatformValidate: Android VALID <NDK>`.
- **Temporary Gradle drive.** The UE 5.8 Windows packaging run used `subst` to shorten the path to `Intermediate/Android/arm64/gradle`. A temporary free letter such as `Z:` is not another physical disk. The build script releases the mapping when it finishes.
- **Cook stalls with a local proxy.** In the recorded setup, a Fake-IP resolution in `198.18.0.0/15` coincided with a ZenStore connection stall. The tested UE 5.8 installation set `bUseZenStore=True` in `BaseGame.ini`; `-nozenstore` did not override the setting. Confirm the failure in the Cook log before adjusting it. With no active Cook, remove only the stale generated `Saved/Cooked/<Target>/ue.projectstore` and pass `-AdditionalCookerOptions=-ini:Game:[/Script/UnrealEd.ProjectPackagingSettings]:bUseZenStore=False` to `BuildCookRun`.
- **Check a self-contained APK.** In the tested UE 5.8 workflow with `bPackageDataInsideApk=True`, `MakeApk` looked for the data at `Saved/StagedBuilds/<Flavor>.obb`; custom `-stagingdirectory` left it out. Use the default staging path and `-archive -archivedirectory=<destination>` for the delivery copy. Inspect the APK for `assets/main.obb.png`. Check the target store's AAB requirements separately.
- **Keep results separate.** Compilation, shader compilation, Cook and packaging do not need a phone. An emulator can check basic startup and UI. Check GPU rendering, frame times, memory, thermal behavior, touch and physical LAN play on the actual device.

## Git LFS projects {#git-lfs}

Run `ueagent setup` to check whether Git LFS is installed, its filters are configured, and the environment skips smudging. This check is read-only.

- To install Git LFS, run `ueagent setup --install-lfs`. It uses WinGet on Windows and Homebrew on macOS. If the shell still cannot find `git lfs`, reopen it to refresh PATH.
- To initialize the user’s LFS filters, run `ueagent setup --init-lfs`. Git LFS checks for conflicting settings and leaves repository hooks intact. A normal clone checks out LFS objects when smudging is enabled and the remote is accessible.

For an existing checkout, replace `PROJECT` with your `.uproject` path:

1. Run `ueagent doctor --project "PROJECT"` and check `lfs.unresolved_assets`. For both project and plugin Content, `doctor` checks `.uasset`, `.umap`, `.ubulk`, and `.uexp` files for LFS pointers. Connect, native Automation, and package builds stop when any of these pointers remain.
2. Run `ueagent hygiene lfs-audit "PROJECT" --current` and open the JSON report. Check `missing_objects` and `download_bytes` for missing objects and download size, counting each object once. Check `pending_paths` and `checkout_bytes` for files that still need to be written. A complete object cache can coexist with pointers in the worktree. Use `object_cache` and `ueagent hygiene volumes PATH1 PATH2` to identify the two volumes. Check available space with `ueagent hygiene preflight --peak-gib N PATH`.
3. Once you authorize the download, run `ueagent hygiene lfs-audit "PROJECT" --recover`. Recovery checks free space on both volumes and adds the estimates if they share a volume. It stops if space is insufficient. It uses the existing credentials and cache to fetch the current checkout’s objects from `origin`, ignoring LFS fetch path filters for this pull. Keep the existing clone.
4. Confirm `PASS` and verify that no missing objects or pending paths remain. Then rerun `doctor`. Recovery runs `git lfs fsck --dry-run` and checks the SHA-256 of the recovered files. You can also run that read-only fsck command at the repository root.

Pointer detection also works in an exported project. Recovery requires a Git worktree with access to its LFS remote.
