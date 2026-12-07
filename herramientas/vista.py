import sys, numpy as np
sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..'))
import importlib
M = importlib.import_module('minas')
from PIL import Image, ImageDraw
M.construir()
W=M.W; PAL=M.PAL; OX,OY,OZ=M.OX,M.OY,M.OZ
def col(n):
    if n=='<sin tocar>': return (25,25,25)
    if n=='minecraft:air' or n.startswith('minecraft:light['): return None
    t=[('barrier',(200,40,40)),('black_concrete',(8,8,10)),('shroomlight',(240,140,60)),('soul_campfire',(90,220,230)),('campfire',(255,150,40)),('gold',(235,190,40)),('froglight',(255,240,170)),('sea_lantern',(140,230,230)),
       ('bone',(225,220,200)),('coal_block',(30,30,30)),('iron_block',(205,205,210)),('polished_andesite',(150,150,150)),
       ('dark_oak_log',(70,50,30)),('dark_oak',(95,65,35)),('spruce',(90,65,40)),('stairs',(80,80,90)),
       ('rail',(160,140,110)),('lava',(255,110,0)),('magma',(200,70,20)),('water',(50,110,230)),('lantern',(255,200,90)),('candle',(255,220,120)),
       ('chain',(60,60,70)),('sculk',(15,70,80)),('amethyst',(170,110,220)),('copper',(200,110,70)),('lightning_rod',(210,120,80)),
       ('chest',(200,150,50)),('barrel',(140,100,50)),('tuff',(110,112,100)),('blackstone',(45,40,50)),('basalt',(70,70,75)),
       ('moss',(80,120,40)),('grass_block',(80,140,50)),('short_grass',(90,160,60)),('tall_grass',(90,160,60)),('fern',(70,140,60)),('allium',(180,100,200)),
       ('vine',(60,120,40)),('leaves',(40,90,40)),('dirt',(120,85,55)),('gravel',(130,125,120)),('mossy',(95,115,85)),
       ('cobbled_deepslate',(72,72,78)),('deepslate_tiles',(55,55,60)),('deepslate_bricks',(68,68,72)),('polished_deepslate',(62,62,66)),('deepslate',(85,85,92)),
       ('cobblestone',(120,120,120)),('andesite',(135,135,132)),('stone_bricks',(115,115,115)),('stone',(125,125,125)),
       ('iron_bars',(110,110,120)),('fence',(100,70,40)),('wool',(220,220,220)),('cobweb',(220,220,230)),('dripstone',(140,110,90)),('ladder',(150,110,60))]
    for k,c in t:
        if k in n: return c
    return (100,100,100)
LUT=np.array([col(n) or (0,0,0) for n in PAL],dtype=np.float32)
def forma(n):
    if 'rail' in n: return 1
    if 'chain' in n: return 2
    if 'lantern' in n and 'sea' not in n: return 3
    if 'fence' in n or '_wall' in n: return 4
    if 'slab' in n and 'type=top' in n: return 6
    if 'slab' in n: return 5
    if 'iron_bars' in n: return 7
    if 'candle' in n or 'pressure' in n: return 8
    if any(k in n for k in ('short_grass','fern','allium','tall_grass','bush','vine','lever','dripstone','cluster','vein')): return 9
    if 'cobweb' in n: return 10
    return 0
FORMA=np.array([forma(n) for n in PAL])
ISAIR=np.array([col(n) is None or ('barrier' in n) for n in PAL])
def orto(eje, signo, a1,a2,b1,b2,c1,c2, nombre, s=4, fondo=(15,15,20)):
    """Proyección ortográfica: rayos a lo largo de 'eje' desde c1 a c2."""
    out=np.zeros((b2-b1+1, a2-a1+1,3),dtype=np.float32); out[:]=fondo
    for bi,b in enumerate(range(b2,b1-1,-1)):   # filas: y de arriba a abajo
        for ai,a in enumerate(range(a1,a2+1)):
            rng=range(c1,c2+1) if signo>0 else range(c1,c2-1,-1)
            for d,c in enumerate(rng):
                if eje=='x': i,j,k=c+OX,b+OY,a+OZ
                elif eje=='z': i,j,k=a+OX,b+OY,c+OZ
                if not (0<=i<M.NX and 0<=k<M.NZ): break
                v=W[i,j,k]
                if not ISAIR[v]:
                    sh=max(0.35,1-d/90)
                    out[bi,ai]=LUT[v]*sh; break
    img=Image.fromarray(out.clip(0,255).astype(np.uint8))
    img=img.resize((img.width*s,img.height*s),Image.NEAREST); img.save(f'{nombre}.png'); return img
def planta(y, x1,x2,z1,z2,nombre,s=4, alto=0):
    out=np.zeros((z2-z1+1,x2-x1+1,3),dtype=np.float32)
    for zi,z in enumerate(range(z1,z2+1)):
        for xi,x in enumerate(range(x1,x2+1)):
            # mira hacia abajo desde y
            for d in range(0,30):
                v=W[x+OX,y-d+OY,z+OZ]
                if not ISAIR[v] or PAL[v]=='<sin tocar>':
                    out[zi,xi]=LUT[v]*max(0.3,1-d/25) if PAL[v]!='<sin tocar>' else (20,20,20); break
    img=Image.fromarray(out.clip(0,255).astype(np.uint8)); img=img.resize((img.width*s,img.height*s),Image.NEAREST)
    img.save(f'{nombre}.png'); return img
if __name__=='__main__':
    A=M.A; G=M.G
    orto('x',1,-24,26,A,A+32,-15,40,'arena_frente',s=6)
    orto('z',-1,-16,16,-2,18,60,20,'entrada_frente',s=8)
    planta(G+5,-60,50,-60,40,'galerias_planta',s=4)
