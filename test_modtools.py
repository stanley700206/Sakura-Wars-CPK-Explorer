import unittest,io,tempfile
from pathlib import Path
from PIL import Image
from modtools import preferred,encode_png
class ModTest(unittest.TestCase):
 def test_priority(self):
    a={'name':'ui/a.pac','archive':'arukas_0.cpk'};b=dict(a,archive='arukas_patch.cpk');self.assertEqual(preferred([b,a]),[b])
 def test_encode(self):
    for fmt in ('DXT1','DXT5'):
        im=Image.new('RGBA',(16,16),'red');buf=io.BytesIO();im.save(buf,format='DDS',pixel_format=fmt);raw=buf.getvalue()
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.png';im.save(p);out=encode_png(p,dict(width=16,height=16,format=fmt,data=raw));self.assertEqual(len(out),len(raw));self.assertEqual(out[:128],raw[:128])
 def test_dds_import(self):
    from modtools import import_dds
    im=Image.new('RGBA',(4,4),'red');s=io.BytesIO();im.save(s,format='DDS',pixel_format='DXT5');raw=s.getvalue()
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'a.dds';p.write_bytes(raw);self.assertEqual(import_dds(p,{'data':raw}),raw)
        p.write_bytes(raw[:-1]);self.assertRaises(ValueError,import_dds,p,{'data':raw})
