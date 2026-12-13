import unittest,struct
from unittest.mock import patch
from fontprobe import inspect,private
class FontProbeTest(unittest.TestCase):
 def test_private(self):
  self.assertTrue(private(0xe000));self.assertTrue(private(0x100000));self.assertFalse(private(0x41))
 def test_bitmap(self):
  b=bytearray(252);b[:4]=b'TNFB';struct.pack_into('<H',b,62,2);struct.pack_into('<QQ',b,72,248,252);struct.pack_into('<HH',b,248,32,0xe000)
  with patch('fontprobe.unpack',return_value=[('root',bytes(b))]):
   _,_,_,fonts=inspect(b);self.assertEqual(fonts[0]['codes'],(32,0xe000))
 def test_invalid(self):
  with patch('fontprobe.unpack',return_value=[('root',b'TNFB BINA210L KFCS1000')]):
   _,_,f,b=inspect(b'');self.assertEqual((f,b),([],[]))
