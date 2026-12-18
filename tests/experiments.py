"""Reproduce the report's result images and measurements.
Run from project root: python tests/experiments.py
"""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from PIL import Image
from pixelcore import basic as b,spatial as s,color as c,regions as r,files
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"results"; OUT.mkdir(exist_ok=True)
def im(name): return np.array(Image.open(ROOT/"samples"/name))
def save(name,x): Image.fromarray(x).save(OUT/(name+".png"));return x
def q(a,x):return b.quality(a,x)
natural=im("peppers.jpg"); degraded=im("low_contrast.png"); shapes=im("objects.png")
data={}
for index,label in enumerate(("red","green","blue")): save("rgb_"+label,b.channel(natural,index))
save("grayscale",b.gray(natural))
for name,fn in [("log",lambda:b.log_transform(degraded)),("stretch",lambda:b.contrast_stretch(degraded)),("equalized",lambda:b.equalize(degraded))]:
    out=save(name,fn());data.setdefault("enhancement",{})[name]=b.stats(out)
data["enhancement"]["original"]=b.stats(degraded)
for name,noisy in [("gaussian",s.gaussian_noise(natural,20,42)),("impulse",s.impulse_noise(natural,5,42))]:
    save(name+"_noise",noisy)
    data[name]={"noisy":q(natural,noisy)}
    for method,out in [("mean",s.mean_filter(noisy,3)),("median",s.median_filter(noisy,3)),("gaussian",s.gaussian_filter(noisy,5,1.2)),("wiener",s.wiener(noisy,5,400 if name=="gaussian" else 0))]:
        save(name+"_"+method,out);data[name][method]=q(natural,out)
data["edges"]={}
noisy=s.gaussian_noise(natural,20,42)
for method in ["roberts","prewitt","sobel","laplacian","canny"]:
    def edge(x): return s.canny(x,1.2,35,80) if method=="canny" else s.edge_map(x,method,45)
    a=save("edge_"+method,edge(natural));z=save("edge_"+method+"_noise",edge(noisy))
    data["edges"][method]=[round(float((a>0).mean()*100),3),round(float((z>0).mean()*100),3)]
mask=save("global_mask",r.binary(r.threshold(shapes,128,"Dark")))
om,threshold=r.otsu(shapes,"Dark");save("otsu_mask",r.binary(om))
am=r.adaptive(shapes,31,8,"Dark");save("adaptive_mask",r.binary(am))
cm=c.color_mask(shapes,"RGB","#8d242b",35);save("color_mask",r.binary(cm));save("color_region",r.segmented(shapes,cm))
objects=r.analyze(mask>0,30,8);save("object_boxes",r.annotate(shapes,objects))
data["segmentation"]={"otsu_threshold":threshold,"global_foreground":int((mask>0).sum()),"otsu_foreground":int(om.sum()),"adaptive_foreground":int(am.sum()),"color_foreground":int(cm.sum()),"objects":objects}
hsi=c.rgb_to_hsi(natural);restored=c.hsi_to_rgb(hsi)
for i,label in enumerate(("hue","saturation","intensity")):save("hsi_"+label,b.u8(hsi[...,i]*(255/360 if i==0 else 255)))
save("complement",255-natural)
slice_,_=c.color_slice(natural,"RGB","#d83c32",75,0,25,25,"Gray");save("color_slice",slice_)
for space in ("RGB","HSI"):
    save("smooth_"+space,c.color_filter(natural,space=space,size=5))
    save("sharp_"+space,c.color_filter(natural,space=space,amount=1,sharpen=True))
data["hsi_roundtrip"]=q(natural,restored)
data["jpeg"]=[]
source_bytes=(ROOT/"samples/peppers.jpg").stat().st_size
for quality in (20,50,90):
    out,raw=files.jpeg(natural,quality)
    save(f"jpeg_{quality}",out);(OUT/f"jpeg_{quality}.jpg").write_bytes(raw)
    data["jpeg"].append(dict(quality=quality,bytes=len(raw),original_bytes=source_bytes,ratio=source_bytes/len(raw),**q(natural,out)))
(OUT/"measurements.json").write_text(json.dumps(data,indent=2))
print(json.dumps(data,indent=2))
