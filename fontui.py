import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import io,csv,zipfile,json
from PIL import Image,ImageDraw,ImageFont,ImageTk
from fontprobe import inspect,private

def view(app,data,name):
    parts,markers,fonts,bitmap=inspect(data)
    win=tk.Toplevel(app.root);app.icon(win);win.title(name+' — PAC 資源與字型分析');win.geometry('960x700')
    tabs=ttk.Notebook(win);tabs.pack(fill='both',expand=True)
    info=ttk.Frame(tabs);tabs.add(info,text='資源標記 / BINA'); tree=ttk.Treeview(info,columns=('part','offset','size'),show='tree headings');tree.heading('#0',text='辨識標記（非完整資源索引）')
    for k in ('part','offset','size'):tree.heading(k,text=k);tree.column(k,width=110)
    sy=ttk.Scrollbar(info,command=tree.yview);tree.configure(yscrollcommand=sy.set);sy.pack(side='right',fill='y');tree.pack(fill='both',expand=True)
    for i,m in enumerate(markers):tree.insert('', 'end',iid=str(i),text=m['tag'],values=(m['part'],m['offset'],m['size'] or ''))
    def raw_export():
        if not tree.selection():return
        m=markers[int(tree.selection()[0])]; n=m['size']
        if not n:messagebox.showinfo('提示','只有已確認長度的 BINA 可單獨匯出',parent=win);return
        p=filedialog.asksaveasfilename(parent=win,initialfile='resource.bina');
        if p:open(p,'wb').write(parts[m['part']][m['offset']:m['offset']+n])
    ttk.Button(info,text='匯出選取 BINA',command=raw_export).pack(side='bottom')
    page=ttk.Frame(tabs);tabs.add(page,text='字元 / 私用區預覽');bar=ttk.Frame(page);bar.pack(fill='x'); choices=[f"SFNT {f['part']}:{f['offset']} ({len(f['cmap'])})" for f in fonts]+[f"TNFB {f['part']}:{f['offset']} ({len(f['codes'])})" for f in bitmap]; choice=ttk.Combobox(bar,values=choices,state='readonly',width=42);choice.pack(side='left'); only=tk.BooleanVar(value=True); idx=tk.IntVar(value=0); status=tk.StringVar(); label=ttk.Label(page);label.pack(fill='both',expand=True);ttk.Label(page,textvariable=status).pack()
    def render(reset=False):
        if reset:idx.set(0)
        i=choice.current()
        if i<0:status.set('未辨識支援的字型結構');return
        f=(fonts+bitmap)[i]; codes=sorted(f.get('cmap',f.get('codes',[])));codes=[c for c in codes if not only.get() or private(c)]; start=max(0,min(idx.get(),max(0,((len(codes)-1)//60)*60)));idx.set(start)
        im=Image.new('RGB',(840,480),'#302d3b');d=ImageDraw.Draw(im);small=ImageFont.load_default(); glyph=ImageFont.truetype(io.BytesIO(f['raw']),30) if 'raw' in f else None
        for j,c in enumerate(codes[start:start+60]):
            x=j%10*84;y=j//10*80;d.rectangle((x,y,x+83,y+79),outline='#514052');d.text((x+5,y+60),f'U+{c:04X}',font=small,fill='white')
            if glyph:d.text((x+42,y+28),chr(c),font=glyph,anchor='mm',fill='white')
        label.image=ImageTk.PhotoImage(im);label.configure(image=label.image);status.set(f'{len(codes)} 字元；{start+1 if codes else 0}–{min(start+60,len(codes))}；'+('原始輪廓預覽' if glyph else 'TNFB 字碼清單，座標尚未驗證'))
    ttk.Checkbutton(bar,text='只顯示私用區',variable=only,command=lambda:render(True)).pack(side='left');ttk.Button(bar,text='上一頁',command=lambda:(idx.set(idx.get()-60),render())).pack(side='left');ttk.Button(bar,text='下一頁',command=lambda:(idx.set(idx.get()+60),render())).pack(side='left');choice.bind('<<ComboboxSelected>>',lambda e:render(True))
    def report():
        p=filedialog.asksaveasfilename(parent=win,defaultextension='.zip',initialfile='PAC_font_report.zip')
        if not p:return
        with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('markers.json',json.dumps(markers,ensure_ascii=False,indent=2));z.writestr('parts.json',json.dumps({k:len(v) for k,v in parts.items()}))
            for i,f in enumerate(fonts+bitmap):
                s=io.StringIO();w=csv.writer(s);w.writerow(['codepoint','private_use','glyph']); cmap=f.get('cmap',{});
                for c in sorted(f.get('cmap',f.get('codes',[]))):w.writerow([f'U+{c:04X}',private(c),cmap.get(c,'')])
                z.writestr(f'font_{i}_codes.csv',s.getvalue())
        messagebox.showinfo('完成','已匯出分析報告（不含字型檔）',parent=win)
    ttk.Button(win,text='匯出字型分析 ZIP',command=report).pack(side='bottom',pady=5)
    if choices:choice.current(0);render()
