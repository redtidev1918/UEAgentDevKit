# Contributing

Use a branch and keep new project examples self-contained. Run `python -m pytest -q` with pytest installed. For UE behavior changes, attach the exact engine version, project fixture, test name, editor exit code and sanitized Automation result. Lifecycle and deletion changes require a regression covering the path or approval boundary they change.

Keep game input, content and assertions in the game project. Keep fixture assets minimal and redistributable. Document the supported configuration before widening the release source scope.
