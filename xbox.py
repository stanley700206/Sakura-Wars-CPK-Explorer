"""BC7 encoding via user-selected Microsoft DirectXTex texconv; scoped atlas experiment."""
import io, os, sys, shutil, subprocess, tempfile, struct
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def find_texconv():
    for p in (Path(sys.executable).parent/'texconv.exe', Path(__file__).parent/'texconv.exe'):
        if p.is_file(): return str(p)
    return shutil.which('texconv.exe')

def encode_bc7(im,t,exe):
    if im.size!=(t['width'],t['height']): raise ValueError('圖片尺寸不符')
    original=t['data']; dx=struct.unpack_from('<I',original,128)[0]; m=t['mips']
    if dx not in (98,99): raise ValueError('不支援的 BC7 格式')
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'input.png'; im.convert('RGBA').save(p)
        cmd=[str(Path(exe).resolve()),'-nologo','-y','-nogpu','-f','BC7_UNORM' if dx==98 else 'BC7_UNORM_SRGB','-m',str(m),'-o',tmp,str(p)]
        r=subprocess.run(cmd,capture_output=True,timeout=180,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        out=Path(tmp)/'input.dds'
        if r.returncode or not out.exists(): raise ValueError('texconv 失敗：'+(r.stdout+r.stderr).decode(errors='replace')[-2000:])
        raw=out.read_bytes()
    if raw[:4]!=b'DDS ' or raw[84:88]!=b'DX10' or len(raw)!=len(original) or struct.unpack_from('<II',raw,12)!=(im.height,im.width) or max(1,struct.unpack_from('<I',raw,28)[0])!=m or struct.unpack_from('<I',raw,128)[0]!=dx: raise ValueError('BC7 輸出格式、尺寸或長度不符')
    result=original[:148]+raw[148:]; Image.open(io.BytesIO(result)).load(); return result

def xbox_atlas(t):
    if (t['part'],t['offset'],t['width'],t['height'],t['format'])!=('split000',4211856,256,128,'BC7'): raise ValueError('僅支援已定位的戰鬥按鍵圖集')
    im=t['image'].copy(); layer=Image.new('RGBA',(1024,512)); d=ImageDraw.Draw(layer)
    # Replace central symbols only; keep original rims and alpha outside the central disks.
    for x,y,letter,color in [(33,34,'A',(91,215,110,255)),(100,34,'B',(255,105,115,255)),(168,34,'B',(165,65,80,255))]:
        d.ellipse(((x-16)*4,(y-16)*4,(x+16)*4,(y+16)*4),fill=(15,18,24,255))
        font=button_font()
        box=d.textbbox((0,0),letter,font=font)
        d.text((x*4-(box[0]+box[2])/2,y*4-(box[1]+box[3])/2),letter,font=font,fill=color)
    im.alpha_composite(layer.resize(im.size,Image.Resampling.LANCZOS));return im


def button_font():
    # Use one typeface for every glyph; no font files are distributed.
    for path in (Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/'arialbd.ttf', Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')):
        if path.is_file(): return ImageFont.truetype(str(path),112)
    return ImageFont.load_default(size=112)
