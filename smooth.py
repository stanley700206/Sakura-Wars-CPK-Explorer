"""BC7 mode 5: independent alpha and RGB indices."""
from PIL import Image

def encode(im):
    im=im.convert('RGBA'); p=im.load(); out=bytearray(); weights=(0,21,43,64)
    for y in range(0,im.height,4):
      for x in range(0,im.width,4):
        px=[p[min(x+i,im.width-1),min(y+j,im.height-1)] for j in range(4) for i in range(4)]
        visible=[c for c in px if c[3]>8] or [(23,27,34,0)]
        a,b=max(((a,b) for a in visible for b in visible),key=lambda q:sum((u-v)**2 for u,v in zip(q[0][:3],q[1][:3])))
        a,b=[tuple(round(v*127/255) for v in c[:3]) for c in (a,b)]
        def expand(v):return (v<<1)|(v>>6)
        pal=[tuple(((64-w)*expand(u)+w*expand(v)+32)//64 for u,v in zip(a,b)) for w in weights]
        ix=[min(range(4),key=lambda k:sum((u-v)**2 for u,v in zip(c[:3],pal[k]))) if c[3]>8 else 0 for c in px]
        lo,hi=min(c[3] for c in px),max(c[3] for c in px); ap=[((64-w)*lo+w*hi+32)//64 for w in weights]; ai=[min(range(4),key=lambda k:abs(c[3]-ap[k])) for c in px]
        if ix[0]>=2:a,b=b,a;ix=[3-i for i in ix]
        if ai[0]>=2:lo,hi=hi,lo;ai=[3-i for i in ai]
        bits=32; pos=8
        def put(v,n):
            nonlocal bits,pos
            bits|=v<<pos;pos+=n
        for u,v in zip(a,b):put(u,7);put(v,7)
        put(lo,8);put(hi,8)
        for ids in (ix,ai):
            for i,v in enumerate(ids):put(v,1 if i==0 else 2)
        assert pos==128;out.extend(bits.to_bytes(16,'little'))
    return bytes(out)
