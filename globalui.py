"""Candidate investigation; names and nearby signatures are evidence, not runtime bindings."""
import csv,io,zipfile,re,threading,queue
from pathlib import Path
from pac import textures,unpack
from buttontrace import read
from deepsearch import inspect
from knownui import tiles
from PIL import Image,ImageDraw
from regionedit import apply_region

TARGETS=('segafont.pac','ui_kt_select_zh.pac','ui_cmn_window_zh.pac','ui_guide_zh.pac','ui_adv_icon.pac','ui_adv_ope_zh.pac','ui_option_zh.pac')
def candidates(rows):
    return sorted((r for r in rows if Path(r['name']).name.lower() in TARGETS),key=lambda r:(TARGETS.index(Path(r['name']).name.lower()),r['archive']))
def evidence(raw):
    for part,off,name,hits,kind in inspect(raw,['key','button','glyph','font','swif','icon','pad']):
        yield part,off,name,hits,kind
    for part,data in unpack(raw):
        for m in re.finditer(b'SWIF',data):yield part,m.start(),'SWIF','','signature only'
def export(path,rows,progress=lambda s:None):
    errors=[]; count=0
    with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
        a=io.StringIO();b=io.StringIO();w=csv.writer(a);v=csv.writer(b)
        w.writerow(['archive','resource','part','offset','width','height','format','png','tile_x','tile_y']);v.writerow(['archive','resource','part','offset','name','keywords','kind'])
        for i,r in enumerate(rows):
            progress(r['name']); prefix=[r['archive'],r['name']]
            try:
                raw=read(r)
                for e in evidence(raw):v.writerow(prefix+list(e))
                for t in textures(raw):
                    base=f'{i:03}/{t["part"]}_{t["offset"]}'; im=t['image']; count+=1
                    for x,y,pic in [(0,0,im),*tiles(im)]:
                        n=base+('/full.png' if pic is im else f'/{x}_{y}.png');buf=io.BytesIO();pic.save(buf,format='PNG');z.writestr(n,buf.getvalue());w.writerow(prefix+[t['part'],t['offset'],t['width'],t['height'],t['format'],n,x,y])
            except Exception as e:errors.append(' | '.join(prefix)+': '+str(e))
        z.writestr('manifest.csv',a.getvalue().encode('utf-8-sig'));z.writestr('swif_candidates.csv',b.getvalue().encode('utf-8-sig'));z.writestr('notes.txt',f'DDS: {count}; errors: {len(errors)}\nPixel coordinates only; SWIF names/signatures are not resolved references.\n'+'\n'.join(errors))
    return f'完成：{count} 張貼圖，{len(errors)} 筆錯誤'
def marker(im,box):
    x,y,r,b=box
    if not (0<=x<r<=im.width and 0<=y<b<=im.height):raise ValueError('座標超界')
    out=im.convert('RGBA');d=ImageDraw.Draw(out);d.rectangle((x,y,r-1,b-1),fill='white');d.line((x,y,r-1,b-1),fill='black',width=max(1,min(r-x,b-y)//5));return out

def window(app):
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    if app.busy or not app.rows:return messagebox.showinfo('提示','請先掃描所有 CPK')
    win=tk.Toplevel(app.root);app.icon(win);win.title('v0.3.0 全域按鍵與字型定位');win.geometry('1050x560')
    rows=candidates(app.rows);lb=tk.Listbox(win,exportselection=False);lb.pack(fill='both',expand=True)
    for r in rows:lb.insert('end',f'{Path(r["archive"]).name} | {r["name"]} | {r["size"]:,} bytes')
    status=tk.StringVar(value='保留所有 CPK 重複項目；候選並非已確認來源');ttk.Label(win,textvariable=status).pack(fill='x');bar=ttk.Frame(win);bar.pack(fill='x');q=queue.Queue();busy=False
    def selected():
        if not lb.curselection():raise ValueError('請選取候選 PAC')
        return rows[lb.curselection()[0]]
    def guard(fn):
        def run():
            if busy:return
            try:fn()
            except Exception as e:messagebox.showerror('錯誤',str(e),parent=win)
        return run
    def preview():
        r=selected();app.pac_view(read(r),Path(r['name']).name)
    def report():
        nonlocal busy
        p=filedialog.asksaveasfilename(parent=win,initialfile='Sakura_Global_Button_Candidates.zip',defaultextension='.zip')
        if not p:return
        busy=True
        def work():
            try:q.put(('done',export(p,rows,lambda s:q.put(('progress',s)))))
            except Exception as e:q.put(('error',str(e)))
        threading.Thread(target=work,daemon=True).start()
    def multi():
        from knownui import window as known
        known(app)
    for label,fn in [('開啟候選 PAC／字型',preview),('批次匯出原圖及字型圖塊 ZIP',report),('多 PAC 合併替換',multi)]:ttk.Button(bar,text=label,command=guard(fn)).pack(side='left')
    def poll():
        nonlocal busy
        try:
            while True:
                k,s=q.get_nowait();status.set(s)
                if k!='progress':busy=False;(messagebox.showerror if k=='error' else messagebox.showinfo)('結果',s,parent=win)
        except queue.Empty:pass
        win.after(100,poll)
    win.protocol('WM_DELETE_WINDOW',lambda:None if busy else win.destroy());poll()
