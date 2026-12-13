"""Read-only static resource trace; no Lua execution or runtime claims."""
import re, hashlib, pathlib, collections, io, csv, zipfile
from pac import MAX,textures
from fontprobe import inspect,private
from cpk import scan
TARGET='ui_bt_sol_01_zh.pac'
def decode(b):
    for enc in ('utf-8-sig','cp932'):
        try:return b.decode(enc)
        except UnicodeError:pass
    return b.decode('utf-8','replace')
def priorities(text):
    out={}
    for block in re.findall(r'\{([^{}]+)\}',re.sub(r'--[^\n]*','',text)):
        n=re.search(r'name\s*=\s*"([^"]+\.cpk)"',block,re.I); p=re.search(r'priority\s*=\s*"?(0x[0-9a-f]+|\d+)"?',block,re.I)
        if n and p:out[n[1].casefold()]=int(p[1],16 if p[1].lower().startswith('0x') else 10)
    return out
def read(r):
    if r['size']!=r['raw'] or not 0<r['size']<=MAX:raise ValueError('不支援外層壓縮或容量超限')
    with open(r['archive'],'rb') as f:f.seek(r['offset']); b=f.read(r['size'])
    if len(b)!=r['size']:raise ValueError('資料截斷')
    return b
def key(r):return r['name'].replace('\\','/').casefold()
def digest(b):return hashlib.sha256(b).hexdigest()
def candidates(rows):
    return [r for r in rows if key(r).endswith('.pac') and (key(r).startswith(('ui/','bmpfont/','scalablefont/','hedgehog/font/')) or re.search(r'button|gamepad|controller|font|prompt|icon|guide|ope',key(r)))]
def report(rows,root,query,expected,stop,progress):
    root=pathlib.Path(root); root=root.parent if root.name.lower()=='disk' else root
    files={}; errors=[]; ranks=[]
    for name in ('cpkpriority.lua','updatehistory.lua'):
        for p in root.rglob(name):
            if stop():break
            try:
                if p.stat().st_size>1024*1024:continue
                s=decode(p.read_bytes());files[str(p)]=s
                if name=='cpkpriority.lua' and priorities(s):ranks.append(priorities(s))
            except Exception as e:errors.append(str(e))
        for r in rows:
            if key(r).split('/')[-1]!=name:continue
            try:
                s=decode(read(r));files[r['archive']+'::'+r['name']]=s
                if name=='cpkpriority.lua' and priorities(s):ranks.append(priorities(s))
            except Exception as e:errors.append(str(e))
    rank=ranks[0] if ranks and all(x==ranks[0] for x in ranks) else None
    groups=collections.defaultdict(list)
    for r in rows:groups[key(r)].append(r)
    dup=[]; targets=[]; images={}; fonts=[]; atlas=[]; hits=[]
    selected=[r for r in rows if query.casefold() in key(r)]
    for i,r in enumerate(rows):
        if stop():break
        if len(groups[key(r)])<2 and r not in selected:continue
        progress(f'比對 {i+1}/{len(rows)} {r["name"]}')
        try:
            b=read(r); sha=digest(b); record=[r['archive'],r['name'],r['size'],sha,rank.get(pathlib.Path(r['archive']).name.casefold(),65535) if rank is not None else 'unknown']
            if len(groups[key(r)])>1:dup.append(record)
            if r in selected:
                targets.append(record+[sha==expected if expected else '未指定'])
                for j,t in enumerate(textures(b)):
                    buf=io.BytesIO();t['image'].save(buf,format='PNG'); n=f'target/{len(targets):03}_{j:03}.png';images[n]=buf.getvalue();atlas.append([r['archive'],r['name'],t['part'],t['offset'],t['width'],t['height'],t['format'],n])
        except Exception as e:errors.append(r['archive']+'::'+r['name']+': '+str(e))
    pool=candidates(rows)
    for i,r in enumerate(pool):
        if stop():break
        progress(f'按鍵候選 {i+1}/{len(pool)} {r["name"]}')
        try:
            b=read(r)
            for t in textures(b):hits.append([r['archive'],r['name'],t['part'],t['offset'],t['width'],t['height'],t['format']])
            if 'font' in key(r):
                _,_,ff,bm=inspect(b)
                for f in ff+bm:
                    codes=sorted(c for c in f.get('cmap',f.get('codes',[])) if private(c));fonts.append([r['archive'],r['name'],f['part'],f['offset'],'SFNT' if 'cmap' in f else 'TNFB',len(codes),' '.join(f'U+{c:04X}' for c in codes)])
        except Exception as e:errors.append(r['archive']+'::'+r['name']+': '+str(e))
    return dict(duplicates=dup,targets=targets,atlas=atlas,fonts=fonts,candidates=hits,images=images,scripts=files,errors=errors,rank=rank,cancelled=stop())
def save(path,d):
    cols=['archive','resource','size','sha256','static_priority']; tex=['archive','resource','part','offset','width','height','format']
    with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
        for k,h in [('duplicates',cols),('targets',cols+['matches_expected']),('atlas',tex+['png']),('candidates',tex),('fonts',['archive','resource','part','offset','type','pua_count','codes'])]:
            s=io.StringIO();w=csv.writer(s);w.writerow(h);w.writerows(d[k]);z.writestr(k+'.csv',s.getvalue().encode('utf-8-sig'))
        for i,(p,s) in enumerate(d['scripts'].items()):z.writestr(f'scripts/{i:03}.txt',p+'\n'+s)
        for p,b in d['images'].items():z.writestr(p,b)
        z.writestr('summary.txt',f'Static priority only; runtime unknown.\nPriority: {d["rank"]}\nCancelled: {d["cancelled"]}\nErrors: {len(d["errors"])}\n'+'\n'.join(d['errors']))

def test_atlas(t):
    from PIL import Image,ImageDraw
    w,h=t['width'],t['height'];im=Image.new('RGBA',(w,h),(255,0,255,255));d=ImageDraw.Draw(im);step=max(4,min(w,h)//8)
    for y in range(0,h,step):
        for x in range(0,w,step):
            if (x//step+y//step)%2:d.rectangle((x,y,x+step-1,y+step-1),fill=(0,255,0,255))
    d.text((2,2),'TEST',fill='black');return im
