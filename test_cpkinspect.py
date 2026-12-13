import unittest,tempfile,pathlib,zipfile,json
from test_cpk import table,packet
from cpkinspect import inspect,export,blockers
class InspectTest(unittest.TestCase):
 def test_report(self):
    with tempfile.TemporaryDirectory() as d:
        p=pathlib.Path(d)/'a.cpk';h=packet(b'CPK ',table([('TocOffset',6),('ItocOffset',6),('EnableFileCrc',6)],[512,1024,0]));t=packet(b'TOC ',table([('FileName',10),('DirName',10)],['pad.pac','ui']));i=packet(b'ITOC',table([('ID',6)],[1]));raw=h.ljust(512,b'\0')+t.ljust(512,b'\0')+i;p.write_bytes(raw)
        r=inspect(p,'ui/pad.pac');self.assertEqual(r['blocking_fields'],{'ItocOffset':1024});self.assertEqual(len(r['sections']['TocOffset']['target_rows']),1);self.assertEqual(r['sections']['ItocOffset']['first_row']['ID'],1);self.assertEqual(p.read_bytes(),raw)
        z=p.with_suffix('.zip');export(r,z)
        with zipfile.ZipFile(z) as f:self.assertEqual(json.loads(f.read('cpk_structure.json'))['blocking_fields'],r['blocking_fields'])
 def test_sentinels(self):self.assertEqual(blockers({'ItocOffset':0xffffffffffffffff,'EnableCrc':0}),{})
 def test_invalid(self):
    with tempfile.TemporaryDirectory() as d:
        p=pathlib.Path(d)/'bad.cpk';p.write_bytes(b'bad');self.assertTrue(inspect(p)['errors'])
