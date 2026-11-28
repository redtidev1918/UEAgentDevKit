"""A real isolated Codex CLI entry owned by the developer must survive a collision."""
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Tools"))
from connect_editor import register_codex


@unittest.skipUnless(os.name == "nt" and shutil.which("codex"), "Windows Codex CLI needed")
class RegistrationTest(unittest.TestCase):
    def test_foreign_config_preserved(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, {"CODEX_HOME":temp, "LOCALAPPDATA":temp}):
            project = str(Path(temp) / "Fixture.uproject")
            digest = sha256((os.path.normcase(project) + "|monolith").encode()).hexdigest()[:12]
            name = "ue-devkit-" + digest
            cli = shutil.which("codex")
            subprocess.run([cli, "mcp","add",name,"--url","http://127.0.0.1:49155/mcp"],check=True,capture_output=True)
            before = (Path(temp) / "config.toml").read_bytes()
            with self.assertRaisesRegex(ValueError, "preserved"):
                register_codex(dict(project=project, provider="monolith", endpoint="http://127.0.0.1:49156/mcp",
                                    identity={"verified":True}, stages=[dict(stage="service",auth_scheme=None)]))
            self.assertEqual(before, (Path(temp) / "config.toml").read_bytes())
