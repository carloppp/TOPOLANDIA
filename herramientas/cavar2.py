import sys; sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..'))
import minas as M
M.construir()
import numpy as np
from collections import deque
W=M.W; OX,OY,OZ=M.OX,M.OY,M.OZ
air=W==M.AIRE
prot=np.zeros(W.shape,bool)
for (x1,y1,z1,x2,y2,z2) in M.ZONA_PUERTA.values():
    prot[x1+OX:x2+OX+1,y1+OY:y2+OY+1,z1+OZ:z2+OZ+1]=True
pasa=(W!=M.BARRERA)&~(prot&~air)
ys=(np.arange(M.NY)-OY)[None,:,None]
pasa &= ys>=-104   # bajo la caja no se excava (terreno natural profundo cuenta como pasable)
def flood(s, abiertas=()):
    P=pasa.copy()
    for n in abiertas:
        x1,y1,z1,x2,y2,z2,_v,_e=M.PUERTAS[n]; P[x1+OX:x2+OX+1,y1+OY:y2+OY+1,z1+OZ:z2+OZ+1]=True
    vis=np.zeros(W.shape,bool); q=deque([s]); vis[s]=True
    while q:
        i,j,k=q.popleft()
        for di,dj,dk in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
            a,b,c=i+di,j+dj,k+dk
            if 0<=a<M.NX and 0<=b<M.NY and 0<=c<M.NZ and not vis[a,b,c] and P[a,b,c]:
                vis[a,b,c]=True; q.append((a,b,c))
    return vis
G,D,V,FO,A=M.G,M.D,M.V,M.FO,M.A
pts={'fondo_pozo':(3,G+1,0),'capilla':(-48,G+1,-26),'oleada':(56,D+1,0),'vias':(30,V+1,46),'fosa':(-10,FO+1,47),'vetas2':(-60,FO-8,22),'antecamara':(-39,A+1,0),'arena':(0,A+3,0)}
def ver(v): return {k:bool(v[p[0]+OX,p[1]+OY,p[2]+OZ]) for k,p in pts.items()}
print('desde afuera, todo cerrado', ver(flood((0+OX,5+OY,70+OZ))))
print('desde anillo (pozo abierto)', ver(flood((0+OX,G+1+OY,-28+OZ),['pozo'])))
print('desde deposito', ver(flood((56+OX,D+1+OY,0+OZ),['pozo','capilla','galerias'])))
print('desde fosa', ver(flood((-10+OX,FO+1+OY,47+OZ),['pozo','capilla','galerias','deposito'])))
# camino desde afuera al fondo del pozo
s=(0+OX,5+OY,70+OZ); t=(3+OX,G+1+OY,0+OZ)
par={s:None}; q=deque([s])
while q:
    u=q.popleft()
    if u==t: break
    i,j,k=u
    for di,dj,dk in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
        v=(i+di,j+dj,k+dk)
        if 0<=v[0]<M.NX and 0<=v[1]<M.NY and 0<=v[2]<M.NZ and v not in par and pasa[v]:
            par[v]=u; q.append(v)
path=[]; u=t
while u: path.append(u); u=par[u]
path=path[::-1]
cav=[(i-OX,j-OY,k-OZ,M.PAL[W[i,j,k]]) for (i,j,k) in path if W[i,j,k]!=M.AIRE]
print(len(path), 'celdas a picar', len(cav)); print([c for c in cav if c[3]!="<sin tocar>"][:60])
