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

def check(f,h,entries=None):
    return validate(analyze(f,h['GtocOffset']),h,entries)

def validate(result,h,entries=None):
    # No assumption about unknown size/offset/checksum fields. Experimental
    # acceptance only for link/name/attribute schemas without such fields.
    allowed={'id','gid','fid','groupid','fileid','attrid','gname','fname','name','child','next','parent','file','group','attr','link','grouplink','filelink','glink','flink','attrlink','type','flag','flags','index','groupindex','fileindex','attrindex','gindex','findex','aindex'}
    for key,v in result.items():
        if v['count']!=v['declared_count']:raise ValueError('GTOC count mismatch '+key)
        extra={'Fdata':{'sortflink'},'AttrData':{'aname','align','files','filesize'}}.get(key,set())
        unknown=[c for c in v['columns'] if c.lower() not in allowed|extra]
        if unknown:raise ValueError('GTOC 未確認欄位 '+key+': '+', '.join(unknown)+'；請匯出深度分析 ZIP')
        if any(isinstance(x,(tuple,list)) for row in v['rows'] for x in row.values()):raise ValueError('GTOC nested data not supported')
    frows=result['Fdata']['rows']; attrs=result['AttrData']['rows']; groups=result['Gdata']['rows']
    if any('SortFlink' in r for r in frows):
        if set(result['Fdata']['columns'])!={'Aindex','Next','Child','SortFlink'} or set(result['Gdata']['columns'])!={'Gname','Next','Child'} or set(result['AttrData']['columns'])!={'Aname','Align','Files','FileSize'}:raise ValueError('GTOC schema mismatch')
        n=len(frows); ids=set(range(n-1))
        if n<2 or h.get('Files')!=n-1 or h.get('Groups')!=1 or h.get('Attrs')!=1 or len(groups)!=2 or len(attrs)!=1:raise ValueError('GTOC counts unsupported')
        if groups!=[{'Gname':'','Next':0,'Child':-1},{'Gname':'(none)','Next':0,'Child':0}]:raise ValueError('GTOC group links unsupported')
        if frows[0]['Child']!=-1 or frows[0]['Next']!=-1 or frows[0]['SortFlink']!=n-1:raise ValueError('GTOC sentinel mismatch')
        if {r['Child'] for r in frows[1:]}!=ids or {r['SortFlink'] for r in frows[1:]}!=set(range(1,n)):raise ValueError('GTOC index permutation mismatch')
        if any(r['Aindex']!=0 or r['Next']!=(i+1 if i<n-1 else 0) for i,r in enumerate(frows) if i):raise ValueError('GTOC file links mismatch')
        if frows[0]['Aindex']!=0:raise ValueError('GTOC sentinel attribute mismatch')
        if entries is not None and (len(entries)!=n-1 or {r.get('ID') for r in entries}!=ids):raise ValueError('GTOC/TOC ID mismatch')
    for r in attrs:
        if any(k in r for k in ('Aname','Align','Files','FileSize')):
            if r.get('Aname')!='' or r.get('Align')!=h.get('Align') or r.get('Align')!=2048 or r.get('Files')!=0 or r.get('FileSize')!=0:raise ValueError('GTOC attribute values unsupported')
    return result
