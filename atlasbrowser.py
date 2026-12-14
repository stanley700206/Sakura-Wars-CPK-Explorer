"""Read-only paginated texture browser, session cache and portable reports."""
import io,csv,zipfile,threading,queue
from pathlib import Path
from PIL import Image,ImageTk,ImageDraw
from buttontrace import read
from fullindex import pool as all_pacs,evidence,channel
from pac import textures

def priority(r):
    n=r['name'].lower()
    return (0 if 'font' in n else 1 if any(x in n for x in ('guide','pause','hud','cmn','ope','icon')) else 2,n,r['archive'])

def collect(rows,stop,emit):
    pool=sorted(all_pacs(rows),key=priority)
    for i,r in enumerate(pool):
        if stop():break
        emit('progress',f'{i+1}/{len(pool)} {r["name"]}')
        try:
            raw=read(r)
            for t in textures(raw):
                if stop():break
                im=t['image'].copy();im.thumbnail((768,768));buf=io.BytesIO();im.save(buf,format='PNG')
                emit('item',dict(row=r,part=t['part'],offset=t['offset'],width=t['width'],height=t['height'],format=t['format'],png=buf.getvalue()))
            if not stop():
                for hit in (evidence(raw,stop) if raw.startswith(b'PACx402L') else ()):emit('evidence',(r['archive'],r['name'],*hit))
                emit('scanned',(r['archive'],r['name']))
        except Exception as e:emit('error',f'{r["archive"]}::{r["name"]}: {e}')

def filtered(records,query,limit,marked,only):
    return [i for i,t in enumerate(records) if all(s in (t['row']['name']+' '+t['row']['archive']).casefold() for s in query.casefold().split()) and (not limit or max(t['width'],t['height'])<=limit) and (not only or i in marked)]

def composite(im,bg):
    im=im.convert('RGBA'); base=Image.new('RGBA',im.size,'white' if bg=='白' else '#202020')
    if bg=='棋盤':
        d=ImageDraw.Draw(base)
        for y in range(0,im.height,12):
            for x in range(0,im.width,12):
                if (x//12+y//12)%2:d.rectangle((x,y,x+11,y+11),fill='#aaaaaa')
    return Image.alpha_composite(base,im).convert('RGB')

def export(path,records,marked,errors,cancelled,hits=(),scanned=()):
    with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
        s=io.StringIO();w=csv.writer(s);w.writerow(['archive','resource','cpk_offset','part','offset','width','height','format','marked','png'])
        for i,t in enumerate(records):
            n=f'thumbnails/{i:04}.png';r=t['row'];z.writestr(n,t['png']);w.writerow([r['archive'],r['name'],r['offset'],t['part'],t['offset'],t['width'],t['height'],t['format'],i in marked,n])
        e=io.StringIO();ew=csv.writer(e);ew.writerow(['archive','resource','part','offset','kind','value']);ew.writerows(hits);z.writestr('evidence.csv',e.getvalue().encode('utf-8-sig'))
        e=io.StringIO();ew=csv.writer(e);ew.writerow(['archive','resource']);ew.writerows(scanned);z.writestr('scanned.csv',e.getvalue().encode('utf-8-sig'))
        z.writestr('manifest.csv',s.getvalue().encode('utf-8-sig'));z.writestr('summary.txt',f'Textures: {len(records)}\nMarked: {len(marked)}\nCancelled: {cancelled}\nErrors: {len(errors)}\n'+'\n'.join(errors))

def window(app,scope=None):
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    if app.busy or not app.rows:return messagebox.showinfo('提示','請先掃描所有 CPK')
    win=tk.Toplevel(app.root);app.icon(win);win.title('v0.3.2 全遊戲貼圖索引');win.geometry('1100x780')
    records=[];hits=[];scanned=[];marked=set();errors=list(app.errors);photos=[];q=queue.Queue(16);stop=threading.Event();closed=threading.Event();running=False;page=0
    query=tk.StringVar();scanquery=tk.StringVar(value=scope or '');size=tk.StringVar(value='全部');bg=tk.StringVar(value='棋盤');only=tk.BooleanVar();mode=tk.StringVar(value='RGBA');status=tk.StringVar(value='按下產生縮圖');paging=tk.StringVar()
    bar=ttk.Frame(win);bar.pack(fill='x');ttk.Label(bar,text='搜尋 PAC / CPK').pack(side='left');ttk.Entry(bar,textvariable=query,width=28).pack(side='left');ttk.Combobox(bar,textvariable=size,values=['全部','128','256','512','1024','2048'],width=8,state='readonly').pack(side='left');ttk.Combobox(bar,textvariable=bg,values=['棋盤','黑','白'],width=6,state='readonly').pack(side='left');ttk.Checkbutton(bar,text='只顯示標記',variable=only).pack(side='left')
    ttk.Combobox(bar,textvariable=mode,values=['RGBA','RGB','R','G','B','A'],width=6,state='readonly').pack(side='left')
    scopebar=ttk.Frame(win);scopebar.pack(fill='x');ttk.Label(scopebar,text='掃描範圍（任一關鍵字，空白=全部）').pack(side='left');ttk.Entry(scopebar,textvariable=scanquery).pack(side='left',fill='x',expand=True);controls=ttk.Frame(win);controls.pack(fill='x');ttk.Label(win,textvariable=status).pack(fill='x');frame=ttk.Frame(win);frame.pack(fill='both',expand=True)
    def preview(i):
        t=records[i];r=t['row']
        try:
            im=next(x['image'] for x in textures(read(r)) if x['part']==t['part'] and x['offset']==t['offset'])
            p=tk.Toplevel(win);p.title(r['name']);p.geometry('950x700');b=ttk.Frame(p);b.pack(fill='x');ttk.Label(b,text=f'{t["part"]}:{t["offset"]}  {im.width}×{im.height}').pack(side='left');ttk.Button(b,text='開啟 PAC 編輯器',command=lambda:app.pac_view(read(r),Path(r['name']).name)).pack(side='right');c=tk.Canvas(p);sy=ttk.Scrollbar(p,command=c.yview);sx=ttk.Scrollbar(p,orient='horizontal',command=c.xview);c.configure(yscrollcommand=sy.set,xscrollcommand=sx.set);sy.pack(side='right',fill='y');sx.pack(side='bottom',fill='x');c.pack(fill='both',expand=True)
            zoom=tk.StringVar(value='100');ttk.Combobox(b,textvariable=zoom,values=['50','100','200','400'],width=6,state='readonly').pack(side='right')
            def redraw(*_):
                k=int(zoom.get())/100
                if im.width*im.height*k*k>64000000:return messagebox.showwarning("提示","放大尺寸過大",parent=p)
                v=im.resize((max(1,int(im.width*k)),max(1,int(im.height*k))),Image.Resampling.NEAREST) if k!=1 else im
                if v.width*v.height>64000000:return messagebox.showwarning('提示','放大尺寸過大',parent=p)
                c.photo=ImageTk.PhotoImage(composite(channel(v,mode.get()),bg.get()));c.delete('all');c.create_image(0,0,image=c.photo,anchor='nw');c.configure(scrollregion=(0,0,v.width,v.height))
            zoom.trace_add('write',redraw);redraw()
            def extract_pac():
                dest=filedialog.asksaveasfilename(parent=p,initialfile=Path(r['name']).name)
                if dest:
                    try:
                        with open(dest,'xb') as f:f.write(read(r))
                    except Exception as e:messagebox.showerror('擷取失敗',str(e),parent=p)
            ttk.Button(b,text='擷取 PAC',command=extract_pac).pack(side='right')
        except Exception as e:messagebox.showerror('預覽失敗',str(e),parent=win)
    def render(*_):
        nonlocal page
        ids=filtered(records,query.get(),0 if size.get()=='全部' else int(size.get()),marked,only.get());page=max(0,min(page,max(0,(len(ids)-1)//12)));paging.set(f'{page+1}/{max(1,(len(ids)+11)//12)} 頁｜{len(ids)} 張｜標記 {len(marked)}')
        for w in frame.winfo_children():w.destroy()
        photos.clear()
        for j,i in enumerate(ids[page*12:page*12+12]):
            t=records[i];im=Image.open(io.BytesIO(t['png']));im.thumbnail((230,145));ph=ImageTk.PhotoImage(composite(channel(im,mode.get()),bg.get()));photos.append(ph);f=ttk.Frame(frame);f.grid(row=j//4,column=j%4,padx=3,pady=3,sticky='nsew');ttk.Button(f,image=ph,command=lambda i=i:preview(i)).pack();ttk.Label(f,text=Path(t['row']['name']).name,wraplength=240).pack();ttk.Label(f,text=f'{t["width"]}×{t["height"]} | {t["part"]}:{t["offset"]}').pack();v=tk.BooleanVar(value=i in marked)
            def mark(i=i,v=v):
                if v.get():marked.add(i)
                else:marked.discard(i)
                render()
            cb=ttk.Checkbutton(f,text='標記候選',variable=v,command=mark);cb.var=v;cb.pack()
    def move(n):
        nonlocal page
        page+=n;render()
    def send(k,v):
        while not closed.is_set():
            try:q.put((k,v),timeout=.1);return
            except queue.Full:pass
    def start():
        nonlocal running
        if running:return
        records.clear();hits.clear();scanned.clear();marked.clear();errors[:]=app.errors;stop.clear();running=True;go.state(['disabled']);save.state(['disabled']);small.state(['disabled']);render();keys=scanquery.get().casefold().split();rows=[r for r in app.rows if not keys or any(k in r['name'].casefold() for k in keys)]
        def work():
            try:collect(rows,stop.is_set,send)
            finally:send('done',None)
        threading.Thread(target=work,daemon=True).start()
    def save_report(marked_only=False):
        if marked_only and not marked:return messagebox.showinfo("提示","請先標記候選",parent=win)
        p=filedialog.asksaveasfilename(parent=win,initialfile='Sakura_Marked_Textures.zip' if marked_only else 'Sakura_Full_Texture_Index.zip',defaultextension='.zip')
        if p:
            try:
                if marked_only:
                    selected=[records[i] for i in sorted(marked)];export(p,selected,set(range(len(selected))),errors,stop.is_set())
                else:export(p,records,marked,errors,stop.is_set(),hits,scanned)
                messagebox.showinfo('完成','已匯出全部縮圖與索引',parent=win)
            except Exception as e:messagebox.showerror('錯誤',str(e),parent=win)
    go=ttk.Button(controls,text='產生縮圖',command=start);go.pack(side='left');ttk.Button(controls,text='停止',command=stop.set).pack(side='left');save=ttk.Button(controls,text='匯出縮圖 ZIP',command=save_report,state='disabled');save.pack(side='left');small=ttk.Button(controls,text='僅匯出標記 ZIP',command=lambda:save_report(True),state='disabled');small.pack(side='left');ttk.Button(controls,text='上一頁',command=lambda:move(-1)).pack(side='left');ttk.Button(controls,text='下一頁',command=lambda:move(1)).pack(side='left');ttk.Label(controls,textvariable=paging).pack(side='left')
    for v in (query,size,bg,only,mode):v.trace_add('write',render)
    def poll():
        nonlocal running
        changed=False
        for _ in range(20):
            try:k,v=q.get_nowait()
            except queue.Empty:break
            if k=='item':records.append(v);changed=True
            elif k=='evidence':hits.append(v)
            elif k=='scanned':scanned.append(v)
            elif k=='error':errors.append(v)
            elif k=='progress':status.set(v)
            else:running=False;go.state(['!disabled']);save.state(['!disabled']);small.state(['!disabled']);status.set(f'{"已停止" if stop.is_set() else "完成"}：{len(records)} 張，錯誤 {len(errors)}');changed=True
        if changed:render()
        win.after(100,poll)
    def close():closed.set();stop.set();win.destroy()
    win.protocol('WM_DELETE_WINDOW',close);poll()
