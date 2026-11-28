# Tool side effects and verification

| Operation | Side effects and acceptance |
| --- | --- |
| `doctor`, `check-report` | Read environment or evidence. Inspect both JSON and exit status |
| `run --native` | May build, start the editor and write reports. Check project, exact test, fresh result and normal exit |
| `hygiene audit` | Reads the project and writes a report. Surface scan errors |
| `hygiene release`, association wizard | May delete files or alter system settings. Confirm authorization and recovery first |

Record failures and untested paths separately from passes. Use an explicit input and reproducible scene for visible behavior. If MCP evidence only covers the endpoint, verify the editor project and PID before relying on tool output.
