"""A damaged capture must retain source lines and report missing evidence."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from Tools.timeline import timeline

class TimelineTest(unittest.TestCase):
    def test_partial_capture(self):
        profile = json.loads((Path(__file__).resolve().parents[1] / "Examples/BlankBlueprint/timeline.json").read_text())
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            entries = [{"type":"sample","frame":1,"elapsed_seconds":2},
                       {"type":"sample","frame":1,"elapsed_seconds":1},
                       {"type":"sample","frame":4},
                       {"type":"command","frame":4,"line":7,"input":{"action":"screenshot"}}]
            (root / "events.jsonl").write_text("\n".join(map(json.dumps, entries))+"\ninvalid",encoding="utf-8")
            data = timeline(root, profile, "damaged-fixture")
        self.assertEqual([row["frame"] for row in data["frames"]], [1,4])
        for word in ("duplicate", "regressed", "gap", "missing image", "line 5", "no images"):
            self.assertTrue(any(word in message for message in data["warnings"]), word)
        self.assertEqual(data["images"], [])
