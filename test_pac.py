import unittest,struct,io
from PIL import Image
from pac import block,chunks,unpack,textures
class PacTest(unittest.TestCase):
 def test_lz4(self):self.assertEqual(block(b'\x50hello',5),b'hello')
 def test_bounds(self):
  with self.assertRaises(ValueError):chunks(b'a',0,struct.pack('<II',1,2),0,1,1,2)
 def test_texture(self):
  d=bytearray(136);d[:4]=b'DDS ';struct.pack_into('<7I',d,4,124,0x81007,4,4,8,0,1);struct.pack_into('<II4s',d,76,32,4,b'DXT1');struct.pack_into('<I',d,108,4096)
  root=bytearray(48)+d;root[:8]=b'PACx402L';struct.pack_into('<I',root,12,len(root));outer=bytearray(48)+root;outer[:8]=b'PACx402L';struct.pack_into('<IIII',outer,12,len(outer),48,len(root),len(root));struct.pack_into('<III',outer,32,1,len(root),len(root));self.assertEqual(len(list(textures(outer))),1)
