"""Read-only full PAC inventory and heuristic non-DDS evidence."""
import re
from pac import unpack
from buttontrace import key
SIG=re.compile(rb'SWIF|FNT\x00|BFNT|GNF\x00|\x89PNG\r\n\x1a\n|KTX 11|KTX 20')
WORDS=re.compile(rb'(?:button|gamepad|controller|glyph|prompt|key_icon|triangle|circle|cross|square|swif)',re.I)
def pool(rows):
    return [r for r in rows if key(r).endswith('.pac')]
def evidence(raw,stop=lambda:False):
    for part,data in unpack(raw):
        for pattern,kind in ((SIG,'signature'),(WORDS,'name candidate')):
            for i,m in enumerate(pattern.finditer(data)):
                if stop():return
                if i>=2000:
                    yield part,m.start(),'limit','additional matches omitted';break
                if kind=='name candidate':
                    a=m.start(); b=m.end(); allowed=b'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_./-'
                    while a>max(0,m.start()-60) and data[a-1] in allowed:a-=1
                    while b<min(len(data),m.end()+60) and data[b] in allowed:b+=1
                    if b>=len(data) or data[b]!=0:continue
                    yield part,a,kind,data[a:b].decode('ascii')
                else:yield part,m.start(),kind,m.group().rstrip(b'\0').decode('ascii','backslashreplace')
def channel(im,mode):
    im=im.convert('RGBA')
    if mode in ('R','G','B','A'):return im.getchannel(mode).convert('RGB')
    if mode=='RGB':return im.convert('RGB')
    return im
