import unittest,tempfile,pathlib,struct
from unittest.mock import patch
from test_cpk import table,packet
from cpkpatch import build,plan
from cpk import scan
class PatchTest(unittest.TestCase):
 def test_copy(self):
    with tempfile.TemporaryDirectory() as d:
        p=pathlib.Path(d)/'a.cpk';out=p.with_name('b.cpk');a=b'original';b=b'new';h=packet(b'CPK ',table([('TocOffset',6),('ContentOffset',6)],[512,1024]));t=packet(b'TOC ',table([('FileName',10),('DirName',10),('FileOffset',6),('FileSize',6),('ExtractSize',6)],['pad.pac','ui',512,len(a),len(a)]));raw=h.ljust(512,b'\0')+t.ljust(512,b'\0')+a;p.write_bytes(raw)
        with patch('cpkpatch.unpack',return_value=[('root',b'abc')]):
            build(p,'ui/pad.pac',a,b,out)
            self.assertEqual(p.read_bytes(),raw);self.assertEqual(out.read_bytes()[1024:],b'new'+bytes(5));self.assertEqual(list(scan(out))[0]['size'],3)
            with self.assertRaises(ValueError):build(p,'ui/pad.pac',a,b,out)
            with self.assertRaises(ValueError):plan(p,'ui/pad.pac',b'wrong!!!',b)
