**Cross-Platform Support** 支持 Windows x64 和 macOS Apple Silicon 的指定工作流。查看[兼容性矩阵](/Reference/COMPATIBILITY.md)与[首次运行](/QUICKSTART.md)。

在已激活的 Python 环境中从 [PyPI](https://pypi.org/project/ueagentdevkit/) 安装。

```sh
python -m pip install -U ueagentdevkit
```

手工下载后，Windows 用 `Get-FileHash -Algorithm SHA256 FILE`，macOS 用 `shasum -a 256 FILE`，与同一 GitHub Release 的 `SHA256SUMS` 对照。
