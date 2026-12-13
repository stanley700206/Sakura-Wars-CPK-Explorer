import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import threading,queue
from pathlib import Path
from buttontrace import report,save,read,digest,TARGET
from cpk import scan
from fontui import view

def window(app):
    if app.busy or not app.rows:return messagebox.showinfo('提示','請先掃描所有 CPK')
    win=tk.Toplevel(app.root);app.icon(win);win.title('v0.2.3 按鍵資源追蹤');win.geometry('1050x650')
    query=tk.StringVar(value=TARGET); expected=tk.StringVar(); status=tk.StringVar(value='唯讀分析；不代表實際遊戲載入');q=queue.Queue();stop=threading.Event();result=None;running=False;rows=list(app.rows)
    bar=ttk.Frame(win);bar.pack(fill='x');ttk.Label(bar,text='目標資源').pack(side='left');ttk.Entry(bar,textvariable=query).pack(side='left',fill='x',expand=True)
    def choose():
        p=filedialog.askopenfilename(parent=win,filetypes=[('PAC','*.pac')]);
        if p:expected.set(p)
    bar=ttk.Frame(win);bar.pack(fill='x');ttk.Label(bar,text='預期 Xbox PAC（選填）').pack(side='left');ttk.Entry(bar,textvariable=expected).pack(side='left',fill='x',expand=True);ttk.Button(bar,text='瀏覽',command=choose).pack(side='left')
    tree=ttk.Treeview(win,columns=('archive','resource','size','sha','rank','match'),show='headings');
    for c,w in zip(tree['columns'],[140,250,80,300,90,80]):tree.heading(c,text=c);tree.column(c,width=w)
    tree.pack(fill='both',expand=True);ttk.Label(win,textvariable=status,wraplength=1000).pack(fill='x');bar=ttk.Frame(win);bar.pack(fill='x')
    def start():
        nonlocal running,result
        if running:return
        name=query.get().strip();p=expected.get();root=app.path.get()
        if not name:return
        running=True;result=None;stop.clear();tree.delete(*tree.get_children());go.state(['disabled']);export.state(['disabled'])
        def worker():
            try:
                sha=digest(Path(p).read_bytes()) if p else ''
                d=report(rows,root,name,sha,stop.is_set,lambda s:q.put(('progress',s)));d['errors'].extend(app.errors);q.put(('done',d))
            except Exception as e:q.put(('error',str(e)))
        threading.Thread(target=worker,daemon=True).start()
    def export_report():
        if result is None:return
        p=filedialog.asksaveasfilename(parent=win,initialfile='Sakura_Button_Trace_Report.zip',defaultextension='.zip')
        if p:
            try:save(p,result);messagebox.showinfo('完成','已匯出',parent=win)
            except Exception as e:messagebox.showerror('錯誤',str(e),parent=win)
    def selected():
        if not tree.selection():return None
        a,n,*_=tree.item(tree.selection()[0],'values');return next((r for r in rows if r['archive']==a and r['name']==n),None)
    def preview(font=False):
        r=selected()
        if r:
            try:
                b=read(r)
                if font:view(app,b,r['name'])
                else:app.pac_view(b,Path(r['name']).name)
            except Exception as e:messagebox.showerror('錯誤',str(e),parent=win)
    def external():
        p=filedialog.askopenfilename(parent=win,filetypes=[('CPK','*.cpk')]);
        if not p:return
        try:
            rr=[r for r in scan(p) if query.get().casefold() in r['name'].casefold()]
            if len(rr)!=1:raise ValueError(f'找到 {len(rr)} 筆，請使用完整名稱')
            b=read(rr[0]);match=digest(b)==digest(Path(expected.get()).read_bytes()) if expected.get() else '未指定'
            messagebox.showinfo('回讀',f'SHA256: {digest(b)}\n符合預期 PAC: {match}',parent=win);app.pac_view(b,Path(rr[0]['name']).name)
        except Exception as e:messagebox.showerror('錯誤',str(e),parent=win)
    go=ttk.Button(bar,text='開始追蹤分析',command=start);go.pack(side='left');ttk.Button(bar,text='停止',command=stop.set).pack(side='left');export=ttk.Button(bar,text='匯出追蹤 ZIP',command=export_report,state='disabled');export.pack(side='left');ttk.Button(bar,text='預覽選取 PAC',command=preview).pack(side='left');ttk.Button(bar,text='字型分析',command=lambda:preview(True)).pack(side='left');ttk.Button(bar,text='獨立 CPK 回讀',command=external).pack(side='left')
    def poll():
        nonlocal result,running
        for _ in range(100):
            try:k,v=q.get_nowait()
            except queue.Empty:break
            if k=='progress':status.set(v)
            else:
                running=False;go.state(['!disabled'])
                if k=='error':status.set(v)
                else:
                    result=v;export.state(['!disabled']);status.set(f'目標 {len(v["targets"])}；重複 {len(v["duplicates"])}；候選貼圖 {len(v["candidates"])}；錯誤 {len(v["errors"])}；取消 {v["cancelled"]}')
                    for r in v['targets']:tree.insert('','end',values=r)
        win.after(100,poll)
    win.protocol('WM_DELETE_WINDOW',lambda:(stop.set(),win.destroy()));poll()
