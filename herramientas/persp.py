import numpy as np
from PIL import Image
def render(M, LUT, ISAIR, cam, yaw, pitch, nombre, W_=480, H_=300, fov=75, maxd=80, paso=0.08, niebla=70, escala=2, cielo_col=(10,10,14), FORMA=None):
    W=M.W; OX,OY,OZ=M.OX,M.OY,M.OZ
    f=np.tan(np.radians(fov/2))
    us=np.linspace(-f, f, W_)[None,:].repeat(H_,0)
    vs=np.linspace(f*H_/W_, -f*H_/W_, H_)[:,None].repeat(W_,1)
    cy,sy=np.cos(np.radians(yaw)),np.sin(np.radians(yaw))
    cp,sp=np.cos(np.radians(pitch)),np.sin(np.radians(pitch))
    fwd=np.array([cy*cp, sp, sy*cp]); right=np.array([-sy,0,cy]); up=np.cross(right,fwd)
    d=fwd[None,None,:]+us[...,None]*right[None,None,:]+vs[...,None]*up[None,None,:]
    d/=np.linalg.norm(d,axis=2,keepdims=True)
    pos=np.array(cam,dtype=np.float32)[None,None,:].repeat(H_,0).repeat(W_,1)
    out=np.zeros((H_,W_,3),np.float32); hit=np.zeros((H_,W_),bool); dist=np.zeros((H_,W_),np.float32)
    t=0.0
    while t<maxd and not hit.all():
        t+=paso
        p=pos+d*t
        i=np.floor(p[...,0]).astype(int)+OX; j=np.floor(p[...,1]).astype(int)+OY; k=np.floor(p[...,2]).astype(int)+OZ
        ok=(i>=0)&(i<M.NX)&(j>=0)&(j<M.NY)&(k>=0)&(k<M.NZ)
        v=np.zeros_like(i); v[ok]=W[i[ok],j[ok],k[ok]]
        yw=np.floor(p[...,1])
        cielo=(v==0)&(yw>=0)
        nh=~hit & ok & ~ISAIR[v] & ~cielo
        if FORMA is not None:
            fx=p[...,0]-np.floor(p[...,0]); fy=p[...,1]-np.floor(p[...,1]); fz=p[...,2]-np.floor(p[...,2])
            fm=FORMA[v]
            cx=np.abs(fx-0.5); cz=np.abs(fz-0.5)
            dentro=np.ones_like(nh)
            dentro&=~(fm==1) | (fy<0.12)                                   # riel
            dentro&=~(fm==2) | ((cx<0.1)&(cz<0.1))                         # cadena
            dentro&=~(fm==3) | ((cx<0.2)&(cz<0.2)&(fy<0.65))               # farol
            dentro&=~(fm==4) | ((cx<0.13)&(cz<0.13)) | ((fy>0.4)&(fy<0.9)&((cx<0.07)|(cz<0.07)))  # valla
            dentro&=~(fm==5) | (fy<0.5)                                    # losa abajo
            dentro&=~(fm==6) | (fy>0.5)                                    # losa arriba
            dentro&=~(fm==7) | (cx<0.06) | (cz<0.06)                       # barrotes
            dentro&=~(fm==8) | ((cx<0.12)&(cz<0.12)&(fy<0.5))              # vela / brote
            dentro&=~(fm==9) | ((cx<0.3)&(cz<0.3)&(fy<0.7))                # hierba
            dentro&=~(fm==10)                                               # telaraña: transparente
            nh&=dentro
        if nh.any():
            c=LUT[v[nh]].copy(); suelo=(v[nh]==0); c[suelo]=(70,120,50); out[nh]=c; dist[nh]=t; hit|=nh
    sh=np.clip(1-dist/niebla,0.15,1)[...,None]
    img=(out*sh); img[~hit]=cielo_col
    im=Image.fromarray(img.clip(0,255).astype(np.uint8)).resize((W_*escala,H_*escala),Image.NEAREST)
    im.save(f'{nombre}.png'); return im
