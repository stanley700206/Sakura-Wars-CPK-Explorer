import unittest,tempfile
from pathlib import Path
from buttontrace import priorities,read,digest,candidates,test_atlas,report,save
class TraceTests(unittest.TestCase):
 def test_priority(self):
  self.assertEqual(priorities('cpk_priority={{name="a.cpk",priority="0x2100"}}'),{'a.cpk':8448})
 def test_read(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'a.cpk';p.write_bytes(b'123456');r=dict(archive=str(p),offset=1,size=3,raw=3,name='ui/test.pac');self.assertEqual(read(r),b'234');self.assertEqual(candidates([r]),[r]);r['raw']=4;self.assertRaises(ValueError,read,r)
 def test_atlas(self):
  im=test_atlas(dict(width=64,height=32));self.assertEqual(im.size,(64,32));self.assertGreater(len(im.getcolors()),1)
 def test_report(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'a.cpk';p.write_bytes(b'123');r=dict(archive=str(p),offset=0,size=3,raw=3,name='test.bin');v=report([r],d,'test.bin',digest(b'123'),lambda:False,lambda s:None);self.assertTrue(v['targets'][0][-1]);save(Path(d)/'out.zip',v)
