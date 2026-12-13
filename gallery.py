import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import threading,queue,io,zipfile,csv
from pathlib import Path
from PIL import Image,ImageTk
from pac import textures,MAX
from modtools import preferred

def gallery(app):
    rows=[r for r in app.matches(app.query.get()) if r['name'].lower().endswith('.pac')]
    if app.priority.get():rows=preferred(rows)
    if not rows:return messagebox.showinfo('提示','沒有符合的 PAC')
    win=tk.Toplevel(app.root);app.icon(win);win.title('批次貼圖總覽');win.geometry('1000x700');q=queue.Queue(8);stop=threading.Event(); records=[]; errors=[]; photos=[]; done=False
    bar=ttk.Frame(win);bar.pack(fill='x');status=tk.StringVar(value='掃描中');ttk.Label(bar,textvariable=status).pack(side='left');ttk.Button(bar,text='取消掃描',command=stop.set).pack(side='right');progress=ttk.Progressbar(win,maximum=len(rows));progress.pack(fill='x')
    canvas=tk.Canvas(win,bg='#242330');scroll=ttk.Scrollbar(win,command=canvas.yview);scroll.pack(side='right',fill='y');canvas.configure(yscrollcommand=scroll.set);canvas.pack(fill='both',expand=True);frame=ttk.Frame(canvas);canvas.create_window(0,0,window=frame,anchor='nw');frame.bind('<Configure>',lambda e:canvas.configure(scrollregion=canvas.bbox('all')))
    def send(x):
        while not stop.is_set():
            try:q.put(x,timeout=.1);return
            except queue.Full:pass
    def read(r):
        if r['size']!=r['raw'] or r['size']>MAX:raise ValueError('CPK 壓縮或超過限制')
        with open(r['archive'],'rb') as f:f.seek(r['offset']);return f.read(r['size'])
    def worker():
        for i,r in enumerate(rows):
            if stop.is_set():break
            try:
                for t in textures(read(r)):
                    if stop.is_set():break
                    im=t['image'].copy();im.thumbnail((180,120));send(('item',(r,t['part'],t['offset'],t['width'],t['height'],t['format'],im)))
            except Exception as e:send(('error',r['name']+': '+str(e)))
            send(('progress',i+1))
        # terminal message even after cancellation
        q.put(('done',None))
    def preview(r):
        try:app.pac_view(read(r),Path(r['name']).name)
        except Exception as e:messagebox.showerror('錯誤',str(e),parent=win)
    def export():
        p=filedialog.asksaveasfilename(parent=win,defaultextension='.zip',initialfile='batch_textures.zip')
        if not p:return
        try:
            with zipfile.ZipFile(p,'x',zipfile.ZIP_DEFLATED) as z:
                s=io.StringIO();w=csv.writer(s);w.writerow(['archive','resource','part','offset','width','height','format','png']); seen=set()
                for r,*_ in records:
                    key=(r['archive'],r['offset']);
                    if key in seen:continue
                    seen.add(key)
                    for t in textures(read(r)):
                        name=f'{len(seen):05}_{Path(r["name"]).stem}_{t["part"]}_{t["offset"]}.png';buf=io.BytesIO();t['image'].save(buf,format='PNG');z.writestr(name,buf.getvalue());w.writerow([Path(r['archive']).name,r['name'],t['part'],t['offset'],t['width'],t['height'],t['format'],name])
                z.writestr('manifest.csv',s.getvalue().encode('utf-8-sig'));z.writestr('errors.txt','\n'.join(errors))
            messagebox.showinfo('完成','已匯出',parent=win)
        except Exception as e:messagebox.showerror('錯誤',str(e),parent=win)
    btn=ttk.Button(bar,text='匯出全部 PNG ZIP',command=export,state='disabled');btn.pack(side='right')
    def poll():
        try:
            for _ in range(12):
                k,v=q.get_nowait()
                if k=='item':
                    r,part,off,w,h,fmt,im=v;i=len(records);records.append(v);photo=ImageTk.PhotoImage(im);photos.append(photo);b=ttk.Button(frame,image=photo,text=f'{Path(r["name"]).name}\n{off} · {w}×{h}',compound='top',command=lambda r=r:preview(r));b.grid(row=i//4,column=i%4,padx=4,pady=4,sticky='nsew')
                elif k=='error':errors.append(v)
                elif k=='progress':progress['value']=v
                else:status.set(f'{"已取消" if stop.is_set() else "完成"}：{len(records)} 張，錯誤 {len(errors)}');btn.state(['!disabled']);return
                status.set(f'{len(records)} 張，錯誤 {len(errors)}')
        except queue.Empty:pass
        win.after(50,poll)
    def close():stop.set();win.destroy()
    win.protocol('WM_DELETE_WINDOW',close);threading.Thread(target=worker,daemon=True).start();poll()
