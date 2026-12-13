import unittest,tempfile,pathlib,zipfile
from PIL import Image
from knownui import tiles,locate,font_report
from multi import build_many
from test_cpk import table,packet
from unittest.mock import patch
class NewTests(unittest.TestCase):
 def test_tiles(self):
    t=list(tiles(Image.new('RGBA',(513,514))));self.assertEqual([(x,y,i.size) for x,y,i in t],[(0,0,(512,512)),(512,0,(1,512)),(0,512,(512,2)),(512,512,(1,2))])
 def test_locate(self):
    r={'archive':'arukas_patch.cpk','name':'ui/ui_option_zh.pac'};self.assertEqual(locate([r]),[(r,874912)])
 def test_multi(self):
    with tempfile.TemporaryDirectory() as d:
        p=pathlib.Path(d)/'a.cpk';out=p.with_name('b.cpk');a=b'original';b=b'new';h=packet(b'CPK ',table([('TocOffset',6),('ContentOffset',6)],[512,1024]));t=packet(b'TOC ',table([('FileName',10),('DirName',10),('FileOffset',6),('FileSize',6),('ExtractSize',6)],['pad.pac','ui',512,len(a),len(a)]));raw=h.ljust(512,b'\0')+t.ljust(512,b'\0')+a;p.write_bytes(raw)
        with patch('cpkpatch.unpack',return_value=[('root',b'abc')]):
            build_many(p,[('ui/pad.pac',a,b)],out);self.assertEqual(out.read_bytes()[1024:],b'new'+bytes(5));self.assertEqual(p.read_bytes(),raw)
            with self.assertRaises(ValueError):build_many(p,[('ui/pad.pac',a,b)]*2,p.with_name('c.cpk'))
