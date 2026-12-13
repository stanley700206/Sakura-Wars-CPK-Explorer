"""Read-only structural probe. Offsets refer to decompressed PAC parts."""
import io,struct,re,unicodedata
from pac import unpack,u,q
from fontTools.ttLib import TTFont

def private(c):return 0xe000<=c<=0xf8ff or 0xf0000<=c<=0xffffd or 0x100000<=c<=0x10fffd

def inspect(data):
    parts=dict(unpack(data)); markers=[]; fonts=[]; bitmap=[]
    for name,b in parts.items():
        for m in re.finditer(rb'BINA210L|KFCS1000|TNFB|Res[A-Za-z0-9_]{3,48}\x00|BitmapFont\x00|DDS ',b):
            p=m.start(); tag=m.group().rstrip(b'\0').decode('ascii'); size=None
            if tag=='BINA210L' and p+16<=len(b):
                n=u(b,p+8); size=n if 16<=n<=len(b)-p else None
            markers.append(dict(part=name,offset=p,tag=tag,size=size))
        for m in re.finditer(b'KFCS1000',b):
            p=m.start()+40
            if b[p:p+4] not in (b'\0\1\0\0',b'OTTO'):continue
            try:
                n=struct.unpack_from('>H',b,p+4)[0]
                if not 1<=n<=128 or p+12+16*n>len(b):continue
                end=12+16*n
                for i in range(n):
                    off,length=struct.unpack_from('>II',b,p+12+16*i+8);end=max(end,off+length)
                if p+end>len(b):continue
                raw=b[p:p+end]; ft=TTFont(io.BytesIO(raw)); cmap=ft.getBestCmap() or {};ft.close()
                fonts.append(dict(part=name,offset=p,raw=raw,cmap=cmap))
            except Exception as e:markers.append(dict(part=name,offset=p,tag='SFNT error: '+str(e),size=None))
        for m in re.finditer(b'TNFB',b):
            p=m.start()
            if p+248>len(b):continue
            count=struct.unpack_from('<H',b,p+62)[0]; start=q(b,p+72); stop=q(b,p+80)
            # Observed TNFB layout: shared sorted UTF-16 code list; no inferred UV mapping.
            if start!=248 or stop-start!=count*2 or p+stop>len(b):continue
            codes=struct.unpack_from('<%dH'%count,b,p+start)
            if list(codes)!=sorted(set(codes)):continue
            bitmap.append(dict(part=name,offset=p,codes=codes))
    return parts,markers,fonts,bitmap
