"""The files a picture's frames are kept in. Only pixels that ever change are stored, so they are small and quickly read.

<name>.0.d.png holds the game's own picture, and right of it the same area in white where pixels change. The changing pixels follow in
<name>.1.d.png, <name>.2.d.png and so on, WIDTH pixels wide and at most ROWS high: one pixel a row, its colour in every frame from left to
right; when a column is full the next one starts beside it. Pixels are counted from the bottom row of the picture up, as textures are.
In such small pieces, since the game stands still while it reads one: the mod reads one a screen frame.
Both animation mods and their Java classes use the same layout: a change here belongs in both.
"""
import glob,json,os
import numpy as np
from PIL import Image,PngImagePlugin
WIDTH,ROWS=2048,128
def write(base,frames,original):
    """base: the path without .0.d.png. frames: (n, height, width, 3 or 4 colours)."""
    n,h,w,k=frames.shape; m=(frames!=original).any((0,3))[::-1]; t=frames[:,::-1][:,m].transpose(1,0,2); c=WIDTH//n
    for f in glob.glob(glob.escape(base)+'.[0-9]*.d.png'): os.remove(f)
    head=np.zeros((h,2*w,k),'uint8'); head[:,:w]=original; head[:,w:][m[::-1]]=255
    info=PngImagePlugin.PngInfo(); info.add_text('frames',json.dumps([n,w,h])); Image.fromarray(head).save(base+'.0.d.png',optimize=True,pnginfo=info)
    for p,start in enumerate(range(0,len(t),c*ROWS)):
        part=t[start:start+c*ROWS]; per=-(-len(part)//c); out=np.zeros((per,WIDTH,k),'uint8')
        for i in range(c): b=part[i*per:(i+1)*per]; out[:len(b),i*n:(i+1)*n]=b
        Image.fromarray(out).save(f'{base}.{p+1}.d.png',optimize=True)
def read(base):
    """The frames and the original."""
    im=Image.open(base+'.0.d.png'); n,w,h=json.loads(im.text['frames']); a=np.asarray(im); original=a[:,:w]; m=(a[:,w:,0]>127)[::-1]; c=WIDTH//n; t=[]
    for p in range(-(-int(m.sum())//(c*ROWS))):
        b=np.asarray(Image.open(f'{base}.{p+1}.d.png')); t.append(np.concatenate([b[:,i*n:(i+1)*n] for i in range(c)])[:c*ROWS])
    f=np.repeat(original[None,::-1],n,0).copy()
    if t: f[:,m]=np.concatenate(t)[:m.sum()].transpose(1,0,2)
    return f[:,::-1],original
