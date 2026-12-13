"""Clean-room option atlas: original anchors, fresh alpha, illustrated controller."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter,ImageColor
from xbox import button_font

COLORS={'Y':'#f4ce45','B':'#f05a65','A':'#52d46e','X':'#4aa5f5','LT':'#eeeeee','RS':'#eeeeee'}
ASSET=Path(__file__).resolve().parent/'assets'/'xbox_controller.png'

def controller_atlas(t):
    if (t['part'],t['offset'],t['width'],t['height'],t['format'])!=('split000',874912,1232,340,'DXT5'):raise ValueError('僅支援已驗證的設定手把貼圖')
    S=3; size=(1232*S,340*S)
    im=Image.new('RGBA',size); d=ImageDraw.Draw(im)
    def line(points):d.line([(round(x*S),round(y*S)) for x,y in points],fill=(165,153,123,255),width=3*S,joint='curve')
    # Original label baselines and icon centers; new routes terminate at actual controls.
    line([(2,41),(390,41)])
    line([(2,337),(490,337)])
    for y in (85,169,253,337):line([(1230,y),(850,y)])
    art=Image.open(ASSET).convert('RGBA'); art=art.resize((440*S,295*S),Image.Resampling.LANCZOS)
    im.alpha_composite(art,(350*S,27*S))
    d=ImageDraw.Draw(im)
    line([(850,85),(713,90)])
    line([(850,169),(745,123)])
    line([(850,253),(714,155)])
    line([(850,337),(670,275),(662,143)])
    line([(390,41),(445,43)])
    line([(490,337),(634,224)])
    # Replace the complete button faces, not just their lettering. Draw after
    # connector lines so no line can cross a glyph.
    for x,y,s in [(693,91,'Y'),(662,123,'X'),(725,123,'B'),(694,155,'A')]:
        for r,c in [(20,(19,20,23,255)),(18,(80,82,86,255)),(16,(12,13,15,255))]:
            d.ellipse(((x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S),fill=c)
        for r in range(15,0,-1):
            v=round(24+12*(15-r)/15)
            d.ellipse(((x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S),fill=(v,v,v+2,255))
        font=button_font().font_variant(size=23*S)
        b=d.textbbox((0,0),s,font=font)
        d.text((x*S-(b[0]+b[2])/2,y*S-(b[1]+b[3])/2),s,font=font,fill=COLORS[s])
    glow=Image.new('RGBA',size); g=ImageDraw.Draw(glow)
    for y,s in [(62,'Y'),(146,'B'),(230,'A'),(314,'X')]:
        from PIL import ImageColor
        g.ellipse(((879-19)*S,(y-19)*S,(879+19)*S,(y+19)*S),fill=(*ImageColor.getrgb(COLORS[s]),85))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(5*S)))
    d=ImageDraw.Draw(im)
    for x,y,s in [(879,62,'Y'),(879,146,'B'),(879,230,'A'),(879,314,'X'),(27,19,'LT'),(27,314,'RS')]:
        r=17; color=COLORS[s]
        d.ellipse(((x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S),fill=(20,22,26,255),outline=color,width=2*S)
        font=button_font().font_variant(size=(21 if len(s)==1 else 15)*S)
        b=d.textbbox((0,0),s,font=font);d.text((x*S-(b[0]+b[2])/2,y*S-(b[1]+b[3])/2),s,font=font,fill=color)
    return im.resize((1232,340),Image.Resampling.LANCZOS)
