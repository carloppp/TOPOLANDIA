import sys, numpy as np, re
sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..'))
import minas as M
M.construir()
W=M.W; PAL=M.PAL; OX,OY,OZ=M.OX,M.OY,M.OZ
def tiene(n,*ks): return any(k in n for k in ks)
BLOQ=np.array([ (n not in ('minecraft:air',)) and not (M._fragil(n) and not tiene(n,'fence','_wall','iron_bars','chest','barrel','anvil','cauldron','lodestone','blast','crafting','smithing','sensor','lava','bed')) for n in PAL])
BLOQ[0]=True  # sin tocar = terreno
# 1) fugas: aire de la mina que toca terreno natural bajo tierra
air=(W==M.AIRE)
ter=(W==0)
fug=0
for ax in range(3):
    for d in (1,-1):
        m=air & np.roll(ter,d,axis=ax)
        ys=np.argwhere(m)[:,1]-OY
        fug+=int((ys<-3).sum())
print('fugas bajo tierra:',fug)
# 2) recorrido de un jugador (de pie: celda y la de arriba libres; debajo bloque) con puertas cerradas/abiertas
PASA=~BLOQ
SOPORTE=np.array([ (n!='minecraft:air') and not tiene(n,'rail','lantern','chain','candle','cobweb','vine','grass','fern','allium','lever','sign','water','dripstone','cluster','vein','button','torch','lava') for n in PAL])
SOPORTE[0]=True
ESCALERA=np.array([tiene(n,'ladder') for n in PAL])
from collections import deque
def bfs(inicio, abiertas):
    Wc=W.copy()
    for nombre,(x1,y1,z1,x2,y2,z2,_v,_e) in M.PUERTAS.items():
        if nombre in abiertas:
            Wc[x1+OX:x2+OX+1,y1+OY:y2+OY+1,z1+OZ:z2+OZ+1]=M.AIRE
    P=PASA[Wc]; S=SOPORTE[Wc]; L=ESCALERA[Wc]
    vis=np.zeros(W.shape,bool)
    q=deque()
    x,y,z=inicio; q.append((x+OX,y+OY,z+OZ)); vis[x+OX,y+OY,z+OZ]=True
    def ok(i,j,k):
        return 0<=i<M.NX and 1<=j<M.NY-2 and 0<=k<M.NZ and P[i,j,k] and P[i,j+1,k] and (S[i,j-1,k] or L[i,j,k])
    while q:
        i,j,k=q.popleft()
        for di,dk in ((1,0),(-1,0),(0,1),(0,-1),(0,0)):
            for dj in (1,0,-1,-2,-3,-4):
                if di==0 and dk==0 and not (dj==1 and L[i,j,k]) and not (dj<0 and not S[i,j-1,k]):
                    continue
                ni,nj,nk=i+di,j+dj,k+dk
                if not (0<=ni<M.NX and 1<=nj<M.NY-2 and 0<=nk<M.NZ) or vis[ni,nj,nk]: continue
                if dj==1 and not (P[i,j+2,k]): continue
                if dj<0 and not all(P[ni,j+t,nk] for t in range(dj,2)): continue
                if ok(ni,nj,nk):
                    vis[ni,nj,nk]=True; q.append((ni,nj,nk))
    return vis
def llega(vis,p,r=2):
    x,y,z=p
    return vis[x+OX-r:x+OX+r+1, y+OY-1:y+OY+2, z+OZ-r:z+OZ+r+1].any()
A,G,D,V,FO=M.A,M.G,M.D,M.V,M.FO
metas={'ascensor':(0,0,20),'fondo_pozo':(3,G,0),'anillo':(0,G,-28),'capilla_cofre':(-48,G,-26),'palanca1':M.PALANCAS[0][:3],
       'palanca2':M.PALANCAS[1][:3],'oleada':(56,D,0),'vias':(30,V,46),'fosa_fondo':(-10,FO,47),'fundidor':(-33,FO,48),
       'vetas1':(-61,FO-4,54),'vetas2':(-60,FO-9,22),'pedestales':(-33,A,0),'arena':(0,A,0)}
inicio=(0,0,50)
for etapa,abiertas in (('cerrado',set()),('pozo',{'pozo'}),('pozo+capilla',{'pozo','capilla'}),('p+c+galerias',{'pozo','capilla','galerias'}),('+deposito',{'pozo','capilla','galerias','deposito'}),('+fosa',{'pozo','capilla','galerias','deposito','fosa'}),('todo',set(M.PUERTAS))):
    vis=bfs(inicio,abiertas)
    print(etapa, {k:llega(vis,p) for k,p in metas.items()})

vis=bfs(inicio,set(M.PUERTAS))
for p in [(0,0,14),(0,0,12),(0,0,10),(0,0,8),(-3,0,8),(3,0,8),(4,0,8),(5,-1,8),(8,-4,8),(8,-8,0),(8,-15,-5)]:
    x,y,z=p; print(p, vis[x+OX,y+OY,z+OZ], M.get(x,y,z), M.get(x,y-1,z), M.get(x,y+1,z))
