import unittest
from PIL import Image
from tutorial035 import edit,PRESETS
class TutorialTest(unittest.TestCase):
    def test_regions(self):
        im=Image.new('RGBA',(1512,808),(100,100,100,255))
        for specs in PRESETS.values():
            out,boxes=edit(im,specs)
            self.assertEqual(out.size,im.size)
            self.assertEqual(out.getpixel((0,0)),im.getpixel((0,0)))
            for x,y,r,b in boxes:
                self.assertNotEqual(out.crop((x,y,r,b)).tobytes(),im.crop((x,y,r,b)).tobytes())
