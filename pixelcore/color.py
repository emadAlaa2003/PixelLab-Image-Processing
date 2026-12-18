"""HSI equations and color-space operations following the lecture."""
import numpy as np
from .basic import rgb,u8,gray
from .spatial import local_mean,correlate,LAP

def rgb_to_hsi(x):
    r,g,b=np.moveaxis(rgb(x).astype(float)/255,-1,0)
    total=r+g+b
    intensity=total/3
    saturation=np.divide(3*np.minimum(np.minimum(r,g),b),total,
                         out=np.ones_like(total),where=total>1e-12)
    saturation=1-saturation
    numerator=.5*((r-g)+(r-b))
    denom=np.sqrt(np.maximum((r-g)**2+(r-b)*(g-b),0))
    cosine=np.divide(numerator,denom,out=np.ones_like(total),where=denom>1e-12)
    theta=np.degrees(np.arccos(np.clip(cosine,-1,1)))
    hue=np.where(b<=g,theta,360-theta)%360
    hue=np.where(saturation<1e-12,0,hue)
    return np.stack([hue,saturation,intensity],axis=-1)

def hsi_to_rgb(hsi):
    h,s,i=np.moveaxis(hsi,-1,0)
    h=h%360
    sector=np.floor(h/120).astype(int)
    phi=np.radians(h-sector*120)
    l=i*(1-s)
    a=i*(1+s*np.cos(phi)/np.cos(np.pi/3-phi))
    b=3*i-l-a
    out=np.empty(hsi.shape,float)
    for j,channels in enumerate([(a,b,l),(l,a,b),(b,l,a)]):
        select=sector==j
        for c in range(3):
            out[...,c][select]=channels[c][select]
    return u8(out*255)

def color_mask(x,mode="RGB",target="#d83c32",tolerance=75,hue=0,hue_width=25,min_sat=25):
    if mode=="RGB":
        t=np.array([int(target[j:j+2],16) for j in (1,3,5)])
        return np.linalg.norm(rgb(x).astype(float)-t,axis=2)<=tolerance
    h,s,_=np.moveaxis(rgb_to_hsi(x),-1,0)
    d=np.abs((h-hue+180)%360-180)
    return (d<=hue_width)&(s>=min_sat/100)

def color_slice(x,mode,target,tolerance,hue,hue_width,min_sat,background="Gray"):
    mask=color_mask(x,mode,target,tolerance,hue,hue_width,min_sat)
    background=rgb(gray(x)) if background=="Gray" else np.zeros_like(rgb(x))
    return np.where(mask[...,None],rgb(x),background),mask

def color_filter(x,space="HSI",size=5,amount=1,sharpen=False):
    def f(a):
        return a-amount*correlate(a,LAP) if sharpen else local_mean(a,size)
    if space=="RGB":
        return u8(f(rgb(x).astype(float)))
    hsi=rgb_to_hsi(x)
    hsi[...,2]=np.clip(f(hsi[...,2]),0,1)
    return hsi_to_rgb(hsi)
