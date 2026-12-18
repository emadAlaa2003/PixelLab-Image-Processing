"""Declarative algorithm catalog and validated dispatch (UI uses same schema)."""
from . import basic as b, spatial as s, color as c, regions as r, files
import numpy as np

def number(key,label,default,minimum,maximum,step=1):
    return dict(key=key,label=label,type="number",default=default,min=minimum,max=maximum,step=step)
def choice(key,label,default,options):
    return dict(key=key,label=label,type="select",default=default,options=options)
def size(default=3):
    return choice("size","Window size",default,[3,5,7,9,11,15])
def direction():
    return choice("foreground","Foreground", "Bright",["Bright","Dark"])
def seed():
    return number("seed","Random seed",42,0,999999)
def colparams():
    return [choice("mode","Color space","RGB",["RGB","HSI"]),
            dict(key="target",label="Target RGB color",type="color",default="#d83c32"),
            number("tolerance","RGB radius",75,0,441),
            number("hue","Hue center (degrees)",0,0,359),
            number("hue_width","Hue tolerance (degrees)",25,0,180),
            number("min_sat","Minimum saturation (%)",25,0,100)]
def op(id,label,description,*params):
    return dict(id=id,label=label,description=description,params=list(params))

CATALOG=[
 dict(id="representation",label="Representation",hint="Acquisition & channels",operations=[
    op("rgb","RGB representation","Represent the image as three 8-bit color channels."),
    op("gray","Grayscale","Convert RGB to luminance using weighted red, green and blue."),
    op("rgb_channel","RGB channel","Display one color plane as an intensity image.",choice("channel","Channel","Red",["Red","Green","Blue"])),
    op("histogram","Histogram","Inspect the distribution of original and output grayscale values.")]),
 dict(id="enhancement",label="Enhancement",hint="Intensity transforms",operations=[
    op("log","Log transformation","Expand dark levels and compress high intensities.",number("strength","Log strength",9,1,100)),
    op("stretch","Contrast stretching","Linearly map the selected percentiles to 0 and 255.",number("low","Lower percentile",2,0,49),number("high","Upper percentile",98,51,100)),
    op("equalize","Histogram equalization","Map intensity levels through the cumulative histogram.")]),
 dict(id="restoration",label="Filtering & noise",hint="Smoothing and restoration",operations=[
    op("mean","Mean filter","Replace each pixel with a local average.",size()),
    op("median","Median filter","Replace each sample with the middle value of its neighborhood.",size()),
    op("gaussian","Gaussian filter","Smooth using a normalized, distance-weighted Gaussian.",size(5),number("sigma","Sigma",1.2,.2,5,.1)),
    op("sharpen","Laplacian sharpening","Subtract the second derivative to enhance fine detail.",number("amount","Strength",1,0,3,.1)),
    op("wiener","Adaptive Wiener filter","Use local mean and variance to estimate the clean signal.",size(5),number("noise_variance","Noise variance (0 = estimate)",0,0,10000)),
    op("gaussian_noise","Gaussian noise","Add reproducible zero-mean Gaussian noise.",number("sigma","Noise standard deviation",20,0,100),seed()),
    op("impulse","Salt & pepper noise","Set a random fraction of pixels to black or white.",number("amount","Affected pixels (%)",5,0,50,.5),seed())]),
 dict(id="edges",label="Edge detection",hint="Spatial derivatives",operations=[
    *[op(k,l,"Calculate the derivative response and optionally threshold its normalized magnitude.",number("threshold","Threshold (0 = magnitude)",0,0,255)) for k,l in [("roberts","Roberts"),("prewitt","Prewitt"),("sobel","Sobel"),("laplacian","Laplacian")]],
    op("canny","Canny","Gaussian smoothing, gradient, thinning, double threshold and edge linking.",number("sigma","Gaussian sigma",1.2,.2,5,.1),number("low","Low threshold",35,1,254),number("high","High threshold",80,2,255))]),
 dict(id="segmentation",label="Segmentation",hint="Masks & foreground",operations=[
    op("global","Global thresholding","Separate foreground by a single intensity threshold.",number("value","Threshold",128,0,255),direction()),
    op("otsu","Otsu thresholding","Choose the threshold that maximizes between-class variance.",direction()),
    op("adaptive","Adaptive thresholding","Compare pixels with a local mean plus or minus an offset.",choice("size","Window size",31,[9,15,21,31,41,51]),number("offset","Offset",8,0,70),direction()),
    op("color_segment","Color segmentation","Select a region by RGB distance or circular HSI hue distance.",*colparams())]),
 dict(id="features",label="Feature analysis",hint="Statistics & measurements",operations=[
    op("statistics","Intensity statistics","Calculate mean, population variance, standard deviation and histogram."),
    op("components","Object measurements","Threshold the image and label connected foreground regions; measure area, perimeter and bounding box.",number("value","Threshold",128,1,255),direction(),number("min_area","Minimum area (pixels)",30,1,100000),choice("connectivity","Connectivity",8,[4,8]))]),
 dict(id="color",label="Color processing",hint="RGB and HSI",operations=[
    op("hsi_channel","HSI channel","Display hue, saturation or intensity using the lecture's HSI equations.",choice("channel","Channel","Hue",["Hue","Saturation","Intensity"])),
    op("hsi_roundtrip","RGB → HSI → RGB","Reconstruct RGB from HSI and measure round-trip accuracy."),
    op("complement","Color complement","Invert each color component: 255 minus the input sample."),
    op("slice","Color slicing","Preserve target colors while making other regions gray or black.",*colparams(),choice("background","Other colors","Gray",["Gray","Black"])),
    op("color_segment_hsi","Color mask","Extract selected RGB or HSI colors into a binary mask.",*colparams()),
    op("color_smooth","Color smoothing","Apply an average filter to RGB channels or HSI intensity only.",choice("space","Processing space","HSI",["RGB","HSI"]),size(5)),
    op("color_sharp","Color sharpening","Apply Laplacian sharpening to RGB channels or HSI intensity only.",choice("space","Processing space","HSI",["RGB","HSI"]),number("amount","Strength",1,0,3,.1))]),
 dict(id="compression",label="Compression",hint="JPEG & quality",operations=[
    op("jpeg","JPEG compression","Encode and decode JPEG at the chosen quality, then compare real byte sizes and reconstruction error.",number("quality","JPEG quality",60,1,100))])
]
OPS={o["id"]:o for m in CATALOG for o in m["operations"]}

def validate(key,params):
    if key not in OPS: raise ValueError("Unknown algorithm.")
    values={}
    for p in OPS[key]["params"]:
        value=params.get(p["key"],p["default"])
        if p["type"]=="number":
            value=float(value)
            if not np.isfinite(value) or not p["min"]<=value<=p["max"]:
                raise ValueError(p["label"]+" is outside its allowed range.")
            if p["step"]>=1:
                if not value.is_integer(): raise ValueError(p["label"]+" must be an integer.")
                value=int(value)
        elif p["type"]=="select":
            if value not in p["options"]: raise ValueError("Invalid "+p["label"])
        elif p["type"]=="color":
            if not isinstance(value,str) or len(value)!=7 or value[0]!="#": raise ValueError("Invalid color.")
            int(value[1:],16)
        values[p["key"]]=value
    return values

def process(x,key,params,input_bytes):
    p=validate(key,params); details={}; extra={}; download=None; mask=None; objects=[]
    if key in ("rgb","gray","histogram","statistics"):
        out=b.rgb(x).copy() if key=="rgb" else b.gray(x) if key=="gray" else x.copy()
    elif key=="rgb_channel": out=b.channel(x,["Red","Green","Blue"].index(p["channel"]))
    elif key=="log": out=b.log_transform(x,**p)
    elif key=="stretch": out=b.contrast_stretch(x,**p)
    elif key=="equalize": out=b.equalize(x)
    elif key in ("mean","median","gaussian","sharpen","wiener","gaussian_noise","impulse"):
        fn={"mean":s.mean_filter,"median":s.median_filter,"gaussian":s.gaussian_filter,"sharpen":s.sharpen,"wiener":s.wiener,"gaussian_noise":s.gaussian_noise,"impulse":s.impulse_noise}[key]
        out=fn(x,**p)
    elif key in s.KERNELS or key=="laplacian": out=s.edge_map(x,key,**p)
    elif key=="canny": out=s.canny(x,**p)
    elif key=="global": mask=r.threshold(x,**p)
    elif key=="otsu":
        mask,t=r.otsu(x,**p); details["Otsu threshold"]=t
    elif key=="adaptive": mask=r.adaptive(x,**p)
    elif key in ("color_segment","color_segment_hsi"): mask=c.color_mask(x,**p)
    elif key=="components":
        mask=r.threshold(x,p["value"],p["foreground"])
        objects=r.analyze(mask,p["min_area"],p["connectivity"])
        extra["annotated"]=r.annotate(x,objects)
        details["Objects"]=len(objects)
        details["Measured area (px)"]=sum(o["area"] for o in objects)
        details["Measured perimeter (px sides)"]=sum(o["perimeter"] for o in objects)
    elif key=="hsi_channel":
        hsi=c.rgb_to_hsi(x)
        index=["Hue","Saturation","Intensity"].index(p["channel"])
        out=b.u8(hsi[...,index]*(255/360 if index==0 else 255))
    elif key=="hsi_roundtrip": out=c.hsi_to_rgb(c.rgb_to_hsi(x))
    elif key=="complement": out=255-b.rgb(x)
    elif key=="slice":
        out,mask=c.color_slice(x,**p)
        extra["mask"]=r.binary(mask)
        details["Selected pixels"]=int(mask.sum())
        mask=None
    elif key in ("color_smooth","color_sharp"): out=c.color_filter(x,**p,sharpen=key=="color_sharp")
    elif key=="jpeg":
        out,download=files.jpeg(x,p["quality"])
        details={"Input file (bytes)":input_bytes,"JPEG file (bytes)":len(download),
                 "Size ratio (input / JPEG)":round(input_bytes/len(download),3),
                 "Size reduction (%)":round(100*(1-len(download)/input_bytes),2)}
    else: raise ValueError("Algorithm not implemented.")
    if mask is not None:
        out=r.binary(mask)
        extra["segmented"]=r.segmented(x,mask)
        details["Foreground pixels"]=int(mask.sum())
        details["Foreground (%)"]=round(100*float(mask.mean()),2)
    return out,details,extra,objects,download
