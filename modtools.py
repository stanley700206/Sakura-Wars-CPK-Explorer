"""Experimental fixed-layout PAC rebuild; no writes to source files."""
import io,struct
from PIL import Image
import lz4.block
from pac import unpack,textures,u,q,MAX

def pad_bc3_transparent(im):
    im=im.copy(); px=im.load(); w,h=im.size
    for y in range(0,h,4):
        for x in range(0,w,4):
            coords=[(i,j) for j in range(y,min(y+4,h)) for i in range(x,min(x+4,w))]
            visible=[(i,j,px[i,j]) for i,j in coords if px[i,j][3]>=32]
            if not visible: continue
            for i,j in coords:
                if px[i,j][3]==0:
                    _,_,c=min(visible,key=lambda v:(v[0]-i)**2+(v[1]-j)**2)
                    px[i,j]=(*c[:3],0)
    return im

def encode_png(path,t):
    im=Image.open(path).convert('RGBA')
    if im.size!=(t['width'],t['height']):raise ValueError('圖片尺寸不符')
    if t['format'] not in ('DXT1','DXT5'):raise ValueError('僅支援單層 DXT1 / DXT5')
    payload=[]
    for i in range(max(1,u(t['data'],28))):
        out=io.BytesIO(); level=im.resize((max(1,im.width>>i),max(1,im.height>>i)),Image.Resampling.LANCZOS)
        if (t.get('part'),t.get('offset'),t['width'],t['height'],t['format'])==('split000',874912,1232,340,'DXT5'): level=pad_bc3_transparent(level)
        level.save(out,format='DDS',pixel_format=t['format']); raw=out.getvalue()
        if raw[84:88]!=t['data'][84:88]:raise ValueError('DDS 編碼格式不符')
        payload.append(raw[128:])
    result=t['data'][:128]+b''.join(payload)
    if len(result)!=len(t['data']):raise ValueError('DDS 長度不符')
    return result

def import_dds(path,t):
    from pathlib import Path
    p=Path(path)
    if p.stat().st_size!=len(t['data']):raise ValueError('DDS 長度不符')
    raw=p.read_bytes(); h=t.get('header',128)
    if raw[:h]!=t['data'][:h]:raise ValueError('DDS 標頭須與原始檔完全一致')
    im=Image.open(io.BytesIO(raw));im.load()
    return raw

def rebuild(b,t,dds):
    if len(dds)!=len(t['data']) or dds[:t.get('header',128)]!=t['data'][:t.get('header',128)]:raise ValueError('DDS 標頭或長度不符')
    parts=dict(unpack(b)); name=t['part']; p=t['offset']; old=parts[name]
    if old[p:p+len(dds)]!=t['data']:raise ValueError('來源不符')
    if name=='root':raise ValueError('暫不支援 root 貼圖修改')
    parts[name]=old[:p]+dds+old[p+len(dds):]
    root=bytearray(parts['root']); dep=48+u(root,16); count=q(root,dep); entries=q(root,dep+8)
    def pack(data):
        chunks=[]; table=[]
        for i in range(0,len(data),65536):
            raw=data[i:i+65536]; c=lz4.block.compress(raw,store_size=False); c=c if len(c)<len(raw) else raw;chunks.append(c);table.append((len(c),len(raw)))
        return b''.join(chunks),table
    # Preserve header and original chunk table capacity; relocate split and root payloads.
    first=min([u(b,16)]+[u(root,entries+32*i+16) for i in range(count)])
    out=bytearray(b[:first]);
    def append(data):
        out.extend(b'\0'*((-len(out))%16)); pos=len(out);out.extend(data);return pos
    for i in range(count):
        e=entries+32*i; _,cs,us,start,n,table=struct.unpack_from('<QIIIIQ',root,e)
        data=parts[f'split{i:03}']; payload,tab=pack(data)
        if len(tab)!=n:raise ValueError('chunk count changed')
        pos=append(payload);struct.pack_into('<IIII',root,e+8,len(payload),len(data),pos,n)
        for j,pair in enumerate(tab):struct.pack_into('<II',root,table+8*j,*pair)
    payload,tab=pack(root)
    if len(tab)!=u(b,32):raise ValueError('root chunk count changed')
    pos=append(payload);out.extend(b'\0'*((-len(out))%16));struct.pack_into('<IIII',out,12,len(out),pos,len(payload),len(root))
    for j,pair in enumerate(tab):struct.pack_into('<II',out,36+8*j,*pair)
    result=bytes(out); expected=dict(parts);expected['root']=bytes(root)
    if dict(unpack(result))!=expected:raise ValueError('重新解包驗證失敗')
    return result

def preferred(rows):
    rank={'arukas_patch.cpk':0x2100,'arukas_0.cpk':0x1001,'arukas_1.cpk':0x1000,'arukas_2.cpk':0x1000}
    from pathlib import Path
    best={}
    for r in rows:
        k=r['name'].casefold(); v=rank.get(Path(r['archive']).name.lower(),0)
        if k not in best or v>best[k][0]:best[k]=(v,r)
    return [r for _,r in best.values()]
