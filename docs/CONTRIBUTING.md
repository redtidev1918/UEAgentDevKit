# 参与贡献

参阅仓库根目录的[贡献说明](https://github.com/redtidev1918/UEAgentDevKit/blob/main/CONTRIBUTING.md)、[安全政策](https://github.com/redtidev1918/UEAgentDevKit/blob/main/SECURITY.md)和 [MIT 许可证](https://github.com/redtidev1918/UEAgentDevKit/blob/main/LICENSE)。

## 开发与测试

- 在源码目录使用 `uv sync --locked` 建立独立环境，执行 `uv run pytest -q` 运行回归测试。
- 行为改动需同步更新回归测试、README、Skills 与中英双语文档站。

## 文档与 CLI 参考

- 每个中文站内页面需保持对应的英文版本（`docs/en/`）。
- 修改页名或侧栏后，使用 [docsite](https://github.com/redtidev1918/docsite) 运行 `update`、`check`、`navcheck` 和 `build`。
- 新增或修改 CLI 参数后，重新生成 CLI 帮助参考文档。
