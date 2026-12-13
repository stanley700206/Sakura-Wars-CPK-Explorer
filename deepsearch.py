"""Read-only heuristic resource name search in decompressed PAC parts."""
import re, pathlib, csv, io, zipfile, threading, queue
from pac import unpack, MAX
from modtools import preferred
DEFAULT='button gamepad controller pad key icon glyph input prompt common font segafont ps4 xbox cross circle triangle square'
NAMES=re.compile(rb'(?<![A-Za-z0-9_./-])[A-Za-z_][A-Za-z0-9_./-]{2,127}\x00')
REF=re.compile(r'^(?:ref_|tex_|ui_|res|main_)|\.(?:dds|pac|swif|bfnt|fnt|gnf)(?:\.\d+)?$',re.I)

def inspect(data, keys, stop=lambda:False):
    keys=tuple(k.casefold() for k in keys if k)
    for part,b in unpack(data):
        # Skip large binary texture payloads: names before DDS and after its validated extent
        from pac import u
        ranges=[]; end=0
        for m in re.finditer(b'DDS ',b):
            p=m.start()
            if p<end or p+128>len(b) or u(b,p+4)!=124 or u(b,p+76)!=32:continue
            h,w=u(b,p+12),u(b,p+16); n=max(1,u(b,p+28)); fmt=b[p+84:p+88]; header=128
            if fmt==b'DX10' and p+148<=len(b) and u(b,p+128) in (98,99):fmt=b'BC7';header=148
            if fmt not in (b'DXT1',b'DXT3',b'DXT5',b'BC7') or not 0<w<=16384 or not 0<h<=16384 or n>16:continue
            size=header+sum(((max(1,w>>i)+3)//4)*((max(1,h>>i)+3)//4)*(8 if fmt==b'DXT1' else 16) for i in range(n))
            if p+size>len(b):continue
            ranges.append((end,p));end=p+size
        ranges.append((end,len(b)))
        for a,z in ranges:
            for m in NAMES.finditer(b,a,z):
                if stop():return
                name=m.group()[:-1].decode('ascii'); low=name.casefold(); hits=[k for k in keys if k in low]
                ref=bool(REF.search(name)); kind='keyword' if hits else 'reference candidate' if ref else 'name'
                if hits or ref or not keys:yield (part,m.start(),name,' '.join(hits),kind)

def scan_rows(rows,keys,stop,progress):
    for i,r in enumerate(rows,1):
        if stop():break
        archive=pathlib.Path(r['archive']).name; name=r['name'];progress(i,len(rows),name)
        try:
            if r['size']!=r['raw']:raise ValueError('CPK compressed payload unsupported')
            if not 0<r['size']<=MAX:raise ValueError('size outside supported range')
            with open(r['archive'],'rb') as f:f.seek(r['offset']);data=f.read(r['size'])
            if len(data)!=r['size']:raise ValueError('truncated payload')
            count=0
            for hit in inspect(data,keys,stop):
                yield ('hit',(archive,name,*hit));count+=1
                if count>=5000:yield ('error',f'{archive}/{name}: result limit 5000');break
            yield ('scanned', (archive,name))
        except Exception as e:yield ('error',f'{archive}/{name}: {e}')

def window(app):
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    if app.busy or not app.rows:messagebox.showinfo('提示','請先掃描所有 CPK');return
    win=tk.Toplevel(app.root);app.icon(win);win.title('v0.2.6 PAC 深度資源搜尋');win.geometry('1100x700')
    query=tk.StringVar(value=DEFAULT); scope=tk.StringVar(value='UI / 字型'); status=tk.StringVar(value='選擇範圍後開始搜尋'); priority=tk.BooleanVar(value=True)
    bar=ttk.Frame(win);bar.pack(fill='x');ttk.Entry(bar,textvariable=query).pack(side='left',fill='x',expand=True);ttk.Combobox(bar,textvariable=scope,values=['UI / 字型','全部 PAC','目前搜尋結果'],state='readonly',width=16).pack(side='left');ttk.Checkbutton(bar,text='更新優先',variable=priority).pack(side='left')
    buttons=ttk.Frame(win);buttons.pack(fill='x');ttk.Label(win,textvariable=status).pack(fill='x')
    frame=ttk.Frame(win);frame.pack(fill='both',expand=True);cols=('archive','pac','part','offset','name','hits','kind');tree=ttk.Treeview(frame,columns=cols,show='headings')
    for c,t,w in zip(cols,['CPK','PAC','區段','Offset','內部字串','命中關鍵字','類型'],[110,230,70,80,260,130,120]):tree.heading(c,text=t);tree.column(c,width=w,stretch=False)
    sy=ttk.Scrollbar(frame,command=tree.yview);sx=ttk.Scrollbar(frame,orient='horizontal',command=tree.xview);tree.configure(yscrollcommand=sy.set,xscrollcommand=sx.set);sy.pack(side='right',fill='y');sx.pack(side='bottom',fill='x');tree.pack(fill='both',expand=True)
    q=queue.Queue(maxsize=256);stop=threading.Event();hits=[];errors=[];scanned=[];running=False;closed=False;settings={}
    def send(k,v):
        while not stop.is_set():
            try:q.put((k,v),timeout=.1);return
            except queue.Full:pass
    def start():
        nonlocal running
        if running:return
        rows=[r for r in (app.shown if scope.get()=='目前搜尋結果' else app.rows) if r['name'].lower().endswith('.pac')]
        if scope.get()=='UI / 字型':rows=[r for r in rows if r['name'].lower().startswith(('ui/','bmpfont/','scalablefont/','hedgehog/font/'))]
        if priority.get():rows=preferred(rows)
        keys=query.get().split();settings.update(scope=scope.get(),keywords=query.get(),priority=priority.get(),total=len(rows));hits.clear();errors.clear();scanned.clear();tree.delete(*tree.get_children());stop.clear();running=True;go.state(['disabled']);export.state(['disabled'])
        def worker():
            try:
                for k,v in scan_rows(rows,keys,stop.is_set,lambda i,n,name:send('progress',f'{i}/{n} {name}')):send(k,v)
            finally:
                # Completion must arrive even after cancellation.
                while not closed:
                    try:q.put(('done',None),timeout=.1);break
                    except queue.Full:pass
        threading.Thread(target=worker,daemon=True).start()
    def save():
        p=filedialog.asksaveasfilename(defaultextension='.zip',initialfile='Sakura_Deep_Search_Report.zip',parent=win)
        if not p:return
        def table(header,rows):
            s=io.StringIO();w=csv.writer(s);w.writerow(header);w.writerows(rows);return s.getvalue().encode('utf-8-sig')
        try:
            with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED) as z:
                z.writestr('all_candidates.csv',table(cols,hits));z.writestr('button_candidates.csv',table(cols,(h for h in hits if h[5])));z.writestr('reference_candidates.csv',table(cols,(h for h in hits if REF.search(h[4]))));z.writestr('scanned.csv',table(cols[:2],scanned));z.writestr('scan.log',str(settings)+f'\nCancelled: {stop.is_set()}\nScanned: {len(scanned)}\nHits: {len(hits)}\nErrors: {len(errors)}\n'+'\n'.join(errors))
            messagebox.showinfo('完成','報告已儲存',parent=win)
        except Exception as e:messagebox.showerror('錯誤',str(e),parent=win)
    def poll():
        nonlocal running
        for _ in range(200):
            try:k,v=q.get_nowait()
            except queue.Empty:break
            if k=='hit':
                hits.append(v)
                if len(hits)<=10000:tree.insert('','end',values=v)
            elif k=='error':errors.append(v)
            elif k=='scanned':scanned.append(v)
            elif k=='progress':status.set(v)
            elif k=='done':running=False;go.state(['!disabled']);export.state(['!disabled']);status.set(f'{"已取消" if stop.is_set() else "完成"}：掃描 {len(scanned)}/{settings["total"]}，候選 {len(hits)}（畫面最多 10000），錯誤／略過 {len(errors)}')
        if not closed:win.after(50,poll)
    def close():
        nonlocal closed
        closed=True;stop.set();win.destroy()
    go=ttk.Button(buttons,text='開始深度搜尋',command=start);go.pack(side='left');ttk.Button(buttons,text='取消搜尋',command=stop.set).pack(side='left');export=ttk.Button(buttons,text='匯出深度分析 ZIP',command=save);export.pack(side='left');export.state(['disabled']);win.protocol('WM_DELETE_WINDOW',close);poll()
