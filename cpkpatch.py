"""Conservative named-TOC copy-only patcher; never writes source."""
import pathlib,struct,shutil,hashlib,os
from cpk import scan,packet,utf,MAX
from pac import unpack
from cpkinspect import blockers
from gtoc import check as check_gtoc

def digest(b):return hashlib.sha256(b).hexdigest()
def table_edit(f,off,magic,row,changes, extra=None):
    f.seek(off); h=f.read(16); n=struct.unpack_from('<Q',h,8)[0]
    if h[:4]!=magic or not 32<=n<=MAX:raise ValueError('不支援的索引')
    b=bytearray(f.read(n)); encrypted=b[:4]!=b'@UTF'
    def crypt():
        m=0x655f
        for i in range(len(b)):b[i]^=m&255;m=(m*0x4115)&0xffffffff
    if encrypted:crypt()
    records=list(utf(b)); ro,st,da=struct.unpack_from('>III',b,8);ro+=8;st+=8;da+=8
    nc,w=struct.unpack_from('>HH',b,24);p=32;rp=0; cols={}
    for _ in range(nc):
        flag=b[p]; no=struct.unpack_from('>I',b,p+1)[0];p+=5;k=b[st+no:b.index(0,st+no,da)].decode();t=flag&15;s=flag&240
        fmt={0:'B',1:'b',2:'H',3:'h',4:'I',5:'i',6:'Q',7:'q',8:'f',9:'d',10:'I',11:'II'}[t];sz=struct.calcsize('>'+fmt)
        cols[k]=(s,t,fmt,rp if s==0x50 else p)
        if s==0x50:rp+=sz
        elif s==0x30:p+=sz
    for rr,cc in {row:changes,**(extra or {})}.items():
        for k,v in cc.items():
            if records[rr].get(k)==v:continue
            if k not in cols:raise ValueError('缺少索引欄位 '+k)
            s,t,fmt,pos=cols[k]
            if s not in (0x30,0x50) or (s==0x30 and len(records)!=1) or t>7:raise ValueError('無法安全修改索引欄位 '+k)
            struct.pack_into('>'+fmt,b,ro+rr*w+pos if s==0x50 else pos,v)
    if encrypted:crypt()
    return off+16,bytes(b)

def plan(source,name,original,modified):
    source=pathlib.Path(source).resolve(); a=original;b=modified
    if a==b:raise ValueError('PAC 已相同')
    x,y=dict(unpack(a)),dict(unpack(b))
    if x.keys()!=y.keys() or any(len(x[k])!=len(y[k]) for k in x):raise ValueError('PAC 解壓結構不一致')
    rows=list(scan(source)); matches=[r for r in rows if r['name']==name]
    if len(matches)!=1:raise ValueError('資源不唯一')
    r=matches[0];o=r['offset'];n=r['size']
    if n!=len(a) or r['raw']!=n:raise ValueError('CPK 資源大小不符或有外層壓縮')
    if any(q is not r and q['offset']<o+n and q['offset']+q['size']>o for q in rows):raise ValueError('資源區段重疊')
    with source.open('rb') as f:
        f.seek(o)
        if f.read(n)!=a:raise ValueError('原始 PAC 與 CPK 內容不一致')
        h=next(packet(f,0,b'CPK '));toc=h['TocOffset']; entries=list(packet(f,toc,b'TOC '))
        blocked=blockers(h); group=blocked.pop('GtocOffset',None)
        if blocked or any(h.get(k) for k in ('CrcMode','TocCrc','GtocCrc','ItocCrc')) or h.get('CrcTable') not in (None,0,(0,0)):raise ValueError('存在額外索引或 CRC，停止替換：'+str(blocked))
        if group is not None:check_gtoc(f,h,entries)
        ids=[i for i,e in enumerate(entries) if ((e.get('DirName') or '')+'/'+(e.get('FileName') or '')).lstrip('/')==name]
        if len(ids)!=1:raise ValueError('TOC 不唯一')
        e=entries[ids[0]]
        if any('crc' in k.lower() or 'hash' in k.lower() for k in e):raise ValueError('TOC 含校驗欄位')
        changes={'FileSize':len(b),'ExtractSize':len(b)}
        delta=len(b)-n; hc={}; extra={}; shift=0
        if delta>0:
            align=h.get('Align',2048)
            if not isinstance(align,int) or align<1 or align>65536 or align&(align-1):raise ValueError('不支援的對齊')
            shift=((delta+align-1)//align)*align
            cut=o+n; total=source.stat().st_size; content=h['ContentOffset']; cs=h.get('ContentSize'); et=h.get('EtocOffset',0)
            if not content<=o or toc>=o or (group is not None and group>=o):raise ValueError('不支援的索引配置')
            if cs not in (None,0):
                if not cut<=content+cs<=total or any(q['offset']+q['size']>content+cs for q in rows):raise ValueError('ContentSize 範圍不符')
                hc['ContentSize']=cs+shift
            if et not in (None,0,0xffffffffffffffff):
                if et<cut or (cs and et<content+cs):raise ValueError('ETOC 位置不支援')
                er=list(packet(f,et,b'ETOC'))
                if any(set(e)-{'ID','UpdateDateTime','LocalDir'} for e in er):raise ValueError('ETOC 未確認欄位')
                hc['EtocOffset']=et+shift
            if h.get('FileSize') not in (None,0):
                if h['FileSize']!=total:raise ValueError('Header FileSize 不明')
                hc['FileSize']=total+shift
            if h.get('TotalDataSize') not in (None,0):raise ValueError('TotalDataSize 語意未確認')
            if any(set(e)-{'DirName','FileName','FileSize','ExtractSize','FileOffset','ID','UserString'} for e in entries):raise ValueError('TOC 未確認欄位，請匯出分析')
            base=min(toc,content)
            for i,entry in enumerate(entries):
                if i!=ids[0] and base+entry['FileOffset']>=cut:extra[i]={'FileOffset':entry['FileOffset']+shift}
        edits=[table_edit(f,toc,b'TOC ',ids[0],changes,extra)]
        for k,field in [('EnabledPackedSize','FileSize'),('EnabledDataSize','ExtractSize')]:
            value=h.get(k)
            if value in (None,0,0xffffffffffffffff):continue
            summed=sum(q[field] for q in entries)
            # Update only when the meaning is supported by the live TOC.
            if value==summed:hc[k]=value+delta
            elif group is not None and value==2*summed:hc[k]=value+2*delta
            else:raise ValueError(f'Header {k}={value} 與 TOC 合計 {summed} 不符；請匯出深度分析 ZIP')
        if hc:edits.append(table_edit(f,0,b'CPK ',0,hc))
    return r,edits,rows,shift

def build(source,name,original,modified,dest,progress=lambda x:None):
    source=pathlib.Path(source).resolve();dest=pathlib.Path(dest).resolve()
    if dest==source or dest.exists():raise ValueError('輸出必須是不存在的新檔案')
    r,edits,rows,shift=plan(source,name,original,modified); before=source.stat(); total=before.st_size
    if shutil.disk_usage(dest.parent).free<total+shift:raise ValueError('磁碟空間不足')
    created=False
    try:
        with source.open('rb') as f,dest.open('xb') as g:
            created=True; copied=0; cut=r['offset']+len(original)
            while copied<total:
                if shift and copied==cut:g.write(bytes(shift))
                limit=cut if shift and copied<cut else total
                data=f.read(min(8*1024*1024,limit-copied))
                if not data:raise IOError('來源截斷')
                g.write(data);copied+=len(data);progress(copied/total)
            if shift and cut==total:g.write(bytes(shift))
            for off,data in edits:g.seek(off);g.write(data)
            g.seek(r['offset']);g.write(modified);g.write(bytes(len(original)+shift-len(modified)));g.flush();os.fsync(g.fileno())
        expected=[dict(q,archive=str(dest),size=len(modified),raw=len(modified)) if q==r else dict(q,archive=str(dest),offset=q['offset']+(shift if q['offset']>=cut else 0)) for q in rows]
        if list(scan(dest))!=expected:raise ValueError('輸出索引驗證失敗')
        with dest.open('rb') as f:
            f.seek(r['offset'])
            if f.read(len(modified))!=modified:raise ValueError('輸出內容驗證失敗')
        spans=sorted([(off,off+len(data)) for off,data in edits]+[(r['offset'],cut)])
        with source.open('rb') as f,dest.open('rb') as g:
            pos=0
            for start,end in spans+[(total,total)]:
                if start<pos or end>total:raise ValueError('修改範圍重疊或越界')
                f.seek(pos);g.seek(pos+(shift if pos>=cut else 0))
                while pos<start:
                    n=min(8*1024*1024,start-pos);a=f.read(n);b=g.read(n)
                    if len(a)!=n or a!=b:raise ValueError('非目標資料驗證失敗')
                    pos+=n
                pos=end
        after=source.stat()
        if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):raise ValueError('來源在複製期間變更')
    except BaseException:
        if created:dest.unlink(missing_ok=True)
        raise
    return f'驗證通過：{name}\n原始 CPK 未修改\n輸出：{dest}\nSHA256 PAC：{digest(modified)}\n尚未驗證遊戲載入'
