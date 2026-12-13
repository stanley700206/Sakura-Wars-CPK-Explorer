"""Nested GTOC inspection; experimental copy-only policy."""
import struct, hashlib
from cpk import utf, MAX

def analyze(f,off):
    f.seek(off); h=f.read(16)
    if len(h)!=16 or h[:4]!=b'GTOC':raise ValueError('GTOC signature')
    n=struct.unpack_from('<Q',h,8)[0]
    if not 32<=n<=MAX:raise ValueError('GTOC length')
    b=f.read(n)
    if len(b)!=n or b[:4]!=b'@UTF':raise ValueError('GTOC truncated/encrypted')
    rows=list(utf(b)); base=struct.unpack_from('>I',b,16)[0]+8
    if len(rows)!=1:raise ValueError('GTOC row count')
    r=rows[0]; result={}; spans=[]
    for key,count in [('Gdata','Glink'),('Fdata','Flink'),('AttrData','Attr')]:
        o,s=r[key]; start=base+o
        if not base<=start<=start+s<=len(b) or s<32:raise ValueError('GTOC nested bounds '+key)
        if any(start<e and start+s>a for a,e in spans):raise ValueError('GTOC overlap')
        spans.append((start,start+s)); blob=b[start:start+s]
        if blob[:4]!=b'@UTF':raise ValueError('GTOC nested signature '+key)
        entries=list(utf(blob)); cols=list(entries[0]) if entries else []
        result[key]={'count':len(entries),'declared_count':r[count],'columns':cols,'rows':entries,'sha256':hashlib.sha256(blob).hexdigest()}
    return result

def check(f,h):
    result=analyze(f,h['GtocOffset'])
    # No assumption about unknown size/offset/checksum fields. Experimental
    # acceptance only for link/name/attribute schemas without such fields.
    allowed={'id','gid','fid','groupid','fileid','attrid','gname','fname','name','child','next','parent','file','group','attr','link','grouplink','filelink','glink','flink','attrlink','type','flag','flags','index','groupindex','fileindex','attrindex','gindex','findex','aindex'}
    for key,v in result.items():
        if v['count']!=v['declared_count']:raise ValueError('GTOC count mismatch '+key)
        unknown=[c for c in v['columns'] if c.lower() not in allowed]
        if unknown:raise ValueError('GTOC 未確認欄位 '+key+': '+', '.join(unknown)+'；請匯出深度分析 ZIP')
        if any(isinstance(x,(tuple,list)) for row in v['rows'] for x in row.values()):raise ValueError('GTOC nested data not supported')
    return result
