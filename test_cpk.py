import unittest,struct,tempfile,pathlib
from cpk import utf,scan,extract

def table(cols,values):
    strings=b''; offsets={}
    def s(v):
        nonlocal strings
        if v not in offsets: offsets[v]=len(strings);strings+=v.encode()+b'\0'
        return offsets[v]
    schema=b''; row=b''
    for (name,t),v in zip(cols,values):
        schema+=bytes([0x50|t])+struct.pack('>I',s(name));row+=struct.pack('>I' if t==10 else '>Q',s(v) if t==10 else v)
    ro=32+len(schema);st=ro+len(row);end=st+len(strings)
    return b'@UTF'+struct.pack('>IIIIIHHI',end-8,ro-8,st-8,end-8,0,len(cols),len(row),1)+schema+row+strings

def packet(m,b):return m+b'\0'*4+struct.pack('<Q',len(b))+b
class Test(unittest.TestCase):
 def test_scan(self):
    with tempfile.TemporaryDirectory() as d:
        p=pathlib.Path(d)/'a.cpk'; h=packet(b'CPK ',table([('TocOffset',6),('ContentOffset',6)],[512,1024]));t=packet(b'TOC ',table([('FileName',10),('DirName',10),('FileOffset',6),('FileSize',6),('ExtractSize',6)],['pad.dds','ui',512,4,4]));p.write_bytes(h.ljust(512,b'\0')+t.ljust(512,b'\0')+b'DDS ');r=list(scan(p))[0];self.assertEqual(r['name'],'ui/pad.dds');out=pathlib.Path(d)/'out';extract(r,out);self.assertEqual(out.read_bytes(),b'DDS ')
 def test_encrypted(self):
    b=table([('FileName',10)],['pad']);m=0x655f;a=bytearray(b)
    for i in range(len(a)):a[i]^=m&255;m=(m*0x4115)&0xffffffff
    self.assertEqual(next(utf(a))['FileName'],'pad')
 def test_invalid(self):
    with self.assertRaises(ValueError):list(utf(b'bad'))
if __name__=='__main__':unittest.main()
