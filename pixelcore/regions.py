"""Thresholding and connected-region measurements (explicit flood fill)."""
from collections import deque
import numpy as np
from PIL import Image,ImageDraw
from .basic import gray,histogram,rgb
from .spatial import local_mean

def threshold(x,value=128,foreground="Bright"):
    g=gray(x)
    return g>=value if foreground=="Bright" else g<value

def otsu(x,foreground="Bright"):
    g=gray(x)
    counts=histogram(g).astype(float)
    w0=counts.cumsum()
    w1=g.size-w0
    total=np.dot(np.arange(256),counts)
    s0=(np.arange(256)*counts).cumsum()
    valid=(w0>0)&(w1>0)
    variance=np.full(256,-1.0)
    variance[valid]=(s0[valid]/w0[valid]-(total-s0[valid])/w1[valid])**2*w0[valid]*w1[valid]
    split=int(np.argmax(variance)) if valid.any() else int(g.flat[0])
    # Otsu split uses <= T and > T, unlike the global threshold boundary.
    return (g>split if foreground=="Bright" else g<=split),split

def adaptive(x,size=31,offset=8,foreground="Bright"):
    g=gray(x).astype(float)
    m=local_mean(g,size)
    return g>(m+offset) if foreground=="Bright" else g<(m-offset)

def binary(mask):
    return mask.astype(np.uint8)*255

def segmented(x,mask):
    return np.where(mask[...,None],rgb(x),0).astype(np.uint8)

def analyze(mask,min_area=30,connectivity=8):
    """Connected components; digital perimeter counts exposed 4-neighbor sides."""
    h,w=mask.shape
    seen=np.zeros_like(mask,dtype=bool)
    neighbors=[(-1,0),(1,0),(0,-1),(0,1)]
    if connectivity==8:
        neighbors+= [(-1,-1),(-1,1),(1,-1),(1,1)]
    objects=[]
    for sy,sx in zip(*np.nonzero(mask)):
        if seen[sy,sx]: continue
        q=deque([(int(sy),int(sx))]); seen[sy,sx]=True
        area=perim=0
        x0=x1=int(sx); y0=y1=int(sy)
        while q:
            y,x=q.popleft(); area+=1
            x0=min(x0,x); x1=max(x1,x); y0=min(y0,y); y1=max(y1,y)
            for dy,dx in neighbors:
                a,b=y+dy,x+dx
                inside=0<=a<h and 0<=b<w and mask[a,b]
                if not inside and abs(dx)+abs(dy)==1: perim+=1
                if inside and not seen[a,b]:
                    seen[a,b]=True; q.append((a,b))
        if area>=min_area:
            objects.append(dict(area=area,perimeter=perim,x=x0,y=y0,width=x1-x0+1,height=y1-y0+1))
    return sorted(objects,key=lambda o:(o['y'],o['x']))

def annotate(x,objects):
    im=Image.fromarray(rgb(x))
    draw=ImageDraw.Draw(im)
    for idx,o in enumerate(objects,1):
        x0,y0=o["x"],o["y"]
        draw.rectangle((x0,y0,x0+o["width"]-1,y0+o["height"]-1),outline="#00e5be",width=2)
        draw.rectangle((x0,y0,x0+22,y0+15),fill="#12372d")
        draw.text((x0+3,y0+2),str(idx),fill="white")
    return np.asarray(im).copy()
