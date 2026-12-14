import unittest,tempfile,pathlib,struct
from unittest.mock import patch
from test_cpk import table,packet
from cpkpatch import build
from cpk import scan,packet as readpacket
class Growth(unittest.TestCase):
 def test_growth(self):
    with tempfile.TemporaryDirectory() as d:
        p=pathlib.Path(d)/'a.cpk';out=p.with_name('b.cpk');a=b'original';b=b'longer than original';et=packet(b'ETOC',table([('ID',6)],[0]));h=packet(b'CPK ',table([('TocOffset',6),('ContentOffset',6),('ContentSize',6),('EtocOffset',6),('Align',6)],[512,1024,2048,3072,2048]));t=packet(b'TOC ',table([('FileName',10),('DirName',10),('FileOffset',6),('FileSize',6),('ExtractSize',6)],['pad.pac','ui',512,len(a),len(a)]));raw=h.ljust(512,b'\0')+t.ljust(512,b'\0')+a.ljust(2048,b'\0')+et;p.write_bytes(raw)
        with patch('cpkpatch.unpack',return_value=[('root',b'abc')]):build(p,'ui/pad.pac',a,b,out)
        self.assertEqual(p.read_bytes(),raw);self.assertEqual(out.read_bytes()[1024:1024+len(b)],b);self.assertEqual(out.stat().st_size,len(raw)+2048)
        with out.open('rb') as f:
            hdr=next(readpacket(f,0,b'CPK '));self.assertEqual(hdr['EtocOffset'],5120);self.assertEqual(hdr['ContentSize'],4096);self.assertEqual(next(readpacket(f,5120,b'ETOC'))['ID'],0)
 def test_following_offset(self):
    from cpk import utf
    with tempfile.TemporaryDirectory() as d:
        p=pathlib.Path(d)/'a.cpk';out=p.with_name('b.cpk');a=b'original';b=b'longer than original';h=packet(b'CPK ',table([('TocOffset',6),('ContentOffset',6),('Align',6)],[512,1024,2048]));cols=[('FileName',10),('DirName',10),('FileOffset',6),('FileSize',6),('ExtractSize',6)];t=bytearray(table(cols,['pad.pac','ui',512,len(a),len(a)]));ro,st,da=struct.unpack_from('>III',t,8);ro+=8;st+=8;da+=8;row=bytearray(t[ro:st]);strings=t[st:da];struct.pack_into('>I',row,0,len(strings));struct.pack_into('>QQQ',row,8,2560,4,4);t[st:st]=row;t.extend(b'other.pac\0');struct.pack_into('>I',t,4,len(t)-8);struct.pack_into('>II',t,12,st+len(row)-8,len(t)-8);struct.pack_into('>I',t,28,2);raw=h.ljust(512,b'\0')+packet(b'TOC ',t).ljust(512,b'\0')+a.ljust(2048,b'\0')+b'keep';p.write_bytes(raw)
        with patch('cpkpatch.unpack',return_value=[('root',b'abc')]):build(p,'ui/pad.pac',a,b,out)
        rows=list(scan(out));self.assertEqual(rows[1]['offset'],5120);self.assertEqual(out.read_bytes()[5120:],b'keep');self.assertEqual(p.read_bytes(),raw)
