"""Copy-only multi-resource patch, reusing existing conservative checks."""
import pathlib, os, shutil, hashlib, tempfile
from cpkpatch import plan, table_edit, build
from cpk import scan,packet

def build_many(source,jobs,dest,progress=lambda x:None):
    source=pathlib.Path(source).resolve(); dest=pathlib.Path(dest).resolve(); jobs=list(jobs)
    if not jobs or len({j[0] for j in jobs})!=len(jobs):raise ValueError('資源清單空白或重複')
    if source==dest or dest.exists():raise ValueError('輸出須為新檔')
    before=source.stat(); total=before.st_size
    plans=[plan(source,*j) for j in jobs]
    if any(p[3] for p in plans):
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            current=source
            for i,(name,a,b) in enumerate(jobs):
                nxt=pathlib.Path(tmp)/f"stage{i}.cpk"
                build(current,name,a,b,nxt,lambda x:progress((i+x)/len(jobs)))
                if current!=source:current.unlink()
                current=nxt
            if dest.exists():raise ValueError("輸出已存在")
            os.rename(current,dest)
        return f"驗證通過：{dest}；尚未驗證遊戲載入"
    # Merge byte-level differences from individual validated TOC edits; header is recomputed jointly.
    changes={}; spans=[]
    with source.open('rb') as f:
        h=next(packet(f,0,b'CPK ')); toc=h['TocOffset']; entries=list(packet(f,toc,b'TOC '))
        for (name,a,b),(r,edits,rows,shift) in zip(jobs,plans):
            for off,data in edits:
                if off==16:continue
                f.seek(off); old=f.read(len(data))
                for i,(x,y) in enumerate(zip(old,data)):
                    if x!=y:
                        if off+i in changes and changes[off+i]!=y:raise ValueError('索引修改衝突')
                        changes[off+i]=y
            spans.append((r['offset'],b+bytes(len(a)-len(b))))
        delta=sum(len(b)-len(a) for _,a,b in jobs); hc={}
        for k,field in [('EnabledPackedSize','FileSize'),('EnabledDataSize','ExtractSize')]:
            v=h.get(k); s=sum(e[field] for e in entries)
            if v not in (None,0,0xffffffffffffffff):
                if v==s:hc[k]=v+delta
                elif v==2*s:hc[k]=v+2*delta
                else:raise ValueError('Header 容量不符')
        if hc:spans.append(table_edit(f,0,b'CPK ',0,hc))
    for p,v in sorted(changes.items()):
        if spans and spans[-1][0]+len(spans[-1][1])==p:spans[-1]=(spans[-1][0],spans[-1][1]+bytes([v]))
        else:spans.append((p,bytes([v])))
    spans.sort(); end=0
    for p,b in spans:
        if p<end or p+len(b)>total:raise ValueError('修改範圍重疊或越界')
        end=p+len(b)
    if shutil.disk_usage(dest.parent).free<total:raise ValueError('磁碟空間不足')
    created=False
    try:
        with source.open('rb') as f,dest.open('xb') as g:
            created=True; pos=0
            for p,b in spans+[(total,b'')]:
                while pos<p:
                    n=min(p-pos,8*1024*1024); raw=f.read(n)
                    if len(raw)!=n:raise ValueError('來源截斷')
                    g.write(raw);pos+=n;progress(pos/total)
                g.write(b);f.seek(len(b),1);pos+=len(b)
            g.flush();os.fsync(g.fileno())
        sizes={n:len(b) for n,a,b in jobs}; expected=[dict(r,archive=str(dest),**({'size':sizes[r['name']],'raw':sizes[r['name']]} if r['name'] in sizes else {})) for r in plans[0][2]]
        if list(scan(dest))!=expected:raise ValueError('索引驗證失敗')
        with source.open('rb') as f,dest.open('rb') as g:
            pos=0
            for p,b in spans+[(total,b'')]:
                while pos<p:
                    n=min(p-pos,8*1024*1024); a=f.read(n)
                    if len(a)!=n or a!=g.read(n):raise ValueError('非目標資料不同')
                    pos+=n
                if g.read(len(b))!=b:raise ValueError('修改資料回讀失敗')
                f.seek(len(b),1);pos+=len(b)
        after=source.stat()
        if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):raise ValueError('來源已變更')
    except BaseException:
        if created:dest.unlink(missing_ok=True)
        raise
    return '\n'.join([f'驗證通過：{dest}']+[n+' SHA256 '+hashlib.sha256(b).hexdigest() for n,a,b in jobs]+['尚未驗證遊戲載入'])
