"""Representation, intensity transformations and quantitative measures."""
import numpy as np

def u8(x):
    return np.clip(np.rint(x), 0, 255).astype(np.uint8)

def rgb(x):
    return np.repeat(x[..., None], 3, axis=2) if x.ndim == 2 else x

def gray(x):
    # ITU-R BT.601 luma weights; input channels are ordered R, G, B.
    return x.copy() if x.ndim == 2 else u8(x.astype(float) @ [0.299, 0.587, 0.114])

def channel(x, index):
    return rgb(x)[..., index].copy()

def histogram(x):
    return np.bincount(gray(x).ravel(), minlength=256)

def stats(x):
    g = gray(x).astype(float)
    return dict(mean=float(g.mean()), variance=float(g.var()), std=float(g.std()),
                minimum=int(g.min()), maximum=int(g.max()), width=int(g.shape[1]),
                height=int(g.shape[0]), channels=1 if x.ndim == 2 else 3)

def quality(reference, result):
    if reference.shape[:2] != result.shape[:2]:
        raise ValueError("Image dimensions must match for quality metrics.")
    # Compare in RGB if either input is RGB; grayscale is replicated.
    a, b = (reference, result) if reference.ndim == result.ndim == 2 else (rgb(reference), rgb(result))
    mse = float(np.mean((a.astype(float) - b.astype(float))**2))
    return dict(mse=mse, psnr=None if mse == 0 else float(10*np.log10(255**2/mse)),
                identical=mse == 0)

def log_transform(x, strength=9):
    # Normalized log with endpoints fixed at 0 and 255.
    return u8(255*np.log1p(strength*gray(x).astype(float)/255)/np.log1p(strength))

def contrast_stretch(x, low=2, high=98):
    g = gray(x).astype(float)
    a, b = np.percentile(g, [low, high])
    return u8((g-a)*255/(b-a)) if b > a else u8(g)

def equalize(x):
    g = gray(x)
    counts = histogram(g)
    cdf = counts.cumsum()
    occupied = np.flatnonzero(counts)
    first = cdf[occupied[0]]
    if g.size == first:  # A constant image has no contrast to redistribute.
        return g
    lut = u8((cdf-first)*255.0/(g.size-first))
    return lut[g]
