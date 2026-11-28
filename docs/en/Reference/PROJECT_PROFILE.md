# Profiles and environment variables

A profile accepts required `project`, optional `engine`, and optional `automation`. The latter accepts only `target` and `test`. Paths resolve relative to the profile and explicit CLI options take precedence. Unknown keys and empty strings are errors.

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
