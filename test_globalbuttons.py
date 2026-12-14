import unittest,io,struct
from PIL import Image
from globalbuttons import bc7,art
class GlobalButtons(unittest.TestCase):
 def test_bc7(self):
  im=Image.new('RGBA',(4,4),(100,150,200,255)); raw=bc7(im);self.assertEqual(len(raw),16);self.assertEqual(raw[0]&127,64)
  h=bytearray(148);h[:4]=b'DDS ';struct.pack_into('<I',h,4,124);struct.pack_into('<II',h,12,4,4);struct.pack_into('<II',h,76,32,4);h[84:88]=b'DX10';struct.pack_into('<IIIII',h,128,98,3,0,1,0)
  px=Image.open(io.BytesIO(h+raw)).convert('RGBA').getpixel((0,0));self.assertTrue(all(abs(a-b)<=2 for a,b in zip(px,(100,150,200,255))))
 def test_art(self):
  self.assertEqual(art({'width':40,'height':40},'A').size,(40,40))
