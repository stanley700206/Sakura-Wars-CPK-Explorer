import tkinter as tk
from tkinter import ttk,messagebox,filedialog
import threading,queue
import upgrade

def window(app, parent=None):
    if app.busy:return
    w=parent if parent is not None else tk.Toplevel(app.root);root=app.path;status=tk.StringVar(value='請先關閉遊戲，再檢查資源');q=queue.Queue();busy=False
    ttk.Label(w,text='全新安裝：只接受原始遊戲資源，不讀取舊備份。').pack(pady=10)
    ttk.Label(w,textvariable=status,wraplength=720).pack(fill='both',expand=True,padx=10)
    def run(fn):
        nonlocal busy
        if busy:return
        busy=True;app.busy=True
        for b in buttons:b.state(['disabled'])
        def worker():
            try:q.put(('done',fn()))
            except Exception as e:q.put(('error',str(e)))
        threading.Thread(target=worker,daemon=True).start()
    def check():
        p=root.get();run(lambda:'\n'.join(upgrade.inspect(p)[2]))
    def install():
        from xbox import find_texconv
        from tutorial035 import jobs
        exe=find_texconv() or filedialog.askopenfilename(parent=w,title='選擇 texconv.exe',filetypes=[('texconv','texconv.exe')])
        if not exe:return
        p=root.get()
        if messagebox.askyesno('確認','已關閉遊戲？將合併共用按鍵與已定位教學圖片，保留 CPK 備份。',parent=w):
            def work():
                folder,pending,_=upgrade.inspect(p)
                progress=lambda s:q.put(('progress',s))
                for arc,group in jobs(folder,exe,progress).items():
                    pending.setdefault(arc,[]).extend((n,a,b) for n,a,b in group if a!=b)
                return upgrade.install_jobs(folder,{k:v for k,v in pending.items() if v},progress)
            run(work)
    def audit():
        import json,sys,pathlib
        rows=json.loads((pathlib.Path(getattr(sys,'_MEIPASS',pathlib.Path(__file__).parent))/'assets/tutorial/audit.json').read_text(encoding='utf-8'))
        dest=filedialog.asksaveasfilename(parent=w,defaultextension='.json',initialfile='Tutorial_Audit_v040.json')
        if dest:pathlib.Path(dest).write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    def restore():
        p=root.get();b=filedialog.askdirectory(parent=w,title='選擇 Xbox_backups 內的備份資料夾')
        if b and messagebox.askyesno('確認','已關閉遊戲？還原前版本也會保留。',parent=w):run(lambda:upgrade.restore(p,b))
    buttons=[]
    for label,fn in [('檢查遊戲資源',check),('一鍵安裝 Xbox 補丁',install),('教學待確認清單',audit),('還原備份',restore)]:
        b=ttk.Button(w,text=label,command=fn);b.pack(side='left',padx=10,pady=10);buttons.append(b)
    def poll():
        nonlocal busy
        try:
            while True:
                k,s=q.get_nowait();status.set(s)
                if k!='progress':
                    busy=False;app.busy=False
                    for b in buttons:b.state(['!disabled'])
                    if k=='error':messagebox.showerror('失敗',s,parent=w)
        except queue.Empty:pass
        w.after(150,poll)
    app.root.protocol('WM_DELETE_WINDOW',lambda:None if busy else app.root.destroy());poll()


def audit_window(app):
    import json,sys,pathlib
    rows=json.loads((pathlib.Path(getattr(sys,'_MEIPASS',pathlib.Path(__file__).parent))/'assets/tutorial/audit.json').read_text(encoding='utf-8'))
    w=tk.Toplevel(app.root);w.title('教學圖片修正清單');w.geometry('850x550')
    t=tk.Text(w,wrap='none');t.pack(fill='both',expand=True)
    for r in rows:t.insert('end',r['preview']+' | '+r['status']+' | '+r['resource']+'\n')
    t.configure(state='disabled')
