import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import threading,queue,json
from cpkinspect import inspect,export

def window(app,source=None,target='ui/ui_bt_sol_01_zh.pac'):
    win=tk.Toplevel(app.root);app.icon(win);win.title('v0.2.0 CPK 深度結構分析（唯讀）');win.geometry('900x650')
    path=tk.StringVar(value=source or ''); status=tk.StringVar(value='選擇 CPK 後開始分析');q=queue.Queue();result=None
    bar=ttk.Frame(win);bar.pack(fill='x');ttk.Entry(bar,textvariable=path).pack(side='left',fill='x',expand=True)
    ttk.Button(bar,text='瀏覽',command=lambda:path.set(filedialog.askopenfilename(parent=win,filetypes=[('CPK','*.cpk')]) or path.get())).pack(side='left')
    controls=ttk.Frame(win);controls.pack(fill='x');ttk.Label(win,textvariable=status).pack(fill='x')
    frame=ttk.Frame(win);frame.pack(fill='both',expand=True);out=tk.Text(frame,wrap='none',bg='#302d3b',fg='white');scroll=ttk.Scrollbar(frame,command=out.yview);out.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');out.pack(fill='both',expand=True);out.configure(state='disabled')
    def start():
        nonlocal result
        result=None;save.state(['disabled']);run.state(['disabled']);status.set('分析中…');p=path.get()
        def worker():
            try:q.put((True,inspect(p,target)))
            except Exception as e:q.put((False,str(e)))
        threading.Thread(target=worker,daemon=True).start()
    def poll():
        nonlocal result
        try:
            ok,v=q.get_nowait();run.state(['!disabled']);out.configure(state='normal');out.delete('1.0','end');out.insert('end',json.dumps(v,ensure_ascii=False,indent=2) if ok else v);out.configure(state='disabled')
            if ok:
                result=v;save.state(['!disabled']);status.set('阻擋欄位：'+str(v['blocking_fields'])+'；解析錯誤：'+str(len(v['errors'])))
            else:status.set('分析失敗')
        except queue.Empty:pass
        win.after(150,poll)
    def save_report():
        p=filedialog.asksaveasfilename(parent=win,initialfile='CPK_structure_report.zip',defaultextension='.zip')
        if p and result is not None:
            try:export(result,p);messagebox.showinfo('完成','報告已匯出',parent=win)
            except Exception as e:messagebox.showerror('錯誤',str(e),parent=win)
    run=ttk.Button(controls,text='開始深度分析',command=start);run.pack(side='left');save=ttk.Button(controls,text='匯出結構分析 ZIP',command=save_report);save.pack(side='left');save.state(['disabled']);poll()
