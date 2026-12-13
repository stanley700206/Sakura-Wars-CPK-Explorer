"""Pixel-coordinate atlas editor; changes are confined to selected rectangles before encoding."""
from PIL import Image, ImageDraw, ImageFont
from xbox import button_font
COLORS={'A':'#55d477','B':'#f05b65','X':'#57aaff','Y':'#f5d34f','LB':'white','RB':'white','LT':'white','RT':'white'}
def apply_region(im,box,label=None,png=None,preserve=True):
    x,y,r,b=box
    if not (0<=x<r<=im.width and 0<=y<b<=im.height):raise ValueError('框選範圍無效')
    size=(r-x,b-y); old=im.crop(box).convert('RGBA')
    if png is not None:
        layer=png.convert('RGBA');ratio=min(size[0]/layer.width,size[1]/layer.height);layer=layer.resize((max(1,round(layer.width*ratio)),max(1,round(layer.height*ratio))),Image.Resampling.LANCZOS);out=Image.new('RGBA',size);out.alpha_composite(layer,((size[0]-layer.width)//2,(size[1]-layer.height)//2))
    else:
        if label not in COLORS:raise ValueError('未知按鍵')
        w,h=size;out=Image.new('RGBA',(w*4,h*4));d=ImageDraw.Draw(out);margin=max(1,min(w,h)//12)*4
        d.rounded_rectangle((margin,margin,w*4-margin-1,h*4-margin-1),radius=max(1,min(w,h)* (2 if len(label)==1 else 1)),fill='#171a20',outline=COLORS[label],width=max(1,margin//2))
        f=button_font();f=f.font_variant(size=max(1,int(min(h*2.4,w*3/len(label))))) if hasattr(f,'font_variant') else f
        d.text((w*2,h*2),label,font=f,fill=COLORS[label],anchor='mm');out=out.resize(size,Image.Resampling.LANCZOS)
    if preserve:
        from PIL import ImageChops
        out.putalpha(ImageChops.multiply(out.getchannel('A'),old.getchannel('A')))
    result=im.copy().convert('RGBA');result.paste(out,(x,y));return result

def edit_dialog(parent,original,callback):
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    from PIL import ImageTk
    win=tk.Toplevel(parent);win.transient(parent);win.grab_set();win.title('Xbox 區域編輯器');win.geometry('1000x680')
    im=original.convert('RGBA'); history=[]; box=None; start=None; scale=min(1,900/im.width,480/im.height)
    bar=ttk.Frame(win);bar.pack(fill='x');label=tk.StringVar(value='A');preserve=tk.BooleanVar(value=True);status=tk.StringVar(value='拖曳框選按鍵區域，再套用')
    ttk.Combobox(bar,textvariable=label,values=list(COLORS)+['測試標記'],state='readonly',width=5).pack(side='left');ttk.Checkbutton(bar,text='保留原透明遮罩',variable=preserve).pack(side='left')
    zoom=tk.StringVar(value='適合視窗'); ttk.Combobox(bar,textvariable=zoom,values=['適合視窗','100%','200%','400%'],width=10,state='readonly').pack(side='left'); body=ttk.Frame(win);body.pack(fill='both',expand=True);canvas=tk.Canvas(body,bg='#666666');sy=ttk.Scrollbar(body,command=canvas.yview);sx=ttk.Scrollbar(body,orient='horizontal',command=canvas.xview);sy.pack(side='right',fill='y');sx.pack(side='bottom',fill='x');canvas.configure(xscrollcommand=sx.set,yscrollcommand=sy.set);canvas.pack(fill='both',expand=True);ttk.Label(win,textvariable=status).pack(fill='x')
    def show():
        nonlocal scale
        scale=min(1,900/im.width,480/im.height) if zoom.get()=='適合視窗' else int(zoom.get()[:-1])/100
        if im.width*im.height*scale*scale>64000000:
            zoom.set('適合視窗');return
        bg=Image.new('RGBA',im.size,'#777777');bg.alpha_composite(im);bg=bg.resize((max(1,round(im.width*scale)),max(1,round(im.height*scale))));canvas.photo=ImageTk.PhotoImage(bg);canvas.delete('all');canvas.create_image(0,0,image=canvas.photo,anchor='nw');canvas.configure(scrollregion=(0,0,bg.width,bg.height))
        if box:canvas.create_rectangle(*(v*scale for v in box),outline='yellow',width=2)
    def down(e):
        nonlocal start
        start=(canvas.canvasx(e.x),canvas.canvasy(e.y))
    def drag(e):
        nonlocal box
        if start is None:return
        x,y=start;ex,ey=canvas.canvasx(e.x),canvas.canvasy(e.y);box=(max(0,min(im.width,round(min(x,ex)/scale))),max(0,min(im.height,round(min(y,ey)/scale))),max(0,min(im.width,round(max(x,ex)/scale))),max(0,min(im.height,round(max(y,ey)/scale))));show();status.set(str(box))
    def apply(png=None):
        nonlocal im
        try:
            if box is None:raise ValueError('請先框選')
            from globalui import marker
            new=marker(im,box) if label.get()=='測試標記' and png is None else apply_region(im,box,label.get(),png,preserve.get());history.append(im);im=new;show()
        except Exception as e:messagebox.showerror('錯誤',str(e),parent=win)
    def import_png():
        p=filedialog.askopenfilename(parent=win,filetypes=[('PNG','*.png')]);
        if p:
            with Image.open(p) as img:apply(img.copy())
    def undo():
        nonlocal im
        if history:im=history.pop();show()
    def finish():
        if history:win.destroy();callback(im)
    for text,fn in [('套用按鍵',apply),('匯入區域 PNG',import_png),('復原',undo),('編碼並另存 PAC',finish)]:ttk.Button(bar,text=text,command=fn).pack(side='left')
    zoom.trace_add('write',lambda *_:show());canvas.bind('<Button-1>',down);canvas.bind('<B1-Motion>',drag);canvas.bind('<ButtonRelease-1>',drag);show()
