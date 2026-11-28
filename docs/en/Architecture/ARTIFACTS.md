# Automation evidence and recovery

Each `execute` call creates a fresh directory for the invocation, environment, commands and logs. That protects against reading a stale report. NullRHI executes assertions and is suitable for testing defined state. Rendering, real input, pacing and audio need live evidence.

Separate source, assets and unique evidence from regenerable data. A Git LFS pointer identifies expected content. Proving remote recovery requires verifying the actual object. Archive, verify, restore and release are distinct stages. See [`Tools/Hygiene/recovery.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tools/Hygiene/recovery.py) and [`Tools/Hygiene/lifecycle.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tools/Hygiene/lifecycle.py). Preserve the source after failures or incomplete scans.
