# Environment and file associations


```powershell
ueagent doctor --project .\MyGame.uproject
ueagent association
```

`doctor` reads `EngineAssociation` and the local engine registration. Use `--engine` to select an explicit engine root. Inspect `missing` and the project’s editor state before building or running Automation.

Default `association` is read-only. Use `ueagent association --wizard` to review and confirm Windows changes when repair is needed. Open the intended project afterwards to verify the repaired association end to end.

If Automation produced no report, check `editor.log` and `console.log`. Read `build.log` when a native build was needed. If an editor is already open, close the intended instance and leave other projects running.
