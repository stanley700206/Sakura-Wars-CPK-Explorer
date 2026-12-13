import unittest
from unittest.mock import patch
from PIL import Image
from fullindex import pool, evidence, channel
class FullIndexTest(unittest.TestCase):
 def test_all_pacs(self):
    rows=[dict(name='stage/unknown.pac',archive='a'),dict(name='stage/unknown.pac',archive='b'),dict(name='x.txt')]
    self.assertEqual(pool(rows),rows[:2])
 def test_evidence(self):
    with patch('fullindex.unpack',return_value=[('root',b'SWIF\x00img_key_icon\x00')]):
        hits=list(evidence(b''));self.assertTrue(any(x[3]=='SWIF' for x in hits));self.assertTrue(any(x[3]=='img_key_icon' for x in hits))
 def test_alpha(self):
    self.assertEqual(channel(Image.new('RGBA',(1,1),(10,20,30,40)),'A').getpixel((0,0)),(40,40,40))
