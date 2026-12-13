"""Preset for the verified option atlas; original label anchors remain fixed."""
from PIL import Image,ImageDraw,ImageFilter
from xbox import button_font
from regionedit import COLORS

def controller_atlas(t):
    if (t['part'],t['offset'],t['width'],t['height'],t['format'])!=('split000',874912,1232,340,'DXT5'):raise ValueError('僅支援已驗證的設定手把貼圖')
    im=t['image'].copy(); d=ImageDraw.Draw(im)
    # Replace controller silhouette in its original bounds; preserve external label positions.
    d.rectangle((325,28,836,300),fill=(0,0,0,0))
    # Clear old colored halos before drawing the new matching colors.
    for y in (64,146,230,314):d.rectangle((837,max(0,y-37),950,min(339,y+37)),fill=(0,0,0,0))
    layer=Image.new('RGBA',im.size); d=ImageDraw.Draw(layer)
    d.polygon([(398,77),(450,56),(710,56),(770,77),(801,139),(829,244),(811,281),(775,294),(741,278),(694,224),(470,224),(421,278),(386,294),(350,281),(336,244),(363,139)],fill='#302e30',outline='#a49e91',width=3)
    for x in (440,725):d.rounded_rectangle((x-31,35,x+31,85),radius=20,fill='#555357',outline='#aaa59b',width=2)
    def badge(x,y,r,label,color='white'):
        d.ellipse((x-r,y-r,x+r,y+r),fill='#18191d',outline=color,width=2)
        d.text((x,y),label,font=button_font().font_variant(size=max(10,int(r*1.25))),fill=color,anchor='mm')
    for x,y in [(438,139),(550,205)]:
        d.ellipse((x-29,y-29,x+29,y+29),fill='#444347',outline='#99958d',width=2);d.ellipse((x-21,y-21,x+21,y+21),fill='#29292c',outline='#777777',width=2)
    d.rounded_rectangle((475,145,515,185),radius=5,fill='#191a1d');d.rectangle((488,145,502,185),fill='#555555');d.rectangle((475,158,515,172),fill='#555555')
    badge(583,104,17,'X');badge(550,133,10,'≡');badge(615,133,10,'≡')
    for x,y,s in [(729,137,'Y'),(764,169,'B'),(729,201,'A'),(694,169,'X')]:badge(x,y,15,s,COLORS[s])
    for x,y,end in [(729,137,(855,64)),(764,169,(855,146)),(729,201,(855,230)),(694,169,(855,314))]:d.line((x+15,y,*end),fill='#a49e91',width=2)
    im.alpha_composite(layer)
    glow=Image.new('RGBA',im.size);g=ImageDraw.Draw(glow)
    for y,s in [(64,'Y'),(146,'B'),(230,'A'),(314,'X')]:g.ellipse((855,y-24,903,y+24),fill=COLORS[s])
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(12)))
    d=ImageDraw.Draw(im)
    for x,y,r,s in [(879,64,17,'Y'),(879,146,23,'B'),(879,230,23,'A'),(879,314,17,'X'),(27,18,17,'LT'),(27,314,17,'RS')]:badge(x,y,r,s,COLORS.get(s,'white'))
    # badge closure draws on layer? d is rebound to im above.
    return im
