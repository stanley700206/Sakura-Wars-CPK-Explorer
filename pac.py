"""Read-only PACx402L texture discovery, validated on Sakura Wars split archives."""
import struct,re,io
from PIL import Image
MAX=256*1024*1024

def u(b,p):return struct.unpack_from('<I',b,p)[0]
def q(b,p):return struct.unpack_from('<Q',b,p)[0]
def block(b,n):
    if not 0<n<=MAX:raise ValueError('Invalid LZ4 output size')
    try:
        import lz4.block
        out=lz4.block.decompress(b,uncompressed_size=n)
    except ImportError:
        import ctypes,ctypes.util
        f=ctypes.CDLL(ctypes.util.find_library('lz4')).LZ4_decompress_safe
        d=ctypes.create_string_buffer(n)
        if f(b,d,len(b),n)!=n:raise ValueError('LZ4 failed')
        out=d.raw
    except Exception as e:raise ValueError("LZ4 decode failed") from e
    if len(out)!=n:raise ValueError('LZ4 size mismatch')
    return out

def chunks(b,start,meta,table,count,cs,us):
    if not 0<count<=65536 or table<0 or table+8*count>len(meta) or not 0<us<=MAX or start<0 or start+cs>len(b):raise ValueError('Invalid chunk table')
    out=[]; pos=start; total=0
    for i in range(count):
        c,n=struct.unpack_from('<II',meta,table+8*i)
        if not 0<c<=cs or not 0<n<=65536 or pos+c>start+cs or total+n>us:raise ValueError('Invalid chunk bounds')
        out.append(b[pos:pos+c] if c==n else block(b[pos:pos+c],n));pos+=c;total+=n
    if pos!=start+cs or total!=us:raise ValueError('Chunk totals mismatch')
    return b''.join(out)

def inner(b):
    if b[:8]!=b'PACx402L' or u(b,12)!=len(b):raise ValueError('Invalid inner PAC')
    return b

def unpack(b):
    if len(b)>MAX or b[:8]!=b'PACx402L' or u(b,12)!=len(b):raise ValueError('Unsupported PAC header')
    off,cs,us=struct.unpack_from('<III',b,16); n=u(b,32)
    root=inner(chunks(b,off,b,36,n,cs,us)); yield 'root',root
    dep=48+u(root,16); ds=u(root,20)
    if not ds:return
    count=q(root,dep); entries=q(root,dep+8)
    if count>1024 or entries+32*count>len(root):raise ValueError('Invalid dependency list')
    for i in range(count):
        p=entries+32*i; name,cs,us,start,n,table=struct.unpack_from('<QIIIIQ',root,p)
        yield f'split{i:03}',inner(chunks(b,start,root,table,n,cs,us))

def textures(b):
    for part,data in unpack(b):
        for m in re.finditer(b'DDS ',data):
            p=m.start()
            if p+128>len(data) or u(data,p+4)!=124 or u(data,p+76)!=32:continue
            h,w=u(data,p+12),u(data,p+16); mip=max(1,u(data,p+28)); fmt=data[p+84:p+88]
            header=128
            if fmt==b'DX10':
                if p+148>len(data):continue
                dx,dim,misc,arr,alpha=struct.unpack_from('<5I',data,p+128)
                if dx not in (98,99) or dim!=3 or arr!=1 or misc&4:continue
                fmt=b'BC7';header=148
            if fmt not in (b'DXT1',b'DXT3',b'DXT5',b'BC7') or not 0<w<=16384 or not 0<h<=16384 or mip>16:continue
            size=header+sum(max(1,(max(1,w>>i)+3)//4)*max(1,(max(1,h>>i)+3)//4)*(8 if fmt==b'DXT1' else 16) for i in range(mip))
            if p+size>len(data):continue
            raw=data[p:p+size]; im=Image.open(io.BytesIO(raw));im.load()
            yield dict(part=part,offset=p,width=w,height=h,format=fmt.decode(),header=header,mips=mip,data=raw,image=im.convert('RGBA'))
