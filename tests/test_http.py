"""Exercise real loopback HTTP routes in one process."""
import unittest,threading,json,urllib.request,urllib.error
from http.server import ThreadingHTTPServer
from main import Handler,ROOT
from pixelcore.files import data_url,decode
from pixelcore.catalog import OPS
class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
        cls.url=f"http://127.0.0.1:{cls.server.server_port}"
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def get(self,path):
        with urllib.request.urlopen(self.url+path) as res:return res.read()
    def post(self,path,payload):
        req=urllib.request.Request(self.url+path,data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req) as res:return json.load(res)
    def test_routes(self):
        self.assertIn(b"Image comparison",self.get("/"))
        self.assertIn(b"function apply",self.get("/app.js"))
        self.assertIn(b".workarea",self.get("/app.css"))
        cat=json.loads(self.get("/api/catalog"));self.assertEqual(len(cat),8)
        self.assertEqual(sum(len(m["operations"]) for m in cat),len(OPS))
    def test_upload_chain_download(self):
        data=data_url(self.get("/samples/peppers.jpg"),"jpeg")
        original=self.post("/api/inspect",{"data":data})
        self.assertEqual(original["stats"]["width"],512)
        noisy=self.post("/api/process",{"source":data,"original":data,"algorithm":"impulse","params":{}})
        clean=self.post("/api/process",{"source":noisy["image"],"original":data,"algorithm":"median","params":{}})
        self.assertLess(clean["quality"]["mse"],noisy["quality"]["mse"])
        self.assertEqual(clean["stats"]["width"],512)
        j=self.post("/api/process",{"source":data,"original":data,"algorithm":"jpeg","params":{"quality":20}})
        self.assertTrue(j["download"].startswith("data:image/jpeg;base64,"))
        decoded,n=decode(j["download"]);self.assertEqual(n,j["details"]["JPEG file (bytes)"])
    def test_validation_error(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self.post("/api/inspect",{"data":"not an image"})
        self.assertEqual(cm.exception.code,400)
