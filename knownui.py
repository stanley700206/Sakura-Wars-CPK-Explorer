"""Known atlas locations from the user's v0.2.3 report."""
import io,csv,zipfile,threading,queue
from pathlib import Path
from pac import textures
from buttontrace import read
from fontprobe import inspect
from multi import build_many
KNOWN=[('arukas_0.cpk','bmpfont/segafont.pac',o) for o in (816,943024,2712624)]+[('arukas_patch.cpk','ui/ui_option_zh.pac',874912),('arukas_0.cpk','ui/ui_adv_inv_zh.pac',656),('arukas_0.cpk','ui/ui_adv_smart_zh.pac',1802352),('arukas_0.cpk','ui/ui_bt_dynamic.pac',672),('arukas_patch.cpk','ui/ui_bt_dynamic.pac',864),('arukas_0.cpk','ui/ui_bt_sol_01_zh.pac',4211856),('arukas_0.cpk','ui/ui_bt_sol_02_zh.pac',7854544),('arukas_0.cpk','ui/ui_tuto_zh.pac',1008)]
def locate(rows):
    return [(r,o) for a,n,o in KNOWN for r in rows if Path(r['archive']).name.lower()==a and r['name'].lower()==n]
def tiles(im,size=512):
    for y in range(0,im.height,size):
        for x in range(0,im.width,size):yield x,y,im.crop((x,y,min(x+size,im.width),min(y+size,im.height)))
def font_report(path,rows):
    with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
        manifest=io.StringIO();w=csv.writer(manifest);w.writerow(['archive','resource','part','offset','x','y','width','height','png']); errors=[]
        for i,r in enumerate(rows):
            try:
                b=read(r);parts,markers,fonts,bitmap=inspect(b)
                for j,m in enumerate(bitmap):z.writestr(f'{i}/codes_{j}.txt','\n'.join(f'U+{c:04X}' for c in m['codes']))
                z.writestr(f'{i}/markers.txt',str(markers))
                for j,t in enumerate(textures(b)):
                    im=t['image']; prefix=f'{i}/{j}_{t["offset"]}'
                    buf=io.BytesIO();im.save(buf,format='PNG');z.writestr(prefix+'/full.png',buf.getvalue())
                    for x,y,tile in tiles(im):
                        n=f'{prefix}/{x}_{y}.png';buf=io.BytesIO();tile.save(buf,format='PNG');z.writestr(n,buf.getvalue());w.writerow([r['archive'],r['name'],t['part'],t['offset'],x,y,tile.width,tile.height,n])
            except Exception as e:errors.append(str(e))
        z.writestr('manifest.csv',manifest.getvalue().encode('utf-8-sig'));z.writestr('notes.txt','座標為圖塊像素座標，非字元映射。\n'+'\n'.join(errors))
def window(app):
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    if app.busy or not app.rows:return messagebox.showinfo('提示','請先掃描所有 CPK')
    win=tk.Toplevel(app.root);app.icon(win);win.title('v0.3.0 已知按鍵／字型／多資源替換');win.geometry('1050x600')
    items=locate(app.rows);
    from globalui import candidates
    items.extend((r,None) for r in candidates(app.rows) if not any(q==r for q,o in items)); jobs=[]; busy=False; q=queue.Queue()
    lb=tk.Listbox(win,height=14,exportselection=False);lb.pack(fill='both',expand=True)
    for r,o in items:lb.insert('end',f'{Path(r["archive"]).name} | {r["name"]} | {"全部 DDS" if o is None else o}')
    queuebox=tk.Listbox(win,height=5);queuebox.pack(fill='x');status=tk.StringVar(value='選取已知資源；編輯後將修改 PAC 加入佇列');ttk.Label(win,textvariable=status).pack(fill='x')
    def selected():
        if not lb.curselection():raise ValueError('請選取資源')
        return items[lb.curselection()[0]]
    def guarded(fn):
        def run():
            if busy:return
            try:fn()
            except Exception as e:messagebox.showerror('錯誤',str(e),parent=win)
        return run
    def edit():
        r,o=selected();b=read(r)
        if o is not None and not any(t['part']=='split000' and t['offset']==o for t in textures(b)):raise ValueError('貼圖位置不符')
        app.pac_view(b,Path(r['name']).name,o)
    def add():
        r,o=selected();p=filedialog.askopenfilename(parent=win,filetypes=[('PAC','*.pac')]);
        if not p:return
        if any(j[0]['archive']==r['archive'] and j[0]['name']==r['name'] for j in jobs):raise ValueError('同一 PAC 請先完成所有貼圖編輯，再加入一次')
        jobs.append((r,Path(p)));queuebox.insert('end',f'{Path(r["archive"]).name} | {r["name"]} ← {p}')
    def remove():
        if queuebox.curselection():i=queuebox.curselection()[0];jobs.pop(i);queuebox.delete(i)
    def worker(fn):
        nonlocal busy
        busy=True;status.set('處理中，請勿關閉')
        def work():
            try:q.put(('done',fn()))
            except Exception as e:q.put(('error',str(e)))
        threading.Thread(target=work,daemon=True).start()
    def fonts():
        p=filedialog.asksaveasfilename(parent=win,initialfile='Sakura_Font_Full_Report.zip',defaultextension='.zip')
        if p:worker(lambda:(font_report(p,[r for r in app.rows if r['name'].lower()=='bmpfont/segafont.pac']),p)[1])
    def build():
        if not jobs:raise ValueError('請先加入修改 PAC')
        archives={r['archive'] for r,p in jobs}
        if len(archives)!=1:raise ValueError('每次只處理同一 CPK；不同封包分開建立')
        source=next(iter(archives));p=filedialog.asksaveasfilename(parent=win,initialfile=Path(source).stem+'_Xbox.cpk',defaultextension='.cpk')
        if p and messagebox.askyesno('確認','建立獨立 CPK 副本，不修改來源？',parent=win):
            snapshot=list(jobs);worker(lambda:build_many(source,[(r['name'],read(r),f.read_bytes()) for r,f in snapshot],p,lambda v:q.put(('progress',f'複製 {v:.0%}'))))
    bar=ttk.Frame(win);bar.pack(fill='x')
    for label,fn in [('開啟選取 PAC 編輯器',edit),('匯出完整字型 ZIP',fonts),('加入修改 PAC',add),('移除佇列項目',remove),('建立多資源 CPK',build)]:ttk.Button(bar,text=label,command=guarded(fn)).pack(side='left')
    def poll():
        nonlocal busy
        try:
            while True:
                k,v=q.get_nowait();status.set(v)
                if k!='progress':busy=False;(messagebox.showerror if k=='error' else messagebox.showinfo)('結果',v,parent=win)
        except queue.Empty:pass
        win.after(100,poll)
    win.protocol('WM_DELETE_WINDOW',lambda:None if busy else win.destroy());poll()
