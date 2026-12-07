import sys, re, glob, numpy as np
sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..'))
import minas as M
M.construir()
R=np.zeros_like(M.W)
rx=re.compile(r"fill ~(-?\d*) ~(-?\d*) ~(-?\d*) ~(-?\d*) ~(-?\d*) ~(-?\d*) (.+)$")
rs=re.compile(r"setblock ~(-?\d*) ~(-?\d*) ~(-?\d*) (.+)$")
OX,OY,OZ=M.OX,M.OY,M.OZ
n=0; mx=0
fs=sorted(glob.glob('salida/topos_semana1/data/topos/function/minas/construir/c*.mcfunction'))
for f in fs:
    for l in open(f):
        l=l.rstrip('\n'); n+=1
        m=rx.match(l)
        if m:
            v=[int(x or 0) for x in m.groups()[:6]]; b=M.bid(m.group(7))
            vol=(abs(v[0]-v[3])+1)*(abs(v[1]-v[4])+1)*(abs(v[2]-v[5])+1); mx=max(mx,vol)
            R[min(v[0],v[3])+OX:max(v[0],v[3])+OX+1, min(v[1],v[4])+OY:max(v[1],v[4])+OY+1, min(v[2],v[5])+OZ:max(v[2],v[5])+OZ+1]=b; continue
        m=rs.match(l)
        if m:
            x,y,z=[int(t or 0) for t in m.groups()[:3]]; R[x+OX,y+OY,z+OZ]=M.bid(m.group(4))
print('comandos',n,'max fill',mx,'archivos',len(fs))
print('diferencias', int((R!=M.W).sum()))
for (i,j,k) in np.argwhere(R!=M.W)[:5]:
    print(i-OX,j-OY,k-OZ, M.PAL[R[i,j,k]], '| esperado', M.PAL[M.W[i,j,k]])
