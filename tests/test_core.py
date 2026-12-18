"""Run: python -m unittest discover -s tests -v"""
import unittest
from pathlib import Path
from io import BytesIO
import numpy as np
from PIL import Image
from pixelcore import basic as b,spatial as s,color as c,regions as r,files
from pixelcore.catalog import CATALOG,process
from main import inspect,run
ROOT=Path(__file__).resolve().parents[1]

class NumericalTests(unittest.TestCase):
    def test_luma(self):
        x=np.array([[[255,0,0],[0,255,0],[0,0,255]]],np.uint8)
        np.testing.assert_array_equal(b.gray(x),[[76,150,29]])
    def test_rgb_grayscale_roundtrip(self):
        x=np.arange(15,dtype=np.uint8).reshape(3,5)
        np.testing.assert_array_equal(b.gray(b.rgb(x)),x)
    def test_histogram(self):
        x=np.array([[0,0,2],[2,2,255]],np.uint8)
        h=b.histogram(x); self.assertEqual(h.sum(),6); self.assertEqual(h[2],3)
    def test_log_endpoints(self):
        x=np.array([[0,128,255]],np.uint8)
        self.assertEqual(b.log_transform(x)[0,0],0)
        self.assertGreater(b.log_transform(x)[0,1],128)
        self.assertEqual(b.log_transform(x)[0,2],255)
    def test_stretch(self):
        np.testing.assert_array_equal(b.contrast_stretch(np.array([[60,90,120]],np.uint8),0,100),[[0,128,255]])
    def test_equalize(self):
        np.testing.assert_array_equal(b.equalize(np.array([[50,50,100,200]],np.uint8)),[[0,0,128,255]])
    def test_constants(self):
        x=np.full((8,9,3),73,np.uint8)
        for fn in (s.mean_filter,s.median_filter,s.gaussian_filter,s.sharpen,s.wiener):
            np.testing.assert_array_equal(fn(x),x)
        np.testing.assert_array_equal(b.equalize(x),b.gray(x))
    def test_mean_integral(self):
        x=np.arange(30).reshape(5,6).astype(np.uint8)
        np.testing.assert_allclose(s.local_mean(x,3),s.correlate(x,np.ones((3,3))/9))
    def test_median_impulse(self):
        x=np.full((5,5),100,np.uint8);x[2,2]=255
        self.assertEqual(s.median_filter(x)[2,2],100)
        self.assertEqual(s.mean_filter(x)[2,2],117)
    def test_gaussian_normalized(self):
        x=np.full((7,9),100,np.uint8)
        np.testing.assert_allclose(s.gaussian_float(x),x)
    def test_noise_reproducible(self):
        x=np.full((10,10),100,np.uint8)
        np.testing.assert_array_equal(s.gaussian_noise(x),s.gaussian_noise(x))
        np.testing.assert_array_equal(s.impulse_noise(x,0),x)
    def test_edge_constant(self):
        x=np.full((10,10),150,np.uint8)
        for key in list(s.KERNELS)+["laplacian"]:
            self.assertFalse(s.edge_map(x,key).any())
        self.assertFalse(s.canny(x).any())
    def test_edge_step(self):
        x=np.zeros((32,32),np.uint8);x[:,16:]=255
        for key in s.KERNELS:
            self.assertTrue(s.edge_map(x,key).any())
        out=s.canny(x);self.assertTrue(out[:,14:18].any());self.assertFalse(out[:,:10].any())
    def test_invalid_canny(self):
        with self.assertRaises(ValueError):s.canny(np.zeros((10,10)),low=100,high=50)
    def test_otsu_bimodal(self):
        x=np.array([[20,20,200,200]],np.uint8)
        mask,t=r.otsu(x)
        self.assertEqual(t,20);np.testing.assert_array_equal(mask,[[False,False,True,True]])
    def test_global(self):
        x=np.array([[49,50,51]],np.uint8)
        np.testing.assert_array_equal(r.threshold(x,50),[[False,True,True]])
        np.testing.assert_array_equal(r.threshold(x,50,"Dark"),[[True,False,False]])
    def test_adaptive(self):
        x=np.full((20,20),100,np.uint8)
        self.assertFalse(r.adaptive(x,9,5).any())
        x[10,10]=200;self.assertTrue(r.adaptive(x,9,5)[10,10])
    def test_shape_geometry(self):
        mask=np.zeros((10,10),bool);mask[2:5,3:7]=1
        self.assertEqual(r.analyze(mask,1,4),[dict(area=12,perimeter=14,x=3,y=2,width=4,height=3)])
    def test_connectivity(self):
        x=np.eye(3,dtype=bool)
        self.assertEqual(len(r.analyze(x,1,4)),3);self.assertEqual(len(r.analyze(x,1,8)),1)
    def test_hsi_primary_colors(self):
        x=np.array([[[255,0,0],[0,255,0],[0,0,255],[128,128,128],[0,0,0]]],np.uint8)
        hsi=c.rgb_to_hsi(x)
        np.testing.assert_allclose(hsi[0,:,0],[0,120,240,0,0],atol=1e-6)
        np.testing.assert_allclose(hsi[0,:,1],[1,1,1,0,0],atol=1e-6)
        np.testing.assert_array_equal(c.hsi_to_rgb(hsi),x)
    def test_hsi_random_roundtrip(self):
        x=np.random.default_rng(1).integers(0,256,(80,80,3),dtype=np.uint8)
        np.testing.assert_array_equal(c.hsi_to_rgb(c.rgb_to_hsi(x)),x)
    def test_color_hue_wrap(self):
        x=np.array([[[255,0,0],[0,255,0],[180,180,180]]],np.uint8)
        np.testing.assert_array_equal(c.color_mask(x,"HSI",hue=355,hue_width=10,min_sat=20),[[True,False,False]])
    def test_complement(self):
        x=np.array([[[50,100,255]]],np.uint8)
        out,*_=process(x,"complement",{},3)
        out,*_=process(out,"complement",{},3)
        np.testing.assert_array_equal(out,x)
    def test_metrics(self):
        a=np.zeros((2,2),np.uint8);b2=np.full((2,2),10,np.uint8)
        self.assertEqual(b.quality(a,b2)["mse"],100)
        self.assertAlmostEqual(b.quality(a,b2)["psnr"],10*np.log10(650.25))
        self.assertTrue(b.quality(a,a)["identical"])
    def test_formats(self):
        x=np.zeros((8,8,3),np.uint8)
        for format in ("PNG","BMP","TIFF","JPEG"):
            io=BytesIO(); Image.fromarray(x).save(io,format=format)
            decoded,size=files.decode(files.data_url(io.getvalue()))
            self.assertEqual(decoded.shape,x.shape);self.assertGreater(size,0)
    def test_jpeg(self):
        im=np.array(Image.open(ROOT/"samples/peppers.jpg"))
        _,high=files.jpeg(im,90);_,low=files.jpeg(im,20)
        self.assertLess(len(low),len(high))
    def test_demo_objects(self):
        x=np.array(Image.open(ROOT/"samples/objects.png"))
        self.assertEqual(len(r.analyze(r.threshold(x,128,"Dark"),30)),6)
    def test_all_catalog_operations(self):
        x=np.random.default_rng(8).integers(0,256,(32,32,3),dtype=np.uint8)
        for module in CATALOG:
            for operation in module["operations"]:
                with self.subTest(algorithm=operation["id"]):
                    out,*_=process(x,operation["id"],{},8192)
                    self.assertEqual(out.shape[:2],x.shape[:2]);self.assertEqual(out.dtype,np.uint8)
    def test_api(self):
        raw=files.data_url((ROOT/"samples/objects.png").read_bytes())
        self.assertEqual(inspect(raw)["stats"]["width"],600)
        output=run(dict(source=raw,original=raw,algorithm="components",params={"foreground":"Dark"}))
        self.assertEqual(output["details"]["Objects"],6)
        self.assertIn("annotated",output["extras"])
    def test_bad_parameter(self):
        with self.assertRaises(ValueError):
            process(np.zeros((8,8),np.uint8),"mean",{"size":4},100)

if __name__=="__main__":unittest.main()
