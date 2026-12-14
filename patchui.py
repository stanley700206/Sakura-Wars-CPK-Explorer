import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import pathlib,threading,queue
from cpkpatch import plan,build
from pac import MAX
from inspectui import window as inspect_window

def window(app):
    if app.busy:return
    win=tk.Toplevel(app.root);app.icon(win);win.title('v0.3.2 CPK 實驗替換');win.geometry('850x420')
    name=tk.StringVar(value='ui_bt_sol_01_zh.pac');a=tk.StringVar();b=tk.StringVar();status=tk.StringVar(value='先掃描 CPK，再定位資源'); candidates=[];q=queue.Queue();running=False
    def field(label,var,browse=False):
        bar=ttk.Frame(win);bar.pack(fill='x',padx=12,pady=5);ttk.Label(bar,text=label,width=18).pack(side='left');ttk.Entry(bar,textvariable=var).pack(side='left',fill='x',expand=True)
        if browse:ttk.Button(bar,text='瀏覽',command=lambda:var.set(filedialog.askopenfilename(parent=win,filetypes=[('PAC','*.pac')]) or var.get())).pack(side='left')
    field('資源名稱',name);field('原始 PAC',a,True);field('修改 PAC',b,True)
    lb=tk.Listbox(win,height=6);lb.pack(fill='both',expand=True,padx=12)
    def locate():
        candidates[:]=[r for r in app.rows if r['name'].lower().endswith('/'+name.get().lower()) or r['name'].lower()==name.get().lower()];lb.delete(0,'end')
        for r in candidates:lb.insert('end',f"{pathlib.Path(r['archive']).name} | {r['name']} | {r['size']:,} bytes")
        if len(candidates)==1:lb.selection_set(0)
        status.set(f'找到 {len(candidates)} 筆；請選擇正確封包')
    def invalidate(*_):
        candidates.clear();lb.delete(0,'end');status.set('資源名稱已變更，請重新定位資源')
    name.trace_add('write',invalidate)
    def args():
        if not lb.curselection():raise ValueError('請選擇資源')
        r=candidates[lb.curselection()[0]]
        if r['name'].rsplit('/',1)[-1].casefold()!=name.get().strip().casefold() and r['name'].casefold()!=name.get().strip().casefold():raise ValueError('資源名稱已變更，請重新定位')
        paths=[pathlib.Path(v.get()) for v in (a,b)]
        if any(not p.is_file() or p.stat().st_size>MAX for p in paths):raise ValueError('請選擇有效 PAC')
        return r['archive'],r['name'],*(p.read_bytes() for p in paths)
    def diagnose():
        if not lb.curselection():return messagebox.showerror("錯誤","請選擇資源",parent=win)
        r=candidates[lb.curselection()[0]];inspect_window(app,r["archive"],r["name"])
    def check():
        try:plan(*args());status.set('索引及原始 PAC 比對通過，可建立實驗 CPK（尚未驗證遊戲載入）')
        except Exception as e:messagebox.showerror('檢查失敗',str(e),parent=win)
    def create():
        nonlocal running
        try:
            ar=args();plan(*ar);dest=filedialog.asksaveasfilename(parent=win,initialfile=pathlib.Path(ar[0]).stem+'_Xbox_test.cpk',defaultextension='.cpk')
            if not dest:return
            if pathlib.Path(dest).resolve().parent==pathlib.Path(ar[0]).resolve().parent:raise ValueError('請輸出至遊戲資料夾以外，避免被遊戲掃描')
            if not messagebox.askyesno('確認','建立完整 CPK 副本，可能需要大量磁碟空間。原始檔不修改。GTOC 相容性仍屬實驗，請勿直接覆蓋遊戲。',parent=win):return
            running=True
            for btn in buttons:btn.state(['disabled'])
            def worker():
                try:q.put(('done',build(*ar,dest,progress=lambda p:q.put(('progress',p)))))
                except Exception as e:q.put(('error',str(e)))
            threading.Thread(target=worker,daemon=True).start()
        except Exception as e:messagebox.showerror('錯誤',str(e),parent=win)
    bar=ttk.Frame(win);bar.pack(fill='x',padx=12);buttons=[]
    for label,fn in [('定位資源',locate),('替換前檢查',check),('建立實驗 CPK',create),('CPK 深度結構分析',diagnose)]:
        btn=ttk.Button(bar,text=label,command=fn);btn.pack(side='left');buttons.append(btn)
    ttk.Label(win,textvariable=status,wraplength=810).pack(pady=8)
    def poll():
        nonlocal running
        try:
            while True:
                k,v=q.get_nowait()
                if k=='progress':status.set(f'複製 CPK：{v:.1%}')
                else:
                    running=False
                    for btn in buttons:btn.state(['!disabled'])
                    status.set(v);(messagebox.showinfo if k=='done' else messagebox.showerror)('結果',v,parent=win)
        except queue.Empty:pass
        win.after(150,poll)
    win.protocol('WM_DELETE_WINDOW',lambda:None if running else win.destroy());locate();poll()
