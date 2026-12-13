import unittest
from PIL import Image
from globalui import candidates,marker
class GlobalTests(unittest.TestCase):
 def test_duplicates(self):
  rows=[dict(name='bmpfont/segafont.pac',archive=a) for a in ('a','b')]+[dict(name='other.pac',archive='a')]
  self.assertEqual(len(candidates(rows)),2)
 def test_marker(self):
  im=Image.new('RGBA',(20,20));out=marker(im,(4,4,12,12));self.assertEqual(out.getpixel((0,0)),im.getpixel((0,0)));self.assertNotEqual(out.getpixel((5,6)),im.getpixel((5,6)))
 def test_bounds(self):
  with self.assertRaises(ValueError):marker(Image.new('RGBA',(10,10)),(0,0,11,10))
