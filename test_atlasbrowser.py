import unittest,tempfile,zipfile,io,csv
from pathlib import Path
from PIL import Image
from atlasbrowser import collect,filtered,export,composite
from unittest.mock import patch
class AtlasTest(unittest.TestCase):
 def test_collect_export(self):
    r=dict(name='bmpfont/segafont.pac',archive='test.cpk',offset=12)
    t=dict(part='root',offset=42,width=1024,height=512,format='BC7',image=Image.new('RGBA',(1024,512)))
    events=[]
    with patch('atlasbrowser.read',return_value=b''),patch('atlasbrowser.textures',return_value=[t]):collect([r],lambda:False,lambda k,v:events.append((k,v)))
    records=[v for k,v in events if k=='item'];self.assertEqual(len(records),1)
    self.assertEqual(Image.open(io.BytesIO(records[0]['png'])).size,(768,384))
    self.assertEqual(filtered(records,'segafont',1024,{0},True),[0]);self.assertEqual(filtered(records,'',512,set(),False),[])
    with tempfile.TemporaryDirectory() as d:
      p=Path(d)/'report.zip';export(p,records,{0},[],False)
      with zipfile.ZipFile(p) as z:self.assertIsNone(z.testzip());self.assertIn('thumbnails/0000.png',z.namelist());self.assertIn('True',z.read('manifest.csv').decode())
 def test_background(self):
    im=Image.new('RGBA',(1,1));self.assertEqual(composite(im,'白').getpixel((0,0)),(255,255,255))
 def test_cancel(self):
    events=[];collect([dict(name='ui/a.pac',archive='a')],lambda:True,lambda *x:events.append(x));self.assertEqual(events,[])
