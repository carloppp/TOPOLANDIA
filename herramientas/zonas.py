import sys; sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..'))
import minas as M
M.construir()
import numpy as np
from scipy import ndimage as nd
W=M.W; OX,OY,OZ=M.OX,M.OY,M.OZ
air=(W==M.AIRE)
for n,(x1,y1,z1,x2,y2,z2,_v,_e) in M.PUERTAS.items():
    air[x1+OX:x2+OX+1,y1+OY:y2+OY+1,z1+OZ:z2+OZ+1]=False
ys=(np.arange(M.NY)-OY)[None,:,None]
air&= ys<=-4   # bajo tierra
lab,n=nd.label(air)
sz=nd.sum(air,lab,range(1,n+1))
big=[i+1 for i in np.argsort(-sz)[:12]]
print('componentes',n,'tamaños',sorted(sz)[-12:])
def at(p): x,y,z=p; return lab[x+OX,y+OY,z+OZ]
pts={'fondo_pozo':(3,M.G,0),'anillo':(0,M.G,-28),'capilla':(-48,M.G,-26),'oleada':(56,M.D,0),'vias':(30,M.V,46),'fosa':(-10,M.FO,47),'vetas2':(-60,M.FO-9,22),'antecamara':(-39,M.A,0),'arena':(0,M.A+3,0)}
for k,p in pts.items(): print(k,at((p[0],p[1]+1,p[2])))
c=lab==3
# cells by y: count per y in component 3 between A and G
for y in range(M.G-12, M.A+10, -1):
    sl=c[:,y+OY,:]
    if sl.sum():
        xs,zs=np.nonzero(sl); print(y, int(sl.sum()), 'x',xs.min()-OX,xs.max()-OX,'z',zs.min()-OZ,zs.max()-OZ)
