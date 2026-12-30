"""Puts all moving icons on one picture: preview/all-icons.webp for the README, and a video for posts.

    python tools/preview.py video.mp4 still.png
"""
import re,subprocess,sys
from PIL import Image
src=open('src/animateditems/AnimatedIcon.java',encoding='utf-8').read(); R=re.findall(r'\{"(\w+)", "(\w+)", (\d+)(?:, (\d+))?\}',src); print(len(R))
def cells(i,n):
    im=Image.open('graphics/animated_items_renewed/%s.d.png'%i).convert('RGBA'); return [im.crop((k%10*80,k//10*80,k%10*80+80,k//10*80+80)) for k in range(n)]
A=[(cells(i,int(n)),int(r or 0)) for i,f,n,r in R]; cols=8; rows=-(-len(A)//cols); P=96; w,h=cols*P+16,rows*P+16
def frame(t):
    im=Image.new('RGBA',(w,h),(10,18,26,255))
    for j,(c,r) in enumerate(A):
        y=j//cols; left=(cols-(len(A)-y*cols))*P//2 if y==rows-1 else 0; k=min(t%(len(c)+r),len(c)-1); im.alpha_composite(c[k],(8+left+j%cols*P+8,8+y*P+8))
    return im.convert('RGB')
F=[frame(t) for t in range(288)]
F[0].save('preview/all-icons.webp',save_all=True,append_images=F[2::2],duration=83,loop=0,quality=82,method=4)
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','%dx%d'%(w*2,h*2),'-r','24','-i','-','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',sys.argv[1]],stdin=subprocess.PIPE)
for f in F: p.stdin.write(f.resize((w*2,h*2),0).tobytes())
p.stdin.close(); p.wait(); F[60].resize((w*2,h*2),0).save(sys.argv[2])
