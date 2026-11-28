"""Project-relative JSON defaults for the existing doctor and run commands."""

from pathlib import Path

from Tools.environment import read_json


def apply_project_defaults(args, test_host):
    if args.profile:
        profile = args.profile.resolve(strict=True)
        data = read_json(profile)
        if not isinstance(data, dict) or set(data) - {"project", "engine", "automation"}:
            raise ValueError("Profile accepts project, engine and automation")
        automation = data.get("automation", {})
        if not isinstance(automation, dict) or set(automation) - {"target", "test"}:
            raise ValueError("Profile automation accepts target and test")
        for values in (data, automation):
            for key, value in values.items():
                if key != "automation" and (not isinstance(value, str) or not value.strip()):
                    raise ValueError(f"Profile {key} must be a nonempty string")
        if "project" not in data:
            raise ValueError("Profile must name a .uproject")
        for name in ("project", "engine"):
            if name in data and getattr(args, name) is None:
                setattr(args, name, profile.parent / Path(data[name]))
        if args.action == "run":
            args.target = args.target or automation.get("target")
            args.test = args.test or automation.get("test")
    if args.project is None:
        if not test_host.is_file():
            raise ValueError("Supply --project or --profile")
        args.project = test_host
    if args.action == "run" and not args.test:
        if args.project.resolve() != test_host:
            raise ValueError("Supply --test or set automation.test in the profile")
        args.test = "DevKit.Observation.ActorLocation"
