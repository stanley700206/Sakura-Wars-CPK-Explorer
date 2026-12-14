"""Replace only BC3 blocks touching the known call icon; preserve all other blocks."""
import io
from PIL import Image,ImageDraw,ImageFont
from pac import textures
from modtools import rebuild

def modify(raw):
    t=next(t for t in textures(raw) if t['part']=='split000' and t['offset']==5593552)
    if (t['width'],t['height'],t['format'],t['mips'])!=(1024,256,'DXT5',11):raise ValueError('未知電文貼圖')
    box=(298,114,342,157); im=t['image'].copy(); s=8
    # Preserve the original circular button silhouette and surrounding atlas; recolor interior.
    crop=im.crop(box); p=crop.load()
    for y in range(crop.height):
      for x in range(crop.width):
        r,g,b,a=p[x,y]; dx=x-21.5;dy=y-21
        if dx*dx+dy*dy<19**2:
            lum=round((r+g+b)/3); p[x,y]=(min(255,round(lum*.65)),min(255,round(lum*.58)),min(255,round(lum*.25)),a)
    layer=Image.new('RGBA',(44*s,43*s));d=ImageDraw.Draw(layer);d.ellipse((3*s,3*s,40*s,40*s),fill='#172023');f=ImageFont.load_default(size=27*s);bb=d.textbbox((0,0),'Y',font=f);d.text((22*s-(bb[0]+bb[2])/2,21.5*s-(bb[1]+bb[3])/2),'Y',font=f,fill='#ffdb55');crop.alpha_composite(layer.resize(crop.size,Image.Resampling.LANCZOS));im.paste(crop,box)
    payload=bytearray(t['data']);pos=128
    for i in range(t['mips']):
        w,h=max(1,1024>>i),max(1,256>>i);bw=(w+3)//4;bh=(h+3)//4;n=bw*bh*16
        # Decode original mip independently, then replace only blocks intersecting icon.
        import struct
        hdr=bytearray(t['data'][:128]);struct.pack_into('<II',hdr,12,h,w);struct.pack_into('<I',hdr,28,1)
        level=Image.open(io.BytesIO(hdr+payload[pos:pos+n])).convert('RGBA')
        x0,y0,x1,y1=(box[0]>>i,box[1]>>i,min(w,(box[2]+(1<<i)-1)>>i),min(h,(box[3]+(1<<i)-1)>>i))
        if x1>x0 and y1>y0:
            # Use downsampled complete atlas for affected pixels only.
            new=im.resize((w,h),Image.Resampling.LANCZOS);level.paste(new.crop((x0,y0,x1,y1)),(x0,y0));o=io.BytesIO();level.save(o,format='DDS',pixel_format='DXT5');enc=o.getvalue()[128:]
            for yy in range(y0//4,(y1+3)//4):
              for xx in range(x0//4,(x1+3)//4):
                k=(yy*bw+xx)*16;payload[pos+k:pos+k+16]=enc[k:k+16]
        pos+=n
    return rebuild(raw,t,bytes(payload))
