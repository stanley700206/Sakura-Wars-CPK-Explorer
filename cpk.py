import struct, pathlib
MAX=128*1024*1024

def utf(b):
    if b[:4]!=b'@UTF':
        m=0x655f; a=bytearray(b)
        for i in range(len(a)):
            a[i]^=m&255; m=(m*0x4115)&0xffffffff
        b=bytes(a)
    if b[:4]!=b'@UTF': raise ValueError('Invalid @UTF signature')
    size,rows,strings,data,name,ncols,width,count=struct.unpack_from('>IIIIIHHI',b,4)
    rows+=8; strings+=8; data+=8
    if size+8>len(b) or not 32<=rows<=strings<=data<=len(b) or rows+width*count>strings or count>2000000: raise ValueError('Invalid UTF bounds')
    def string(o):
        p=strings+o
        if not strings<=p<data: raise ValueError('Invalid string offset')
        e=b.find(b'\0',p,data)
        if e<0: raise ValueError('Unterminated string')
        return b[p:e].decode('utf-8','replace')
    def val(t,p):
        fmt={0:'B',1:'b',2:'H',3:'h',4:'I',5:'i',6:'Q',7:'q',8:'f',9:'d',10:'I',11:'II'}.get(t)
        if fmt is None: raise ValueError(f'Unknown UTF type {t}')
        v=struct.unpack_from('>'+fmt,b,p); p+=struct.calcsize('>'+fmt)
        return (string(v[0]) if t==10 else tuple(v) if t==11 else v[0]),p
    cols=[]; p=32
    for _ in range(ncols):
        flag=b[p]; p+=1; k=string(struct.unpack_from('>I',b,p)[0]); p+=4
        storage=flag&240; t=flag&15; v=None
        if storage==0x30: v,p=val(t,p)
        elif storage==0x10: v='' if t==10 else 0
        elif storage not in (0,0x50): raise ValueError('Unknown UTF storage')
        cols.append((k,storage,t,v))
    if p>rows: raise ValueError('Column overflow')
    for i in range(count):
        p=rows+i*width; r={}
        for k,s,t,v in cols:
            if s==0x50: v,p=val(t,p)
            r[k]=v
        if p>rows+(i+1)*width: raise ValueError('Row overflow')
        yield r

def packet(f,offset,magic):
    f.seek(offset); h=f.read(16)
    if len(h)!=16 or h[:4]!=magic: raise ValueError(f'Missing {magic!r} at {offset}')
    n=struct.unpack_from('<Q',h,8)[0]
    if not 32<=n<=MAX: raise ValueError(f'Unsupported table size {n}')
    b=f.read(n)
    if len(b)!=n: raise ValueError('Truncated table')
    return utf(b)

def scan(path):
    path=pathlib.Path(path); total=path.stat().st_size
    with path.open('rb') as f:
        h=next(packet(f,0,b'CPK ')); toc=h.get('TocOffset'); content=h.get('ContentOffset')
        if not isinstance(toc,int) or not isinstance(content,int) or not 0<toc<total or not 0<content<total: raise ValueError('No supported named TOC (ITOC-only not supported)')
        base=min(toc,content)
        for r in packet(f,toc,b'TOC '):
            name=r.get('FileName'); directory=r.get('DirName') or ''
            if not name: continue
            off=base+r['FileOffset']; size=r['FileSize']; raw=r.get('ExtractSize') or size
            if min(off,size,raw)<0 or off+size>total: raise ValueError(f'Invalid entry bounds: {name}')
            yield dict(archive=str(path),name=(directory+'/'+name).lstrip('/'),offset=off,size=size,raw=raw)

def extract(r,dest):
    # No archive-controlled destination paths. Compressed entries are saved as raw payload.
    with open(r['archive'],'rb') as f, open(dest,'xb') as out:
        f.seek(r['offset']); left=r['size']
        while left:
            b=f.read(min(left,1024*1024))
            if not b: raise IOError('Truncated payload')
            out.write(b); left-=len(b)
