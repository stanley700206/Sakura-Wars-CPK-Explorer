import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import pathlib,threading,queue,csv,zipfile,io,collections,re
from cpk import scan,extract
KEY='button pad gamepad controller key icon hud ui glyph font input common menu prompt'
class App:
 def __init__(self,root):
    self.root=root; root.title('Sakura Wars CPK Explorer v0.1.0'); root.geometry('1050x700'); root.configure(bg='#242330'); self.rows=[]; self.shown=[]; self.errors=[]; self.q=queue.Queue(); self.busy=False
    style=ttk.Style(); style.theme_use('clam'); style.configure('.',background='#242330',foreground='#f2dce8',fieldbackground='#373343'); style.configure('Treeview',background='#302d3b',fieldbackground='#302d3b',foreground='white'); style.map('Treeview',background=[('selected','#a34e77')]); style.configure('TButton',background='#514052');
    ttk.Label(root,text='新櫻花大戰 CPK 資源探索工具',font=('Microsoft JhengHei',20,'bold')).pack(pady=12)
    bar=ttk.Frame(root); bar.pack(fill='x',padx=12); self.path=tk.StringVar(); ttk.Entry(bar,textvariable=self.path).pack(side='left',fill='x',expand=True); ttk.Button(bar,text='瀏覽',command=self.browse).pack(side='left'); self.go=ttk.Button(bar,text='掃描所有 CPK',command=self.start); self.go.pack(side='left')
    bar=ttk.Frame(root); bar.pack(fill='x',padx=12,pady=8); self.query=tk.StringVar(value=KEY); ttk.Entry(bar,textvariable=self.query).pack(side='left',fill='x',expand=True); ttk.Button(bar,text='搜尋（任一關鍵字）',command=self.filter).pack(side='left'); ttk.Button(bar,text='全部資源',command=lambda:self.preset('')).pack(side='left'); ttk.Button(bar,text='貼圖／字型',command=lambda:self.preset('.dds .gnf .gtf .png .fnt .font .tex')).pack(side='left')
    frame=ttk.Frame(root); frame.pack(fill='both',expand=True,padx=12); self.tree=ttk.Treeview(frame,columns=('archive','size','raw'),show='tree headings',selectmode='browse'); self.tree.heading('#0',text='資源路徑'); self.tree.column('#0',width=570); 
    for k,t in [('archive','封包'),('size','儲存大小'),('raw','原始大小')]: self.tree.heading(k,text=t); self.tree.column(k,width=120)
    scroll=ttk.Scrollbar(frame,command=self.tree.yview); self.tree.configure(yscrollcommand=scroll.set); scroll.pack(side='right',fill='y'); self.tree.pack(fill='both',expand=True)
    bar=ttk.Frame(root); bar.pack(fill='x',padx=12,pady=8); ttk.Button(bar,text='匯出分析報告 ZIP',command=self.report).pack(side='left'); ttk.Button(bar,text='取出選取資源',command=self.save).pack(side='left'); self.status=tk.StringVar(value='請選擇 CUSA13384 或 disk 資料夾'); ttk.Label(root,textvariable=self.status,wraplength=1000).pack(pady=5); ttk.Label(root,text='唯讀掃描｜不修改原始 CPK｜壓縮資源僅取出原始封包內容').pack(pady=6); root.after(100,self.poll)
 def browse(self):
    p=filedialog.askdirectory();
    if p:self.path.set(p)
 def start(self):
    if self.busy:return
    p=pathlib.Path(self.path.get()); p=p/'disk' if (p/'disk').is_dir() else p; files=sorted(p.glob('*.cpk'))
    if not files:messagebox.showerror('錯誤','找不到 CPK');return
    self.busy=True; self.go.state(['disabled']); self.rows=[]; self.errors=[]
    def worker():
        for f in files:
            self.q.put(('status','掃描 '+f.name))
            try:self.q.put(('rows',list(scan(f))))
            except Exception as e:self.q.put(('error',f'{f.name}: {e}'))
        self.q.put(('done',None))
    threading.Thread(target=worker,daemon=True).start()
 def poll(self):
    try:
        while True:
            k,v=self.q.get_nowait()
            if k=='status':self.status.set(v)
            elif k=='rows':self.rows.extend(v)
            elif k=='error':self.errors.append(v)
            else:self.busy=False;self.go.state(['!disabled']);self.filter()
    except queue.Empty:pass
    self.root.after(100,self.poll)
 def preset(self,q):self.query.set(q);self.filter()
 def matches(self,q):
    keys=q.lower().split();return [r for r in self.rows if not keys or any(k in r['name'].lower() for k in keys)]
 def filter(self):
    if self.busy:return
    self.tree.delete(*self.tree.get_children()); matches=self.matches(self.query.get()); self.shown=matches[:10000]
    for i,r in enumerate(self.shown):self.tree.insert('', 'end',iid=str(i),text=r['name'],values=(pathlib.Path(r['archive']).name,r['size'],r['raw']))
    self.status.set(f'共 {len(self.rows):,} 筆；符合 {len(matches):,} 筆；顯示前 {len(self.shown):,} 筆；錯誤 {len(self.errors)} 個（詳見報告）')
 def report(self):
    if self.busy:return
    p=filedialog.asksaveasfilename(defaultextension='.zip',initialfile='Sakura_CPK_Report.zip');
    if not p:return
    counts=collections.Counter(r['name'].casefold() for r in self.rows)
    def table(rows):
        s=io.StringIO(); w=csv.writer(s);w.writerow(['archive','name','offset','stored_size','extract_size','duplicate_count']);
        for r in rows:w.writerow([pathlib.Path(r['archive']).name,r['name'],r['offset'],r['size'],r['raw'],counts[r['name'].casefold()]])
        return s.getvalue().encode('utf-8-sig')
    try:
        with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('all_files.csv',table(self.rows));z.writestr('ui_candidates.csv',table(self.matches(KEY)));z.writestr('duplicates.csv',table(r for r in self.rows if counts[r['name'].casefold()]>1));z.writestr('scan.log',f'Entries: {len(self.rows)}\nErrors: {len(self.errors)}\n'+'\n'.join(self.errors))
        messagebox.showinfo('完成','報告已儲存')
    except Exception as e:messagebox.showerror('錯誤',str(e))
 def save(self):
    if self.busy or not self.tree.selection():return
    r=self.shown[int(self.tree.selection()[0])]; name=pathlib.PurePosixPath(r['name'].replace('\\','/')).name
    if r['size']!=r['raw']:name+='.compressed';messagebox.showinfo('提示','此資源可能已壓縮，將取出原始 payload，不會解壓縮。')
    p=filedialog.asksaveasfilename(initialfile=name)
    if not p:return
    try:extract(r,p);messagebox.showinfo('完成','已取出資源')
    except Exception as e:messagebox.showerror('錯誤',str(e))
if __name__=='__main__':App(tk.Tk()).root.mainloop()
