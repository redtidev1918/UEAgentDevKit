# Third-party notices

The optional `media` extra installs [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) (BSD-2-Clause, >=0.6,<1) and [obsws-python](https://github.com/aatikturk/obsws-python) (GPL-3.0, >=1.7,<2). OBS Studio and its WebSocket server are separately installed. FFmpeg and FFprobe licensing depends on the build configuration, including GPL codecs. Inspect `ffmpeg -L` and `ffmpeg -buildconf` before redistribution. The Windows extra uses pywinauto 0.6.9 (BSD-3-Clause) and its Win32 dependencies. FFprobe is discovered via PATH or FFPROBE. The core dependency set is unchanged.

UBT, UHT, Gauntlet and Insights run under the installed Unreal Engine terms. LLVM/clangd (Apache-2.0 with LLVM exceptions), PresentMon (MIT), RenderDoc (MIT) and restic (BSD-2-Clause) are optional external workflows. The tested workstation used separate RenderDoc 1.47 and OBS Studio 33.0.3 installations. Gitleaks 8.30.1 was used for a scoped Git history scan. These programs remain optional and are versioned independently of the wheel. [Runtime diagnostics](docs/en/Guides/DIAGNOSTICS.md)

The included Unreal Association Doctor scripts are covered by the adjacent upstream MIT license. Preserve that license and its copyright notice when distributing those scripts.

Tools/provider includes the public unreal-editor-mcp router and transport scripts from commit 1e1f19a734607fe0f5eeb81f4c8d25c849dbb55f, under its adjacent MIT license. Unreal Engine and commercial editor plugins are installed separately. The MCP Python SDK retains its upstream license. The optional UAP lab fetches UnrealAgentPlayer at the revision pinned in Tools/uap_lab.py and retains its license in the lab.
