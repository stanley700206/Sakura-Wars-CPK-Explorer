"""Read-only inventory of likely common prompt resources, including non-DDS signatures."""
import re,csv,io,zipfile,threading,queue
from pathlib import Path
from pac import unpack
from buttontrace import read,candidates
from deepsearch import inspect
KEYS='button gamepad controller pad prompt glyph icon common cmn key input cross circle triangle square swif'.split()
SIGS=(b'BINA',b'TNFB',b'\x00\x01\x00\x00',b'OTTO',b'GNF ',b'GTF ',b'\x89PNG\r\n\x1a\n',b'DDS ',b'SWIF')
def signatures(data):
    for sig in SIGS:
        if sig==b'\x00\x01\x00\x00':continue # too many false positives
        for m in re.finditer(re.escape(sig),data):yield sig.hex(),m.start()
def scan(rows,path,progress=lambda s:None):
    errors=[];n=0
    with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
        a=io.StringIO();b=io.StringIO();w=csv.writer(a);v=csv.writer(b);w.writerow(['archive','resource','part','offset','name','keywords','kind']);v.writerow(['archive','resource','part','signature_hex','offset'])
        pool=candidates(rows)
        for i,r in enumerate(pool):
            progress(f'{i+1}/{len(pool)} {r["name"]}')
            prefix=[r['archive'],r['name']]
            try:
                raw=read(r)
                for part,data in unpack(raw):
                    for sig,off in signatures(data):v.writerow(prefix+[part,sig,off])
                for hit in inspect(raw,KEYS):
                    if hit[3]:w.writerow(prefix+list(hit));n+=1
            except Exception as e:errors.append(' | '.join(prefix)+': '+str(e))
        z.writestr('names.csv',a.getvalue().encode('utf-8-sig'));z.writestr('signatures.csv',b.getvalue().encode('utf-8-sig'));z.writestr('notes.txt',f'Heuristic signatures only; not verified resource types or runtime use.\nPAC count: {len(pool)}\nHits: {n}\nErrors: {len(errors)}\n'+'\n'.join(errors))
    return f'完成：{n} 筆字串命中，{len(errors)} 筆錯誤'
def window(app):
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    if app.busy or not app.rows:return messagebox.showinfo('提示','請先掃描所有 CPK')
    win=tk.Toplevel(app.root);app.icon(win);win.title('v0.3.2 共用按鍵深度定位');win.geometry('650x180');status=tk.StringVar(value='唯讀搜尋所有候選 PAC（不排除重複資源）');ttk.Label(win,textvariable=status,wraplength=620).pack(pady=20);q=queue.Queue();busy=False
    def start():
        nonlocal busy
        p=filedialog.asksaveasfilename(parent=win,initialfile='Sakura_Common_Button_Report.zip',defaultextension='.zip')
        if not p:return
        busy=True;go.state(['disabled']);rows=list(app.rows)
        def work():
            try:q.put(('done',scan(rows,p,lambda s:q.put(('progress',s)))))
            except Exception as e:q.put(('error',str(e)))
        threading.Thread(target=work,daemon=True).start()
    go=ttk.Button(win,text='開始搜尋並匯出 ZIP',command=start);go.pack()
    def poll():
        nonlocal busy
        try:
            while True:
                k,s=q.get_nowait();status.set(s)
                if k!='progress':busy=False;go.state(['!disabled']);(messagebox.showinfo if k=='done' else messagebox.showerror)('結果',s,parent=win)
        except queue.Empty:pass
        win.after(100,poll)
    win.protocol('WM_DELETE_WINDOW',lambda:None if busy else win.destroy());poll()
