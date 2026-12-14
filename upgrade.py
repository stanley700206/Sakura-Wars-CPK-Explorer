"""Known-hash upgrade, staged output and retained backup. No automatic overwrite of unknown resources."""
import pathlib,sys,json,hashlib,os,datetime,shutil
from cpk import scan
from multi import build_many
ASSETS=pathlib.Path(getattr(sys,'_MEIPASS',pathlib.Path(__file__).parent))/'assets'/'upgrade'
def inspect(root):
    if not str(root).strip():raise ValueError('請選擇遊戲資料夾')
    root=pathlib.Path(root).resolve();root=root/'disk' if (root/'disk').is_dir() else root
    manifest=json.loads((ASSETS/'manifest.json').read_text()); jobs={}; notes=[]
    for arc,items in manifest.items():
        p=root/arc; rows=list(scan(p)); group=[]
        with p.open('rb') as f:
            for item in items:
                matches=[r for r in rows if r['name']==item['name']]
                if len(matches)!=1:raise ValueError(f'{arc}: 找不到唯一資源 {item["name"]}')
                r=matches[0];f.seek(r['offset']);a=f.read(r['size']);b=(ASSETS/item['target']).read_bytes()
                if hashlib.sha256(a).hexdigest() not in item['allowed']:raise ValueError(f'{arc}: 未知 PAC 版本 {r["name"]}，停止安裝')
                notes.append(f'{arc} / {r["name"]}: '+('已是目標版本' if a==b else f'{len(a):,} → {len(b):,} bytes'))
                if a!=b:group.append((r['name'],a,b))
        if group:jobs[p]=group
    return root,jobs,notes

def install(root,progress=lambda s:None):
    root,jobs,notes=inspect(root)
    return install_jobs(root,jobs,progress)

def install_jobs(root,jobs,progress=lambda s:None):
    if not jobs:return '已是目標版本'
    backup=root/'Xbox_backups'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');backup.mkdir(parents=True)
    staged={}; moved=[]
    try:
        for p,group in jobs.items():
            out=backup/(p.name+'.stage');progress('建立 '+p.name)
            build_many(p,group,out,lambda x:progress(f'{p.name}: {x:.1%}'));staged[p]=out
        for p,out in staged.items():
            saved=backup/p.name;os.rename(p,saved);moved.append(p);os.rename(out,p)
    except BaseException:
        for p in reversed(moved):
            saved=backup/p.name
            if saved.exists():os.replace(saved,p)
        for out in staged.values():out.unlink(missing_ok=True)
        raise
    return '安裝完成（尚未驗證遊戲載入）\n備份：'+str(backup)

def restore(root,backup):
    if not str(root).strip():raise ValueError('請選擇遊戲資料夾')
    root=pathlib.Path(root).resolve();root=root/'disk' if (root/'disk').is_dir() else root
    backup=pathlib.Path(backup).resolve()
    if backup.parent!=root/'Xbox_backups':raise ValueError('請選擇此遊戲的 Xbox_backups 下的備份資料夾')
    files=[p for p in backup.glob('*.cpk') if p.name in ('arukas_0.cpk','arukas_patch.cpk')]
    if not files:raise ValueError('沒有備份')
    for p in files:list(scan(p))
    saved=root/'Xbox_backups'/datetime.datetime.now().strftime('restore_%Y%m%d_%H%M%S_%f');saved.mkdir()
    staged=[];moved=[]
    try:
        for p in files:
            dest=saved/(p.name+'.stage');shutil.copyfile(p,dest);staged.append((p,dest))
        for p,dest in staged:
            live=root/p.name;os.rename(live,saved/p.name);moved.append(live);os.rename(dest,live)
    except BaseException:
        for live in reversed(moved):os.replace(saved/live.name,live)
        raise
    return '已還原；還原前版本保留於 '+str(saved)
