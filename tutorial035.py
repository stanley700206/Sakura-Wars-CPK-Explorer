"""Local tutorial patch: verified thumbnail match, scoped BC7 blocks, staged CPK."""
import io, pathlib, hashlib
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageStat
from pac import textures
from xbox import encode_bc7, button_font
from modtools import rebuild
from verify import verify
from cpk import scan
# Coordinates in the supplied 768x410 index previews, not screen coordinates.
PRESETS={
 '01_02_a':[(305,86,6,'A'),(575,152,6,'A')],
 '01_02':[(311,90,4,'B'),(578,150,4,'B')],
 '04_01':[(532,78,4,'LB'),(623,78,4,'RB')],
 '04_05':[(172,245,10,'Y'),(475,245,10,'Y')],
}
# The circle-confirm variant is deliberately excluded: mapping depends on locale.
PRESETS.pop('01_02')
IDS={'01_02_a':7123,'04_01':7131,'04_05':7135}
COLORS={'A':(85,212,119,255),'Y':(245,211,79,255),'LB':(220,240,220,255),'RB':(220,240,220,255)}
def edit(im, specs):
    out=im.copy(); boxes=[]
    for x,y,r,label in specs:
        x=round(x*im.width/768);y=round(y*im.height/410);r=round(r*im.width/768)
        box=(x-r,y-r,x+r+1,y+r+1); boxes.append(box)
        n=2*r+1; layer=Image.new('RGBA',(n*4,n*4));d=ImageDraw.Draw(layer)
        if len(label)==1:d.ellipse((0,0,n*4-1,n*4-1),fill=(16,30,31,255))
        else:d.rectangle((0,0,n*4-1,n*4-1),fill=(38,57,45,255))
        f=button_font().font_variant(size=round(n*4*(.85 if len(label)==1 else .60)))
        b=d.textbbox((0,0),label,font=f);d.text(((n*4-b[0]-b[2])/2,(n*4-b[1]-b[3])/2),label,font=f,fill=COLORS[label]);out.alpha_composite(layer.resize((n,n),Image.Resampling.LANCZOS),(box[0],box[1]))
    return out,boxes

def scoped(t,encoded,boxes):
    original=t['data']; result=bytearray(original); pos=t['header']
    for level in range(t['mips']):
        w=max(1,t['width']>>level);h=max(1,t['height']>>level);bw=(w+3)//4;bh=(h+3)//4;s=2**level
        for x,y,r,b in boxes:
            for by in range(max(0,(y//s-2)//4),min(bh,((b+s-1)//s+5)//4)):
                for bx in range(max(0,(x//s-2)//4),min(bw,((r+s-1)//s+5)//4)):
                    p=pos+16*(by*bw+bx);result[p:p+16]=encoded[p:p+16]
        pos+=bw*bh*16
    if pos!=len(original):raise ValueError('BC7 mip size mismatch')
    return bytes(result)

def jobs(root,exe,progress=lambda s:None):
    import sys
    assets=pathlib.Path(getattr(sys,'_MEIPASS',pathlib.Path(__file__).parent))/'assets'/'tutorial'
    p=root/'arukas_0.cpk';rows=list(scan(p));result=[]
    with p.open('rb') as f:
        for key,specs in PRESETS.items():
            name=f'ui_rpl_texture/tuto_adv/tuto_adv_img_{key}_zh.pac';matches=[r for r in rows if r['name']==name]
            if len(matches)!=1:raise ValueError('找不到唯一教學資源 '+name)
            r=matches[0];f.seek(r['offset']);a=f.read(r['size']);ts=list(textures(a))
            if len(ts)!=1:raise ValueError('非預期教學貼圖數量 '+name)
            t=ts[0]
            if (t['part'],t['offset'],t['width'],t['height'],t['format'])!=('split000',480,1512,808,'BC7'):raise ValueError('教學格式不同 '+name)
            ref=Image.open(assets/f'{IDS[key]}.png').convert('RGB');actual=t['image'].resize(ref.size,Image.Resampling.LANCZOS).convert('RGB')
            if max(ImageStat.Stat(ImageChops.difference(ref,actual)).mean)>3:raise ValueError('教學預覽不符 '+name)
            # Check the actual symbol areas as well; reject already edited or unexpected images.
            for x,y,radius,_ in specs:
                box=(x-radius,y-radius,x+radius+1,y+radius+1)
                if max(ImageStat.Stat(ImageChops.difference(ref.crop(box),actual.crop(box))).mean)>8:raise ValueError('按鍵區域不符 '+name)
            progress('編碼 '+name);im,boxes=edit(t['image'],specs);dds=scoped(t,encode_bc7(im,t,exe),boxes);b=rebuild(a,t,dds);verify(a,b,t,dds);result.append((name,a,b))
    return {p:result}
