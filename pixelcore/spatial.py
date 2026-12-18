"""Explicit spatial correlation, noise, restoration, and derivative operators."""
from collections import deque
import numpy as np
from .basic import gray, u8

def correlate(image, kernel):
    """Slide weights over image (replicate border). Kernel need not be symmetric."""
    x = image.astype(float)
    kh, kw = kernel.shape
    h,w = x.shape[:2]
    pads = ((kh//2, kh-1-kh//2), (kw//2, kw-1-kw//2))
    if x.ndim == 3:
        pads += ((0,0),)
    p = np.pad(x, pads, mode="edge")
    out = np.zeros_like(x)
    for i in range(kh):
        for j in range(kw):
            if kernel[i,j]:
                out += kernel[i,j]*p[i:i+h,j:j+w]
    return out

def local_mean(x, size):
    """Integral image gives each square average in constant time per pixel."""
    r=size//2
    pads=((r,r),(r,r)) + (((0,0),) if x.ndim==3 else ())
    p=np.pad(x.astype(float),pads,mode="edge")
    z=np.pad(p, ((1,0),(1,0))+(((0,0),) if x.ndim==3 else ()))
    s=z.cumsum(0).cumsum(1)
    return (s[size:,size:]-s[:-size,size:]-s[size:,:-size]+s[:-size,:-size])/(size*size)

def mean_filter(x,size=3):
    return u8(local_mean(x,size))

def median_filter(x,size=3):
    # Work in strips to bound the temporary window array.
    r=size//2
    pads=((r,r),(r,r))+(((0,0),) if x.ndim==3 else ())
    p=np.pad(x,pads,mode="edge")
    out=np.empty_like(x)
    for y in range(0,x.shape[0],32):
        rows=min(32,x.shape[0]-y)
        windows=np.lib.stride_tricks.sliding_window_view(p[y:y+rows+2*r],(size,size),axis=(0,1))
        out[y:y+rows]=u8(np.median(windows,axis=(-2,-1)))
    return out

def gaussian_float(x,size=5,sigma=1.2):
    a=np.arange(size)-size//2
    k=np.exp(-a*a/(2*sigma*sigma))
    k/=k.sum()
    # A separable Gaussian uses horizontal and vertical 1-D masks.
    return correlate(correlate(x,k.reshape(1,-1)),k.reshape(-1,1))

def gaussian_filter(x,size=5,sigma=1.2):
    return u8(gaussian_float(x,size,sigma))

LAP=np.array([[0,1,0],[1,-4,1],[0,1,0]],float)
def sharpen(x,amount=1):
    return u8(x.astype(float)-amount*correlate(x,LAP))

def wiener(x,size=5,noise_variance=0):
    # Local adaptive Wiener estimate. 0 estimates noise from local variances.
    m=local_mean(x,size)
    v=np.maximum(local_mean(x.astype(float)**2,size)-m*m,0)
    n=float(noise_variance) if noise_variance>0 else float(v.mean())
    gain=np.maximum(v-n,0)/np.maximum(v,1e-12)
    return u8(m+gain*(x-m))

def gaussian_noise(x,sigma=20,seed=42):
    return u8(x.astype(float)+np.random.default_rng(seed).normal(0,sigma,x.shape))

def impulse_noise(x,amount=5,seed=42):
    y=x.copy()
    p=np.random.default_rng(seed).random(x.shape[:2])
    y[p < amount/200]=0
    y[(p >= amount/200)&(p < amount/100)]=255
    return y

KERNELS={
    "roberts": (np.array([[1,0],[0,-1]]),np.array([[0,1],[-1,0]])),
    "prewitt": (np.array([[-1,0,1],[-1,0,1],[-1,0,1]]),np.array([[-1,-1,-1],[0,0,0],[1,1,1]])),
    "sobel": (np.array([[-1,0,1],[-2,0,2],[-1,0,1]]),np.array([[-1,-2,-1],[0,0,0],[1,2,1]]))
}

def gradient(x,method="sobel"):
    kx,ky=KERNELS[method]
    gx,gy=correlate(x,kx),correlate(x,ky)
    return np.hypot(gx,gy),np.arctan2(gy,gx)

def normalized_response(m):
    peak=float(np.max(m))
    return m*255/peak if peak else np.zeros_like(m)

def edge_map(x,method,threshold=0):
    g=gray(x)
    mag=np.abs(correlate(g,LAP)) if method=="laplacian" else gradient(g,method)[0]
    n=normalized_response(mag)
    return u8(n) if threshold==0 else np.where(n>=threshold,255,0).astype(np.uint8)

def canny(x,sigma=1.2,low=35,high=80):
    """Gaussian smoothing -> Sobel -> NMS -> dual thresholds -> 8-neighbor hysteresis."""
    if low>=high: raise ValueError("Canny low threshold must be below high.")
    sm=gaussian_float(gray(x),5,sigma)
    mag,ang=gradient(sm)
    mag=normalized_response(mag)
    deg=(np.rad2deg(ang)+180)%180
    nms=np.zeros_like(mag)
    p=np.pad(mag,1)
    h,w=mag.shape
    directions=[(((deg<22.5)|(deg>=157.5)),(0,-1),(0,1)),
                (((deg>=22.5)&(deg<67.5)),(-1,-1),(1,1)),
                (((deg>=67.5)&(deg<112.5)),(-1,0),(1,0)),
                (((deg>=112.5)&(deg<157.5)),(-1,1),(1,-1))]
    for select,(a,b),(c,d) in directions:
        keep=select & (mag>=p[1+a:1+a+h,1+b:1+b+w]) & (mag>=p[1+c:1+c+h,1+d:1+d+w])
        nms[keep]=mag[keep]
    nms[[0,-1],:]=0
    nms[:,[0,-1]]=0
    strong=nms>=high
    weak=nms>=low
    visited=strong.copy()
    queue=deque(zip(*np.nonzero(strong)))
    while queue:
        y,xpos=queue.popleft()
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                r,c=y+dy,xpos+dx
                if 0<=r<h and 0<=c<w and weak[r,c] and not visited[r,c]:
                    visited[r,c]=True
                    queue.append((r,c))
    return visited.astype(np.uint8)*255
