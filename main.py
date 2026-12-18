"""Local browser-based GUI. No external server, internet connection or frameworks."""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import argparse,json,threading,webbrowser,time,os,socket
from pixelcore import files,basic
from pixelcore.catalog import CATALOG, process

ROOT=Path(__file__).resolve().parent
HOSTED = os.getenv("PIXELLAB_HOSTED") == "1"
MAX_REQUEST = (16 if HOSTED else 95)*1024*1024
PROCESS_SLOT = threading.BoundedSemaphore(1)
def encode_image(x):
    return files.data_url(files.png(x))

def inspect(data):
    x,size=files.decode(data)
    return dict(image=encode_image(x),stats=basic.stats(x),hist=basic.histogram(x).tolist(),bytes=size)

def run(payload):
    start=time.perf_counter()
    x,size=files.decode(payload["source"])
    ref,_=files.decode(payload["original"])
    out,details,extra,objects,download=process(x,payload["algorithm"],payload.get("params",{}),size)
    return dict(image=encode_image(out),stats=basic.stats(out),hist=basic.histogram(out).tolist(),
                quality=basic.quality(ref,out),input_quality=basic.quality(x,out),
                details=details,extras={k:encode_image(a) for k,a in extra.items()},
                objects=objects,download=files.data_url(download,"jpeg") if download else None,
                elapsed=round(1000*(time.perf_counter()-start),1))

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def send(self,raw,mime,status=200):
        self.send_response(status);self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(raw)));self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers();self.wfile.write(raw)
    def json(self,value,status=200):
        self.send(json.dumps(value,allow_nan=False).encode(),"application/json",status)
    def do_GET(self):
        route=self.path.split("?",1)[0]
        static={"/":("web/index.html","text/html; charset=utf-8"),"/app.css":("web/app.css","text/css"),"/app.js":("web/app.js","text/javascript"),
                "/samples/peppers.jpg":("samples/peppers.jpg","image/jpeg"),
                "/samples/low_contrast.png":("samples/low_contrast.png","image/png"),
                "/samples/objects.png":("samples/objects.png","image/png")}
        if route=="/health": self.json({"status":"ok"})
        elif route=="/api/catalog": self.json(CATALOG)
        elif route=="/" and HOSTED:
            body=(ROOT/"web/index.html").read_text(encoding="utf-8").replace("Local processing","Online processing").replace("Image analysis workspace","Image analysis workspace")
            body=body.replace('id="upload"','id="upload" title="Online: 1 MP, 8 MB maximum. Your image is sent to the processing server."')
            self.send(body.encode(),"text/html; charset=utf-8")
        elif route in static:
            path,mime=static[route]; self.send((ROOT/path).read_bytes(),mime)
        else: self.json({"error":"Not found"},404)
    def do_POST(self):
        if self.path not in ("/api/inspect","/api/process"):
            self.json({"error":"Not found"},404)
            return
        if HOSTED and self.headers.get_content_type() != "application/json":
            self.json({"error":"Expected a JSON request."},415)
            return
        if HOSTED and not PROCESS_SLOT.acquire(blocking=False):
            self.json({"error":"Server busy. Try again shortly."},503)
            return
        try:
            if HOSTED:
                self.connection.settimeout(30)
            n=int(self.headers.get("Content-Length",0))
            if n<=0 or n>MAX_REQUEST: raise ValueError("Invalid or oversized request.")
            p=json.loads(self.rfile.read(n))
            if self.path=="/api/inspect": self.json(inspect(p["data"]))
            elif self.path=="/api/process": self.json(run(p))
            else: self.json({"error":"Not found"},404)
        except (ValueError,KeyError,TypeError,OSError,OverflowError,files.Image.DecompressionBombError) as e:
            self.json({"error":str(e) or "Invalid image or parameters."},400)
        except Exception:
            self.json({"error":"Processing failed. Check the input and parameters."},500)
        finally:
            if HOSTED: PROCESS_SLOT.release()

def main():
    parser=argparse.ArgumentParser(description="Start PixelLab on your computer.")
    parser.add_argument("--port",type=int,default=int(os.getenv("PORT","8765")))
    parser.add_argument("--host",default="0.0.0.0" if HOSTED else "127.0.0.1")
    parser.add_argument("--no-browser",action="store_true")
    args=parser.parse_args()
    try: server=ThreadingHTTPServer((args.host,args.port),Handler)
    except OSError:
        if HOSTED: raise
        server=ThreadingHTTPServer((args.host,0),Handler)
    url=f"http://127.0.0.1:{server.server_port}"
    print(f"PixelLab is running at {url}\nKeep this window open; press Ctrl+C to stop.",flush=True)
    if not args.no_browser and not HOSTED: threading.Timer(.25,lambda:webbrowser.open(url)).start()
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()

if __name__=="__main__": main()
