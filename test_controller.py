import unittest
from PIL import Image
from controller import controller_atlas
from commonprobe import signatures
class TestController(unittest.TestCase):
 def test_preset(self):
    im=Image.new('RGBA',(1232,340),(1,2,3,4));t=dict(part='split000',offset=874912,width=1232,height=340,format='DXT5',image=im)
    out=controller_atlas(t);self.assertEqual(out.size,im.size);self.assertEqual(out.getpixel((1200,200)),(0,0,0,0));self.assertNotEqual(out.getpixel((879,230)),im.getpixel((879,230)));self.assertEqual(im.getpixel((879,230)),(1,2,3,4))
 def test_wrong_target(self):
    with self.assertRaises(ValueError):controller_atlas(dict(part='root',offset=0,width=1,height=1,format='DXT5'))
 def test_signatures(self):
    self.assertIn(('42494e41',2),list(signatures(b'xxBINAxxDDS ')))
 def test_transparent_padding(self):
    from modtools import pad_bc3_transparent
    im=Image.new('RGBA',(4,4));im.putpixel((1,1),(160,150,120,255))
    out=pad_bc3_transparent(im);self.assertEqual(out.getpixel((0,0)),(160,150,120,0));self.assertEqual(out.getchannel('A').tobytes(),im.getchannel('A').tobytes())
