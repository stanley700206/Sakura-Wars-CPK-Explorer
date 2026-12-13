"""Read-only CPK metadata diagnostics. No resource payload export."""
import pathlib,struct,json,zipfile
from cpk import utf,MAX
from gtoc import analyze,check
OFFSETS=('ItocOffset','GtocOffset','HtocOffset','HgtocOffset','CrcTableOffset')
FLAGS=('EnableFileCrc','EnableTocCrc','EnableCrc')
def blockers(h):
    return {k:h[k] for k in OFFSETS if h.get(k) not in (None,0,0xffffffff,0xffffffffffffffff)} | {k:h[k] for k in FLAGS if h.get(k)}
def inspect(path,target='ui/ui_bt_sol_01_zh.pac'):
    p=pathlib.Path(path); total=p.stat().st_size; report={'archive':p.name,'size':total,'target':target,'sections':{},'errors':[]}
    def read(f,off):
        if not isinstance(off,int) or not 0<=off<=total-16:raise ValueError('offset out of bounds')
        f.seek(off); h=f.read(16); n=struct.unpack_from('<Q',h,8)[0]
        if not 32<=n<=min(MAX,total-off-16):raise ValueError(f'unsupported packet length {n}')
        b=f.read(n); return h,b
    def section(f,key,off):
        s={'offset':off};report['sections'][key]=s
        try:
            h,b=read(f,off);s.update(magic=h[:4].decode('ascii','replace'),packet_size=len(b),encrypted=b[:4]!=b'@UTF')
            rows=utf(b); first=next(rows,None);s['first_row']=first;s['columns']=list(first or {});s['row_count']=1 if first is not None else 0
            matches=[]; sums={'FileSize':0,'ExtractSize':0}
            def visit(r):
                for k in sums:
                    if isinstance(r.get(k),int):sums[k]+=r[k]
                if ((r.get('DirName') or '')+'/'+(r.get('FileName') or '')).lstrip('/')==target:matches.append(r)
            if first is not None:visit(first)
            for r in rows:s['row_count']+=1;visit(r)
            s['size_sums']=sums;s['target_rows']=matches;s['checksum_columns']=[k for k in s['columns'] if 'crc' in k.lower() or 'hash' in k.lower()]
        except Exception as e:s['error']=str(e);report['errors'].append(f'{key}: {e}')
        return s
    with p.open('rb') as f:
        h=section(f,'Header',0).get('first_row') or {};report['header']=h;report['blocking_fields']=blockers(h)
        for k in ('TocOffset',)+OFFSETS:
            off=h.get(k)
            if off not in (None,0,0xffffffff,0xffffffffffffffff):section(f,k,off)
        if h.get('GtocOffset') not in (None,0,0xffffffff,0xffffffffffffffff):
            try:
                report['gtoc_nested']=analyze(f,h['GtocOffset'])
                try:check(f,h);report['gtoc_policy']='experimental link-only schema accepted'
                except Exception as e:report['gtoc_policy']=str(e)
            except Exception as e:report['errors'].append('GTOC nested: '+str(e))
    return report
def export(report,dest):
    with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED) as z:z.writestr('cpk_structure.json',json.dumps(report,ensure_ascii=False,indent=2))
