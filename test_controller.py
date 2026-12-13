import unittest
from PIL import Image
from controller import controller_atlas
from commonprobe import signatures
class TestController(unittest.TestCase):
 def test_preset(self):
    im=Image.new('RGBA',(1232,340),(1,2,3,4));t=dict(part='split000',offset=874912,width=1232,height=340,format='DXT5',image=im)
    out=controller_atlas(t);self.assertEqual(out.size,im.size);self.assertEqual(out.getpixel((1200,200)),im.getpixel((1200,200)));self.assertNotEqual(out.getpixel((879,230)),im.getpixel((879,230)));self.assertEqual(im.getpixel((879,230)),(1,2,3,4))
 def test_wrong_target(self):
    with self.assertRaises(ValueError):controller_atlas(dict(part='root',offset=0,width=1,height=1,format='DXT5'))
 def test_signatures(self):
    self.assertIn(('42494e41',2),list(signatures(b'xxBINAxxDDS ')))
