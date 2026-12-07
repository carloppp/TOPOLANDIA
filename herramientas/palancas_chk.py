import sys; sys.argv=['x']
exec(open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'validar.py')).read().split("A,G,D,V,FO=")[0])
import numpy as np
vis=bfs((0,0,50),set(M.PUERTAS)-{'capilla'})
pts=np.argwhere(vis)
for (x,y,z,f) in M.PALANCAS:
    P=np.array([x+OX+.5,y+OY+.5,z+OZ+.5]); E=pts+np.array([.5,1.62,.5])
    d=np.sqrt(((E-P)**2).sum(1)).min()
    print((x,y,z),f,M.get(x,y,z),'dist',round(d,2),'OK' if d<=4.3 else 'LEJOS')
