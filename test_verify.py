import unittest
from unittest.mock import patch
from verify import verify
from xbox import xbox_atlas
from PIL import Image
import struct
class VerifyTest(unittest.TestCase):
 def test_verify(self):
    root=bytearray(64);struct.pack_into('<QQ',root,48,0,0)
    t=dict(part='split000',offset=2,data=b'headold',header=4)
    a={'root':bytes(root),'split000':b'xxheadoldzz'}
    b=dict(a,split000=b'xxheadnewzz')
    with patch('verify.unpack',side_effect=[a.items(),b.items()]): self.assertIn('驗證通過',verify(b'a',b'b',t,b'headnew'))
    b['split000']=b'xxheadnewzy'
    with patch('verify.unpack',side_effect=[a.items(),b.items()]): self.assertRaises(ValueError,verify,b'a',b'b',t,b'headnew')
 def test_atlas(self):
    im=Image.new('RGBA',(256,128));t=dict(part='split000',offset=4211856,width=256,height=128,format='BC7',image=im)
    out=xbox_atlas(t);self.assertEqual(out.size,im.size);self.assertEqual(out.getpixel((255,127)),(0,0,0,0));self.assertIsNone(im.getbbox())
