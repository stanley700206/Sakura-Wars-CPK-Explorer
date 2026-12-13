import struct, hashlib
from pac import unpack,u,q

def verify(original, modified, t, dds):
    a,b=dict(unpack(original)),dict(unpack(modified))
    if a.keys()!=b.keys(): raise ValueError('PAC 區段不同')
    name,p=t['part'],t['offset']; old=t['data']; h=t['header']
    if len(old)!=len(dds) or old[:h]!=dds[:h] or a[name][p:p+len(old)]!=old: raise ValueError('DDS 不符')
    for k in a:
        if len(a[k])!=len(b[k]): raise ValueError('區段長度不同')
        if k=='root':
            x,y=bytearray(a[k]),bytearray(b[k]); dep=48+u(x,16); count=q(x,dep); entries=q(x,dep+8)
            for i in range(count):
                e=entries+32*i; n=u(x,e+20); table=q(x,e+24)
                if u(y,e+20)!=n or q(y,e+24)!=table: raise ValueError('索引結構改變')
                for start,end in [(e+8,e+12),(e+16,e+20),(table,table+8*n)]: x[start:end]=y[start:end]
            if x!=y: raise ValueError('root 非壓縮索引資料改變')
        elif b[k]!=(a[k][:p]+dds+a[k][p+len(old):] if k==name else a[k]): raise ValueError('非目標資源改變')
    return f'驗證通過\n原始：{len(original):,} bytes\n修改：{len(modified):,} bytes\n目標：{name}:{p}\nDDS 標頭及長度一致；非目標資源不變\nSHA256 原始：{hashlib.sha256(original).hexdigest()}\nSHA256 修改：{hashlib.sha256(modified).hexdigest()}\n尚未驗證遊戲載入'
