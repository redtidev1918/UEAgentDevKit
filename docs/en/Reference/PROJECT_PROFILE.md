# Profiles and environment variables

The project profile for `doctor` and `run` accepts required `project`, optional `engine`, and optional `automation`. The latter accepts only `target` and `test`. Paths resolve relative to the profile and explicit CLI options take precedence. Unknown keys and empty strings are errors.

```json
{
  "project": "MyGame.uproject",
  "automation": {
    "target": "MyGameEditor",
    "test": "MyGame.Smoke"
  }
}
```


| Environment variable | Purpose |
| --- | --- |
| `UEAGENT_ARTIFACTS` | Root for runs and hygiene reports |
| `UEAGENT_RESERVE_GIB` | Minimum free-space reserve, 2 GiB by default |
| `UEAGENT_TARGET_GIB` | Free-space target used for preflight advisories |

See [CLI reference](/en/Reference/CLI.md) and [profile parsing](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tools/project_profile.py).

## Playtest Scenario {#scenario}

Scenario requires UEAgentDevKit 0.4.0 or later. Install `ueagentdevkit[media]` on Windows. To prepare a project for recording, close its editor, run `ueagent setup --capture-project MyGame.uproject`, and build its Editor target. Each run uses one command to connect to Monolith, start rendered PIE, replay input, check assertions, and collect the recording.

```powershell
ueagent scenario MyGame.uproject --profile Tools/UEAgent/playtest.json
```

```json
{
  "version": 1,
  "map": "/Game/Maps/Playtest",
  "seconds": 8,
  "min_fps": 12,
  "steps": [
    {"op": "down", "key": "W"},
    {"op": "wait", "seconds": 1},
    {"op": "up", "key": "W"},
    {"op": "sample", "label": "walk"}
  ],
  "assertions": [
    {"sample": "walk", "field": "displacement_cm", "op": "gte", "value": 100}
  ]
}
```

Omit `map` to use the current level. The command refuses existing PIE sessions and refuses to switch away from an unsaved level. It stops its own PIE session and leaves the editor open. Set `ready_timeout` to override the 45-second wait for a player pawn.

If UE reports an invalid Zen data path on cold launch, use `--local-ddc <existing writable directory>` to select a filesystem cache for that launch.

Steps support `down`, `up`, `wait`, `sample`, and `axis`. Supply an axis `value` from -1 to 1 and pair each key press with a release. Assertions support `eq`, `gte`, and `lte`, and refer to `after` by default. Use `before` or a named sample to check another point. Fields include `actor_class`, coordinates `cm`, `displacement_cm` from the starting position, and game time `seconds`. For custom fields, name a local `probe` script beside the scenario and authorize it with `--allow-project-probe`. It runs in the editor and prints a JSON object on its last line. Its keys are available with the `probe.` prefix.

Exit 0 requires both the assertions and the recording to pass. The run collects `gameplay.mp4`, `game.wav`, `events.jsonl`, `result.json`, raw frames, and `artifacts.json`. Set `allow_silence: true` for a silent game. The result still reports audio RMS.
