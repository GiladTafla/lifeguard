import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
from PIL import Image
import io
AX='#333'; BLUE='#2b6cb0'; RED='#c53030'; GREEN='#2f855a'; GRAY='#888'; ORANGE='#dd6b20'
x,y=0.43,0.58
W,H=7.2,2.9
def frame(n,k_done,t,status,caption,hl_m=False):
    fig=plt.figure(figsize=(W,H),dpi=100)
    ax=fig.add_axes([0,0,1,1]); ax.set_xlim(0,W); ax.set_ylim(0,H); ax.axis('off')
    fig.patch.set_facecolor('#1e1e1e')
    ax.add_patch(FancyBboxPatch((0.05,0.05),W-0.1,H-0.1,boxstyle='round,pad=0,rounding_size=0.15',fc='white',ec='#d0d7de'))
    X=lambda v:0.45+v*6.3; Y=1.35
    ax.text(W/2,2.55,f'Walking in steps of 1/n:   n = {n},   step = {1/n:.3f},   gap y - x = {y-x:.2f}',ha='center',fontsize=12.5,fontweight='bold',color=AX)
    ax.annotate('',xy=(X(1.0)+0.12,Y),xytext=(X(0)-0.15,Y),arrowprops=dict(arrowstyle='-|>',color=AX,lw=1.8))
    ax.add_patch(FancyBboxPatch((X(x),Y-0.09),X(y)-X(x),0.18,boxstyle='round,pad=0,rounding_size=0.05',fc=GREEN,alpha=0.22,ec='none'))
    for v,l in ((x,'x'),(y,'y')):
        ax.plot([X(v)]*2,[Y-0.18,Y+0.18],color=GREEN,lw=2.2); ax.text(X(v),Y+0.27,l,ha='center',fontsize=14,fontweight='bold',color=GREEN)
    ax.text(X(1),Y-0.38,'1',ha='center',fontsize=10,color=GRAY)
    for k in range(0,k_done+1):
        v=k/n
        if v>1.0001: break
        ax.plot([X(v)]*2,[Y-0.07,Y+0.07],color=BLUE,lw=2)
        if n<=10: ax.text(X(v),Y-0.38,f'{k}/{n}',ha='center',fontsize=9.5,color=BLUE)
    # walker
    if t is not None:
        k0=k_done; a=k0/n; b=(k0+1)/n; px=a+(b-a)*t; py=Y+0.55*np.sin(np.pi*t)
        if t>0: 
            ts=np.linspace(0,t,30); ax.plot([X(a+(b-a)*s) for s in ts],[Y+0.55*np.sin(np.pi*s) for s in ts],color=ORANGE,lw=1.5,ls='--')
        ax.plot(X(px),py,'o',ms=11,color=ORANGE,mec='white',mew=1.5)
    if status:
        c={'over':RED,'in':GREEN}[status[0]]
        ax.plot(X(status[1]),Y,'o',ms=13,color=c,mec='white',mew=1.5)
    ax.text(W/2,0.42,caption,ha='center',fontsize=12,color=RED if (status and status[0]=='over') else (GREEN if status else AX),fontweight='bold' if status else 'normal')
    buf=io.BytesIO(); fig.savefig(buf,format='png',facecolor=fig.get_facecolor()); plt.close(fig); buf.seek(0)
    return Image.open(buf).convert('RGB')
frames=[];dur=[]
def add(im,ms): frames.append(im); dur.append(ms)
def walk(n,stop_k,result):
    for k in range(0,stop_k):
        for t in np.linspace(0,1,7)[:-1]:
            add(frame(n,k,t,None,'Step 1/n at a time, starting from 0...'),70)
    if result=='over':
        add(frame(n,stop_k,None,('over',stop_k/n),f'Step {1/n:.3f} is wider than the gap: jumped from {stop_k-1}/{n} to {stop_k}/{n}, right over (x, y)!'),2600)
    else:
        add(frame(n,stop_k,None,('in',stop_k/n),f'Step {1/n:.2f} < gap {y-x:.2f}: the first step past x is {stop_k}/{n} = {stop_k/n}, inside (x, y)'),2000)
        add(frame(n,stop_k,None,('in',stop_k/n),f'm = floor(n*x) + 1 = floor({n*x:.1f}) + 1 = {stop_k},   so  x < m/n = {stop_k}/{n} < y'),3000)
add(frame(3,0,None,None,'Big steps first: n = 3. Can we land between x and y?'),1800)
walk(3,2,'over')
add(frame(10,0,None,None,'Now choose n with 1/n < y - x (Theorem 1): n = 10.'),1800)
walk(10,5,'in')
frames[0].save('calc04-density.gif',save_all=True,append_images=frames[1:],duration=dur,loop=0,optimize=True)
print(len(frames))
