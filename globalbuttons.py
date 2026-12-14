"""Known global button textures; BC7 mode 6 encoder, no external executable."""
import io, hashlib
from PIL import Image, ImageDraw, ImageFont
from pac import textures,unpack
from modtools import rebuild
# Explicit offsets from the two inspected resource layouts.
BASE=[7440,10736,14032,17328,51648,57888,64128,75968,82208,106560,108320,110080,111840,130400,132160,133920,135680,137440]
LABELS=['B','A','Y','X','LB','LT','MENU','RB','RT']*2
COLORS={'B':'#ff6577','A':'#63e487','Y':'#ffdb55','X':'#64baff'}
W=[0,4,9,13,17,21,26,30,34,38,43,47,51,55,60,64]
def bc7(im):
    im=im.convert('RGBA'); out=bytearray(); px=im.load()
    for y in range(0,im.height,4):
      for x in range(0,im.width,4):
        p=[px[min(x+i,im.width-1),min(y+j,im.height-1)] for j in range(4) for i in range(4)]
        a,b=max(((a,b) for a in p for b in p),key=lambda ab:sum((u-v)**2 for u,v in zip(*ab)))
        def quant(c):
            return min([(tuple(max(0,min(127,round((v-k)/2))) for v in c),k) for k in (0,1)],key=lambda q:sum((2*u+q[1]-v)**2 for u,v in zip(q[0],c)))
        a,pa=quant(a);b,pb=quant(b)
        pal=[tuple(((64-w)*(2*u+pa)+w*(2*v+pb)+32)//64 for u,v in zip(a,b)) for w in W]
        idx=[min(range(16),key=lambda k:sum((u-v)**2 for u,v in zip(c,pal[k]))) for c in p]
        if idx[0]>=8:a,b,pa,pb,idx=b,a,pb,pa,[15-i for i in idx]
        bits=64; pos=7
        def put(v,n):
            nonlocal bits,pos
            bits|=v<<pos;pos+=n
        for u,v in zip(a,b):put(u,7);put(v,7)
        put(pa,1);put(pb,1)
        for i,v in enumerate(idx):put(v,3 if i==0 else 4)
        assert pos==128;out.extend(bits.to_bytes(16,'little'))
    return bytes(out)
def art(t,label):
    w,h=t['width'],t['height']; s=4; im=Image.new('RGBA',(w*s,h*s));d=ImageDraw.Draw(im); m=min(w,h)*s; cx=w*s/2;cy=h*s/2
    def box(r):return (cx-r,cy-r,cx+r,cy+r)
    if label in COLORS or label=='RS':
        d.ellipse(box(m*.46),fill='#111218',outline='#85858b',width=max(2,int(m*.025)))
        d.ellipse(box(m*.37),fill='#24252b',outline=COLORS.get(label,'#dddddd'),width=max(2,int(m*.025)))
    else:
        d.rounded_rectangle((w*s*.08,h*s*.16,w*s*.92,h*s*.84),radius=int(m*.18),fill='#15161c',outline='#a6a6ad',width=max(2,int(m*.035)))
    if label=='MENU':
        for k in (-1,0,1):d.line((cx-m*.20,cy+k*m*.13,cx+m*.20,cy+k*m*.13),fill='white',width=max(3,int(m*.055)))
    else:
        font=ImageFont.load_default(size=int(m*(.52 if len(label)==1 else .37)))
        d.text((cx,cy),label,font=font,anchor='mm',fill=COLORS.get(label,'#ffffff'),stroke_width=0)
    return im.resize((w,h),Image.Resampling.LANCZOS)
def modify(raw):
    ts=list(textures(raw)); offsets={t['offset']:t for t in ts if t['part']=='split000'}
    delta=0 if 7440 in offsets else 1392 if 8832 in offsets else None
    if delta is None or len(ts)!=(43 if delta==0 else 52):raise ValueError('非已知共用按鍵 PAC')
    jobs=list(zip([x+delta for x in BASE],LABELS))
    if delta:jobs.append((144112,'RS'))
    result=raw
    for off,label in jobs:
        t=offsets[off]
        if t['format']!='BC7':raise ValueError('格式不符')
        im=art(t,label); payload=b''.join(bc7(im.resize((max(1,im.width>>i),max(1,im.height>>i)),Image.Resampling.LANCZOS)) for i in range(t['mips']))
        dds=t['data'][:148]+payload
        Image.open(io.BytesIO(dds)).load();result=rebuild(result,t,dds)
    after={t['offset']:t for t in textures(result)}; changed={o for o in offsets if offsets[o]['data']!=after[o]['data']}
    if changed!={o for o,l in jobs}:raise ValueError('非目標貼圖改變')
    return result,jobs

def window(app):
    from tkinter import filedialog,messagebox
    from pathlib import Path
    paths=filedialog.askopenfilenames(parent=app.root,title='選擇原始共用按鍵 PAC',filetypes=[('PAC','*.pac')])
    if not paths:return
    dest=filedialog.askdirectory(parent=app.root,title='選擇輸出資料夾')
    if not dest:return
    try:
        outputs=[]
        for p in paths:
            raw=Path(p).read_bytes();b,j=modify(raw);out=Path(dest)/(Path(p).stem+'_Xbox_v031.pac')
            if len(b)>len(raw):raise ValueError('修改 PAC 超過原始容量')
            outputs.append((out,b,len(j)))
        if len({p for p,b,n in outputs})!=len(outputs) or any(p.exists() for p,b,n in outputs):raise ValueError('輸出檔案已存在或重複')
        for p,b,n in outputs:
            with p.open('xb') as f:f.write(b)
        messagebox.showinfo('完成','\n'.join(f'{p.name}: {n} 張' for p,b,n in outputs)+'\n尚未驗證遊戲載入')
    except Exception as e:messagebox.showerror('失敗',str(e))
