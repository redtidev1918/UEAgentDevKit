# Third-party dependencies

The core wheel depends on the MCP Python SDK and [psutil](https://github.com/giampaolo/psutil) for host and process measurements on Windows and macOS. Provider activation, native game builds, graphics capture and external diagnostics have separate requirements. [Current support matrix](docs/en/Reference/COMPATIBILITY.md)

| Distribution | Component and terms |
| --- | --- |
| Included | The Unreal Editor MCP router and transport scripts in `Tools/provider` come from public revision `1e1f19a734607fe0f5eeb81f4c8d25c849dbb55f`. Keep the adjacent MIT license. The included Unreal Association Doctor scripts also carry an adjacent MIT license. |
| Optional Python extras | `media` installs [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) (BSD-2-Clause) and [obsws-python](https://github.com/aatikturk/obsws-python) (GPL-3.0). `windows` uses pywinauto 0.6.9 (BSD-3-Clause) and Win32 dependencies. Version constraints are in [pyproject.toml](pyproject.toml). |
| Separate media installations | OBS Studio provides capture and its WebSocket server. FFprobe is found on PATH or through `FFPROBE`. FFmpeg licensing depends on build options and codecs. Check `ffmpeg -L` and `ffmpeg -buildconf` before redistribution. |
| Engine and providers | Unreal Editor, UBT, UHT, Insights and Gauntlet run under the installed Unreal Engine terms. Optional editor plugins have their own licenses. The UAP lab fetches the pinned revision in `Tools/uap_lab.py` and retains the upstream license in the lab. |
| Agent-directed native CLIs | LLVM/clangd (Apache-2.0 with LLVM exceptions), RenderDoc (MIT), PresentMon (MIT), restic (BSD-2-Clause) and Gitleaks (MIT) are separately versioned upstream tools. Selecting their workflow does not install them. |

See [editor development](docs/en/Guides/MCP.md), [diagnostics](docs/en/Guides/DIAGNOSTICS.md) and [media](docs/en/Guides/MEDIA.md) for the relevant prerequisites.
