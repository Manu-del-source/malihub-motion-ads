#!/usr/bin/env python3
"""Regression tests for continuous retiming and overlap accounting."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from timeline_editor import plan, run

class TimelineTests(unittest.TestCase):
    def test_ramp_and_export(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source.mp4"
            run("-f", "lavfi", "-i", "testsrc2=s=320x568:r=60:d=3",
                "-c:v", "libx264", "-preset", "ultrafast", source)
            path = str(source)
            job = {"clips": [
                {"path": path, "out": 2, "speed_ramp": [.5, 2], "motion_blur": 2},
                {"path": path, "in": .5, "out": 2.5, "speed": 2,
                 "transition": "diagtl", "fade": .2},
                {"path": path, "out": 1, "speed": .5},
            ]}
            clips, frames = plan(job)
            self.assertEqual(frames, 159)
            self.assertEqual([c["timeline_start_frame"] for c in clips], [0, 69, 99])
            for options in ({"speed_ramp": [0,2]}, {"speed_ramp": [1]},
                            {"speed_ramp": [1,2], "speed": 1}, {"motion_blur": 4}):
                with self.assertRaises(ValueError):
                    plan({"clips":[{"path":path, **options}]})
            config = root / "job.json"
            config.write_text(json.dumps(job))
            out = root / "output"
            subprocess.run([sys.executable, str(Path(__file__).resolve().parents[1] / "scripts/timeline_editor.py"),
                            str(config), "--out-dir", str(out), "--preview"], check=True)
            info = json.loads(subprocess.check_output(["ffprobe","-v","error",
                "-select_streams","v:0","-show_entries","stream=nb_frames,avg_frame_rate",
                "-of","json",str(out/"video.mp4")],text=True))["streams"][0]
            self.assertEqual(int(info["nb_frames"]), frames)
            self.assertEqual(info["avg_frame_rate"],"30/1")

if __name__ == "__main__":
    unittest.main()
