import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from storyboard_motion import at, compile_job, frame, tracks

class StoryboardTests(unittest.TestCase):
    def load(self,name):
        path = ROOT/"examples"/f"storyboard-{name}.json"
        return compile_job(json.loads(path.read_text()),path.parent)

    def test_different_choreography(self):
        a,sa,ea = self.load("editorial")
        b,sb,eb = self.load("electric")
        self.assertEqual(a,b)
        self.assertEqual(sum(s[1] for s in sa),120)
        self.assertEqual(sum(s[1] for s in sb),120)
        self.assertNotEqual(len(sa),len(sb))
        self.assertNotEqual(ea,eb)
        self.assertNotEqual(frame(sa[0][0],sa[0][2],.7,a).tobytes(),
                            frame(sb[0][0],sb[0][2],.7,b).tobytes())

    def test_interpolation(self):
        t=tracks({"x":0,"keyframes":{"x":[[1,1,"linear"]]}},2)
        self.assertAlmostEqual(at(t["x"],.5),.5)
        self.assertEqual(at(t["x"],1.5),1)

    def test_bad_keyframes(self):
        with self.assertRaises(ValueError):
            tracks({"keyframes":{"x":[[1,.4],[.5,.6]]}},2)

    def test_no_brand_default(self):
        with self.assertRaises(ValueError):
            compile_job({"scenes":[]},ROOT)

if __name__ == "__main__":
    unittest.main()
