import io,struct,unittest
from test_cpk import table,packet
from gtoc import analyze,check

def fixture(field='ID'):
    blobs=[table([(field,6)],[1]),table([('ID',6)],[2]),table([('Attr',6)],[0])]
    names=['Glink','Flink','Attr','Gdata','Fdata','AttrData']; strings=b''; schema=b''; row=b''; offset=0
    for i,name in enumerate(names):
        schema+=bytes([0x56 if i<3 else 0x5b])+struct.pack('>I',len(strings));strings+=name.encode()+b'\0'
        if i<3:row+=struct.pack('>Q',1)
        else:
            n=len(blobs[i-3]);row+=struct.pack('>II',offset,n);offset+=n
    ro=32+len(schema);st=ro+len(row);da=st+len(strings);end=da+offset
    return packet(b'GTOC',b'@UTF'+struct.pack('>IIIIIHHI',end-8,ro-8,st-8,da-8,0,6,len(row),1)+schema+row+strings+b''.join(blobs))
class GtocTest(unittest.TestCase):
    def test_links(self):self.assertEqual(check(io.BytesIO(fixture()),{'GtocOffset':0})['Fdata']['count'],1)
    def test_unknown(self):
        with self.assertRaises(ValueError):check(io.BytesIO(fixture('FileSize')),{'GtocOffset':0})
    def test_truncated(self):
        with self.assertRaises(ValueError):analyze(io.BytesIO(fixture()[:-1]),0)

class AsiaSchemaTest(unittest.TestCase):
    def test_asia(self):
        from gtoc import validate
        def section(rows):return {'count':len(rows),'declared_count':len(rows),'columns':list(rows[0]),'rows':rows}
        g={'Gdata':section([{'Gname':'','Next':0,'Child':-1},{'Gname':'(none)','Next':0,'Child':0}]),'Fdata':section([{'Aindex':0,'Next':-1,'Child':-1,'SortFlink':2},{'Aindex':0,'Next':2,'Child':1,'SortFlink':1},{'Aindex':0,'Next':0,'Child':0,'SortFlink':2}]),'AttrData':section([{'Aname':'','Align':2048,'Files':0,'FileSize':0}])}
        h={'Files':2,'Groups':1,'Attrs':1,'Align':2048}
        validate(g,h,[{'ID':0},{'ID':1}])
        with self.assertRaises(ValueError):validate(g,h,[{'ID':0},{'ID':2}])
        g['Fdata']['rows'][1]['SortFlink']=3
        with self.assertRaises(ValueError):validate(g,h)
        g['Fdata']['rows'][1]['SortFlink']=1
        g['AttrData']['rows'][0]['FileSize']=1
        with self.assertRaises(ValueError):validate(g,h)
