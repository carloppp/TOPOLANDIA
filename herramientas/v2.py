import sys; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
exec(open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'vista.py')).read().split("if __name__")[0])
from persp import render
A=M.A
import json
for a in sys.argv[1:]:
    n,x,y,z,yaw,pitch=a.split(',')
    render(M,LUT,ISAIR,(float(x),float(y),float(z)),float(yaw),float(pitch),n, fov=80)
