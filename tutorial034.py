"""Export original tutorial PACs for precise editing, no live game writes."""
from pathlib import Path
from tkinter import filedialog,messagebox
import zipfile,json,hashlib
from pac import textures

def window(app):
    rows=[r for r in app.rows if 'tuto_' in r['name'].lower() and r['name'].lower().endswith('.pac')]
    if not rows:return messagebox.showinfo('教學圖片','請先掃描所有 CPK')
    dest=filedialog.asksaveasfilename(parent=app.root,defaultextension='.zip',initialfile='Sakura_Tutorial_Originals.zip')
    if not dest:return
    try:
        manifest=[]
        with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED) as z:
            for i,r in enumerate(rows):
                with open(r['archive'],'rb') as f:f.seek(r['offset']);raw=f.read(r['size'])
                if len(raw)!=r['size'] or r['size']!=r['raw']:continue
                name=f'{i:04d}_{Path(r["archive"]).stem}_{Path(r["name"]).name}';z.writestr(name,raw);manifest.append(dict(file=name,archive=Path(r['archive']).name,resource=r['name'],sha256=hashlib.sha256(raw).hexdigest()))
            z.writestr('manifest.json',json.dumps(manifest,ensure_ascii=False,indent=2))
        messagebox.showinfo('完成',f'已匯出 {len(manifest)} 個原始 PAC；可用開啟 PAC 檔案及區域編輯器修改。')
    except Exception as e:messagebox.showerror('失敗',str(e))
