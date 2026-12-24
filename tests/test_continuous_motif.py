import sys
import unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from storyboard_motion import compile_layers, path_at, composite_layers, motion_frame

class ContinuityTest(unittest.TestCase):
    def test_cubic_path_and_endpoint(self):
        path=[{"end":1,"points":[[0,0],[0,1],[1,1],[1,0]],"ease":"linear"},
              {"end":2,"points":[[1,0],[1,0],[0,0],[0,0]],"ease":"linear"}]
        self.assertEqual(path_at(path,.5),(.5,.75))
        self.assertEqual(path_at(path,1),(1,0))
        self.assertEqual(path_at(path,3),(0,0))
    def test_path_discontinuity_rejected(self):
        layer={"type":"ellipse","width":.1,"height":.1,"color":"red","path":[
            {"end":1,"points":[[0,0],[0,0],[0,0],[0,0]]},
            {"end":2,"points":[[1,1],[1,1],[1,1],[1,1]]}]}
        with self.assertRaises(ValueError):
            compile_layers([layer],(100,100),Path("."),2)
    def test_global_time_and_reveal(self):
        layer={"type":"rect","width":.2,"height":.2,"color":"red","x":.2,"y":.5,
               "keyframes":{"x":[[2,.8,"linear"]],"reveal":[[0,0],[.5,1]]}}
        layers=compile_layers([layer],(100,100),Path("."),2)
        a=composite_layers(Image.new("RGBA",(100,100),"black"),layers,0,(100,100))
        b=composite_layers(Image.new("RGBA",(100,100),"black"),layers,1,(100,100))
        self.assertEqual(a.getpixel((20,50))[:3],(0,0,0))
        self.assertEqual(b.getpixel((50,50))[:3],(255,0,0))
    def test_motion_blur(self):
        layer={"type":"rect","width":.1,"height":.1,"color":"white","x":.1,"y":.5,
               "keyframes":{"x":[[.1,.9,"linear"]]}}
        layers=compile_layers([layer],(100,100),Path("."),1)
        a=motion_frame("black",layers,.05,(100,100),[],.05,1)
        b=motion_frame("black",layers,.05,(100,100),[],.05,5,1)
        self.assertNotEqual(a.tobytes(),b.tobytes())
if __name__=="__main__": unittest.main()
