
## Media evidence and frame sequences

Final video, structured records and raw captures serve different purposes. Retain final MP4/MKV clips, JSON/JSONL records, key logs, scripts, input configuration and acceptance records. Keep at least beginning, middle and ending representative frames from each continuous sequence, plus every event frame needed to explain the finding. Preserve the mapping to original frame indices, timestamps and paths. Remove redundant raw frames only after the final clip decodes completely and its digest matches, event evidence is retained, and no later analysis depends on the source frames.

Do not classify temporary artifacts by extension alone. A UTrace file may be the only Unreal Insights performance evidence; BGRA may be the only raw capture; PDB belongs to a particular build; and EXE/PAK/UCAS/UTOC may be part of the current playable package. Intermediate and DDC are generally regenerable, but stop writers before cleanup. Review plugin binaries, unique experiment inputs, autosaves and crash reports in Saved individually. Record logical bytes removed separately from the actual increase in free space on the volume.
# Automation evidence and recovery

Each `execute` call creates a fresh directory for the invocation, environment, commands and logs. That protects against reading a stale report. NullRHI executes assertions and is suitable for testing defined state. Rendering, real input, pacing and audio need live evidence.

Separate source, assets and unique evidence from regenerable data. A Git LFS pointer identifies expected content. Proving remote recovery requires verifying the actual object. Archive, verify, restore and release are distinct stages. See [`Tools/Hygiene/recovery.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tools/Hygiene/recovery.py) and [`Tools/Hygiene/lifecycle.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tools/Hygiene/lifecycle.py). Preserve the source after failures or incomplete scans.
