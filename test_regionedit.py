import unittest
from PIL import Image
from regionedit import apply_region
class RegionTest(unittest.TestCase):
 def test_outside(self):
    im=Image.new('RGBA',(64,64),'red');out=apply_region(im,(8,8,40,40),'A');self.assertEqual(out.crop((0,0,8,64)).tobytes(),im.crop((0,0,8,64)).tobytes());self.assertNotEqual(out.tobytes(),im.tobytes())
 def test_alpha(self):
    im=Image.new('RGBA',(32,32));out=apply_region(im,(0,0,32,32),'LB');self.assertIsNone(out.getchannel('A').getbbox())
 def test_invalid(self):
    with self.assertRaises(ValueError):apply_region(Image.new('RGBA',(8,8)),(-1,0,8,8),'A')
