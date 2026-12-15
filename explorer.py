import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import pathlib,threading,queue,csv,zipfile,io,collections,re
from cpk import scan,extract
from pac import textures,MAX
from PIL import Image,ImageTk,ImageDraw
from gallery import gallery
from deepsearch import window as deep_window
from fontui import view as font_view
from modtools import encode_png,rebuild,import_dds
from verify import verify
from upgradeui import window as upgrade_window
from patchui import window as patch_window
from inspectui import window as inspect_window
from buttontrace import test_atlas
from traceui import window as trace_window
from atlasbrowser import window as atlas_window
from globalbuttons import window as globalbuttons_window
from knownui import window as known_window
from regionedit import edit_dialog
from tutorial034 import window as tutorial_export
from controller import controller_atlas
from globalui import window as global_window
from commonprobe import window as common_window
from xbox import find_texconv,encode_bc7,xbox_atlas
import sys
KEY='button pad gamepad controller key icon hud ui glyph font input common menu prompt'
class App:
 def __init__(self,root):
    self.root=root;
    try: root.iconbitmap(str(pathlib.Path(getattr(sys,'_MEIPASS',pathlib.Path(__file__).parent))/'sakura.ico'))
    except tk.TclError: pass
    root.title('Sakura Wars CPK Explorer v0.4.2'); root.geometry('980x620'); root.minsize(760,480); root.configure(bg='#242330'); self.rows=[]; self.shown=[]; self.errors=[]; self.q=queue.Queue(); self.busy=False
    style=ttk.Style(); style.theme_use('clam'); style.configure('.',background='#242330',foreground='#f2dce8',fieldbackground='#373343'); style.configure('Treeview',background='#302d3b',fieldbackground='#302d3b',foreground='white'); style.map('Treeview',background=[('selected','#a34e77')]); style.configure('TButton',background='#514052'); style.map('TCombobox',fieldbackground=[('readonly','#373343')],foreground=[('readonly','white')]);
    style.configure('TNotebook',background='#242330',bordercolor='#514052',tabmargins=(0,0,0,0))
    style.configure('TNotebook.Tab',background='#373744',foreground='#e1e1e8',font=('Microsoft JhengHei',11),padding=(6,4,6,2),bordercolor='#514052',lightcolor='#373744',darkcolor='#373744',focuscolor='#e1e1e8')
    style.map('TNotebook.Tab',padding=[('selected',(6,4,6,2)),('!selected',(6,4,6,2))],background=[('selected','#70546e'),('active','#514052'),('!selected','#373744')],foreground=[('selected','#ffffff'),('active','#ffffff'),('!selected','#e1e1e8')],lightcolor=[('selected','#70546e'),('active','#514052')],darkcolor=[('selected','#70546e'),('active','#514052')])
    ttk.Label(root,text='新櫻花大戰 CPK 資源探索工具',font=('Microsoft JhengHei',20,'bold')).pack(pady=12)
    bar=ttk.Frame(root); bar.pack(fill='x',padx=12); self.path=tk.StringVar(); ttk.Entry(bar,textvariable=self.path).pack(side='left',fill='x',expand=True); ttk.Button(bar,text='瀏覽',command=self.browse).pack(side='left'); self.go=ttk.Button(bar,text='掃描所有 CPK',command=self.start); self.go.pack(side='left')
    tabs=ttk.Notebook(root);tabs.pack(fill='both',expand=True,padx=12,pady=10)
    install,res,tutorial,advanced=[ttk.Frame(tabs,padding=10) for _ in range(4)]
    for page,label in zip((install,res,tutorial,advanced),('Xbox 安裝','資源管理','教學圖片','進階工具')):tabs.add(page,text=label)
    self.go.pack_forget()
    from upgradeui import window as installer
    installer(self,install)
    bar=ttk.Frame(res);bar.pack(fill='x');self.query=tk.StringVar(value='');ttk.Entry(bar,textvariable=self.query).pack(side='left',fill='x',expand=True)
    ttk.Button(bar,text='搜尋',command=self.filter).pack(side='left');ttk.Button(bar,text='全部',command=lambda:self.preset('')).pack(side='left');self.go=ttk.Button(bar,text='掃描 CPK',command=self.start);self.go.pack(side='left')
    frame=ttk.Frame(res);frame.pack(fill='both',expand=True,pady=8);self.tree=ttk.Treeview(frame,columns=('archive','size','raw'),show='tree headings',selectmode='browse');self.tree.heading('#0',text='資源路徑');self.tree.column('#0',width=420)
    for k,t in [('archive','封包'),('size','儲存大小'),('raw','原始大小')]:self.tree.heading(k,text=t);self.tree.column(k,width=100)
    scroll=ttk.Scrollbar(frame,command=self.tree.yview);self.tree.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');self.tree.pack(fill='both',expand=True)
    def buttons(parent,items):
        for i,(label,fn) in enumerate(items):ttk.Button(parent,text=label,command=fn).grid(row=i//2,column=i%2,sticky='ew',padx=4,pady=4)
        for i in range(2):parent.columnconfigure(i,weight=1)
    controls=ttk.Frame(res);controls.pack(fill='x');buttons(controls,[('取出資源',self.save),('瀏覽／編輯選取 PAC',self.open_selected),('開啟 PAC',self.open_pac),('批次貼圖總覽',lambda:gallery(self) if not self.busy else None),('安全資源替換（另存 CPK）',lambda:patch_window(self))])
    self.priority=tk.BooleanVar(value=True)
    ttk.Label(tutorial,text='教學圖片管理｜先於資源管理掃描 CPK').pack(pady=8)
    controls=ttk.Frame(tutorial);controls.pack(fill='x');buttons(controls,[('瀏覽教學貼圖',lambda:atlas_window(self,'tuto_')),('匯出教學 PAC ZIP',lambda:tutorial_export(self)),('開啟 PAC 編輯器',self.open_pac),('修正目標與待確認清單',lambda:__import__('upgradeui').audit_window(self))])
    ttk.Label(advanced,text='研究與維護工具（一般安裝不需要）').pack(pady=8)
    controls=ttk.Frame(advanced);controls.pack(fill='x');buttons(controls,[('CPK 結構分析',lambda:inspect_window(self)),('PAC 深度搜尋',lambda:deep_window(self)),('PAC 字型分析',lambda:self.analyze(False)),('全遊戲貼圖索引',lambda:atlas_window(self)),('匯出分析報告',self.report),('已知資源／多資源',lambda:known_window(self))])
    self.status=tk.StringVar(value='請選擇 CUSA13384 或 disk 資料夾');ttk.Label(root,textvariable=self.status,wraplength=1000).pack(pady=5);root.after(100,self.poll);self.tree.bind('<Double-1>',lambda e:self.open_selected())
 def icon(self,win):
    try:win.iconbitmap(str(pathlib.Path(getattr(sys,"_MEIPASS",pathlib.Path(__file__).parent))/"sakura.ico"))
    except tk.TclError:pass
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
 def open_selected(self):
    if self.busy or not self.tree.selection():return
    r=self.shown[int(self.tree.selection()[0])]
    if not r['name'].lower().endswith('.pac') or r['size']!=r['raw'] or r['size']>MAX:
        messagebox.showerror('提示','僅支援未經 CPK 壓縮且小於 256 MiB 的 PAC');return
    try:
        with open(r['archive'],'rb') as f:f.seek(r['offset']);b=f.read(r['size'])
        self.pac_view(b,pathlib.PurePosixPath(r['name']).name)
    except Exception as e:messagebox.showerror('PAC 解析失敗',str(e))
 def open_pac(self):
    p=filedialog.askopenfilename(filetypes=[('PAC','*.pac'),('All','*.*')])
    if not p:return
    try:
        if pathlib.Path(p).stat().st_size>MAX:raise ValueError('PAC 超過 256 MiB')
        self.pac_view(pathlib.Path(p).read_bytes(),pathlib.Path(p).name)
    except Exception as e:messagebox.showerror('PAC 解析失敗',str(e))
 def analyze(self,selected):
    if self.busy:return
    try:
        if selected:
            if not self.tree.selection():return
            r=self.shown[int(self.tree.selection()[0])]
            if r['size']!=r['raw'] or r['size']>MAX:raise ValueError('不支援 CPK 壓縮或過大資源')
            with open(r['archive'],'rb') as f:f.seek(r['offset']);b=f.read(r['size'])
            name=r['name']
        else:
            p=filedialog.askopenfilename(filetypes=[('PAC','*.pac')]);
            if not p:return
            p=pathlib.Path(p)
            if p.stat().st_size>MAX:raise ValueError('PAC 過大')
            b=p.read_bytes();name=p.name
        font_view(self,b,name)
    except Exception as e:messagebox.showerror('分析失敗',str(e))
 def pac_view(self,b,name,offset=None):
    items=list(textures(b))
    win=tk.Toplevel(self.root);self.icon(win);win.title(name+' — DDS 貼圖');win.geometry('900x620')
    bar=ttk.Frame(win);bar.pack(fill='x'); status=tk.StringVar(value=f'{len(items)} 張 DDS；以解壓後區塊及偏移識別；BC7 支援 texconv 編碼（需外部工具）')
    ttk.Label(win,textvariable=status).pack(side='bottom',fill='x')
    body=ttk.Frame(win);body.pack(fill='both',expand=True)
    lb=tk.Listbox(body,width=35,exportselection=False,bg="#302d3b",fg="white",selectbackground="#a34e77");lb.pack(side='left',fill='y')
    canvas=tk.Canvas(body,bg='#555555'); sy=ttk.Scrollbar(body,orient='vertical',command=canvas.yview);sy.pack(side='right',fill='y'); sx=ttk.Scrollbar(body,orient='horizontal',command=canvas.xview);sx.pack(side='bottom',fill='x');canvas.configure(yscrollcommand=sy.set,xscrollcommand=sx.set);canvas.pack(fill='both',expand=True)
    zoom=tk.StringVar(value='50%')
    def selected():return items[lb.curselection()[0]] if lb.curselection() else None
    def show(*args):
        t=selected()
        if not t:return
        im=t['image']; z=int(zoom.get()[:-1])/100; im=im.resize((max(1,int(im.width*z)),max(1,int(im.height*z))))
        bg=Image.new('RGBA',im.size,'#666666'); draw=ImageDraw.Draw(bg)
        for y in range(0,im.height,16):
            for x in range(0,im.width,16):
                if (x//16+y//16)%2:draw.rectangle((x,y,x+15,y+15),fill='#999999')
        bg.alpha_composite(im);canvas.photo=ImageTk.PhotoImage(bg);canvas.delete('all');canvas.create_image(0,0,anchor='nw',image=canvas.photo);canvas.configure(scrollregion=(0,0,im.width,im.height))
    def save(fmt):
        t=selected()
        if not t:return
        p=filedialog.asksaveasfilename(parent=win,initialfile=f'{name}_{t["part"]}_{t["offset"]}.{fmt}',defaultextension='.'+fmt)
        if p:
            try:
                with open(p,'xb') as f:
                    if fmt=='dds':f.write(t['data'])
                    else:t['image'].save(f,format='PNG')
            except Exception as e:messagebox.showerror('匯出失敗',str(e),parent=win)
    def report():
        p=filedialog.asksaveasfilename(parent=win,initialfile=name+'_textures.zip',defaultextension='.zip')
        if not p:return
        try:
            with zipfile.ZipFile(p,'x',zipfile.ZIP_DEFLATED) as z:
                for t in items:
                    s=io.BytesIO();t['image'].save(s,format='PNG');z.writestr(f'{t["part"]}_{t["offset"]}.png',s.getvalue())
                z.writestr('textures.txt','\n'.join(f'{t["part"]} {t["offset"]} {t["width"]}x{t["height"]} {t["format"]}' for t in items))
        except Exception as e:messagebox.showerror('匯出失敗',str(e),parent=win)
    def replace(auto=False, edited=None):
        t=selected()
        if not t:return
        p=None if auto or edited is not None else filedialog.askopenfilename(parent=win,filetypes=[('PNG / DDS','*.png *.dds'),('PNG','*.png'),('DDS','*.dds')])
        if not auto and edited is None and not p:return
        try:
            if auto is True and not name.lower().endswith('ui_bt_sol_01_zh.pac'):raise ValueError('請開啟原始 ui_bt_sol_01_zh.pac')
            if (auto=="test" or edited is not None) and t["format"] in ("DXT1","DXT5"):
                import tempfile
                with tempfile.TemporaryDirectory() as tmp:
                    testpath=pathlib.Path(tmp)/"test.png";(edited if edited is not None else test_atlas(t)).save(testpath);d=encode_png(testpath,t)
            elif auto or edited is not None or (t['format']=='BC7' and not p.lower().endswith('.dds')):
                exe=find_texconv() or filedialog.askopenfilename(parent=win,title='選擇 Microsoft DirectXTex texconv.exe',filetypes=[('texconv','texconv.exe')])
                if not exe:return
                d=encode_bc7(edited if edited is not None else test_atlas(t) if auto=="test" else xbox_atlas(t) if auto else Image.open(p),t,exe)
            else:d=import_dds(p,t) if p.lower().endswith('.dds') else encode_png(p,t)
            preview=tk.Toplevel(win);self.icon(preview);preview.title('替換前後比較');preview.transient(win)
            for label,im in [('原始',t['image']),('重新編碼後',Image.open(io.BytesIO(d)).convert('RGBA'))]:
                im=im.copy();im.thumbnail((440,440));frame=ttk.Frame(preview);frame.pack(side='left',padx=8,pady=8);ttk.Label(frame,text=label).pack();photo=ImageTk.PhotoImage(im);w=ttk.Label(frame,image=photo);w.image=photo;w.pack()
            preview.update_idletasks()
            proceed=messagebox.askyesno('確認','是否建立實驗 PAC？不修改原始檔案。',parent=preview);preview.destroy()
            if not proceed:return
            result=rebuild(b,t,d)
            audit=verify(b,result,t,d)
            dest=filedialog.asksaveasfilename(parent=win,initialfile=name+'.modified.pac',defaultextension='.pac')
            if dest:
                paths=[pathlib.Path(dest),pathlib.Path(dest+'.original.bak'),pathlib.Path(dest+'.verify.txt')]
                created=[]
                try:
                    for path,data in zip(paths,[result,b,audit.encode('utf-8-sig')]):
                        with path.open('xb') as f:
                            created.append(path);f.write(data)
                except Exception:
                    for path in created:path.unlink(missing_ok=True)
                    raise
                messagebox.showinfo('完成',audit,parent=win)
        except Exception as e:messagebox.showerror('替換失敗',str(e),parent=win)
    def preset_controller():
        try:
            if name.lower()!='ui_option_zh.pac' or not selected():raise ValueError('請選取設定選單手把 DDS')
            replace(edited=controller_atlas(selected()))
        except Exception as e:messagebox.showerror('錯誤',str(e),parent=win)
    ttk.Button(bar,text='Xbox 手把預設',command=preset_controller).pack(side='left')
    ttk.Button(bar,text='區域 Xbox 編輯',command=lambda:edit_dialog(win,selected()['image'],lambda im:replace(edited=im)) if selected() else None).pack(side='left')
    ttk.Button(bar,text='醒目 TEST 貼圖',command=lambda:replace('test')).pack(side='left')
    ttk.Button(bar,text='Xbox 按鍵實驗',command=lambda:replace(True)).pack(side='left')
    ttk.Button(bar,text='PNG／DDS 替換',command=replace).pack(side='left')
    ttk.Button(bar,text='匯出 DDS',command=lambda:save('dds')).pack(side='left');ttk.Button(bar,text='匯出 PNG',command=lambda:save('png')).pack(side='left');ttk.Button(bar,text='全部 PNG ZIP',command=report).pack(side='left'); combo=ttk.Combobox(bar,textvariable=zoom,values=['25%','50%','100%','200%'],state='readonly',width=7);combo.pack(side='left');combo.bind('<<ComboboxSelected>>',show)
    for t in items:lb.insert('end',f'{t["part"]}:{t["offset"]} {t["width"]}x{t["height"]} {t["format"]}')
    lb.bind('<<ListboxSelect>>',show)
    if items:
        idx=next((i for i,t in enumerate(items) if t['offset']==offset and t['part']=='split000'),0);lb.selection_set(idx);lb.see(idx);show()
if __name__=='__main__':App(tk.Tk()).root.mainloop()
