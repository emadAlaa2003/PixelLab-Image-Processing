"""Pillow is used for file IO and the permitted JPEG codec demonstration."""
import base64,os
from io import BytesIO
import numpy as np
from PIL import Image,ImageOps

def decode(data):
    hosted=os.getenv("PIXELLAB_HOSTED") == "1"
    max_mb=8 if hosted else 30
    max_pixels=1_000_000 if hosted else 2_000_000
    raw=base64.b64decode(data.split(",",1)[-1],validate=True)
    if len(raw)>max_mb*1024*1024: raise ValueError(f"File exceeds {max_mb} MB.")
    with Image.open(BytesIO(raw)) as im:
        if im.width*im.height>max_pixels:
            raise ValueError(f"Use an image of at most {max_pixels//1_000_000} megapixel(s).")
        im=ImageOps.exif_transpose(im)
        if im.mode in ("L","1"):
            im=im.convert("L")
        else:
            im=im.convert("RGB")
        return np.array(im),len(raw)

def png(x):
    stream=BytesIO()
    Image.fromarray(x).save(stream,format="PNG")
    return stream.getvalue()

def data_url(raw,kind="png"):
    return "data:image/"+kind+";base64,"+base64.b64encode(raw).decode("ascii")

def jpeg(x,quality):
    stream=BytesIO()
    Image.fromarray(x).save(stream,format="JPEG",quality=quality)
    raw=stream.getvalue()
    with Image.open(BytesIO(raw)) as im:
        result=np.array(im)
    return result,raw
