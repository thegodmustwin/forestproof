"""Geometry and identity failures, using only synthetic metadata."""
from copy import deepcopy
from types import SimpleNamespace
from unittest import TestCase, skipIf
from unittest.mock import Mock
from tools.sentinel_visibility import study_snapshot as s

try:
    from tools.sentinel_visibility import study_builder as b
except ModuleNotFoundError as exc:
    if exc.name not in {"rasterio","numpy"}:
        raise
    b = None


@skipIf(b is None,"Install the raster extra for native tests")
class NativeTests(TestCase):
    def setUp(self):
        name = "S2A_36MZE_20261213_0_L2A"
        stamp = s.DAYS[0]+"T08:00:00Z"
        prefix = b.rolling.ASSETS+"/36/M/ZE/2026/12/"+name+"/"
        self.row = dict(item=name,date=s.DAYS[0],time=stamp,url=prefix+"SCL.tif",etag='"'+"f"*32+'"')
        self.tci = dict(self.row,url=prefix+"TCI.tif")
        def asset(url, step):
            length = 109800//step
            return {"href":url,"gsd":step,"proj:shape":[length,length],
                    "proj:transform":[step,0,799980,0,-step,10000000],
                    "raster:bands":[dict(data_type="uint8",spatial_resolution=step,nodata=0)]*(1 if step==20 else 3),
                    "eo:bands":[dict(name=k) for k in ("B04","B03","B02")]}
        self.item = dict(id=name,collection="sentinel-2-l2a",properties={
            "platform":"sentinel-2a","datetime":stamp,"proj:epsg":32736,
            "s2:product_uri":"S2A_MSIL2A_20261213T070000_N0513_R001_T36MZE_20261213T110000.SAFE",
            "s2:datatake_id":"GS2A_20261213T070000_000001_N05.13","s2:processing_baseline":"05.13"},
            assets=dict(scl=asset(self.row["url"],20),visual=asset(self.tci["url"],10)))

    def test_crossed_items_bands_and_geometries(self):
        b.match(self.row,self.item,self.tci)
        for path, value in (
            (("properties","s2:datatake_id"),"GS2A_20261213T070005_000001_N05.13"),
            (("properties","s2:processing_baseline"),"04.00"),
            (("properties","datetime"),"2026-12-18T08:00:00Z"),
            (("properties","proj:epsg"),32737),
            (("assets","scl","proj:shape"),[5490,5489]),
            (("assets","visual","proj:transform",2),799985),
            (("assets","visual","eo:bands",0,"name"),"B03"),
            (("assets","visual","href"),self.row["url"]),
            (("assets","scl","raster:bands",0,"nodata"),4),
        ):
            obj = deepcopy(self.item)
            target = obj
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            with self.subTest(path=path),self.assertRaises(ValueError):
                b.match(self.row,obj,self.tci)

    def test_native_edges_and_invalid_data(self):
        from rasterio import Affine
        from rasterio.crs import CRS
        for step in (10,20):
            projection=Affine(step,0,799980,0,-step,10000000)
            bands = 3 if step==10 else 1
            src=SimpleNamespace(transform=projection,driver="GTiff",count=bands,dtypes=("uint8",)*bands,
                                width=109800//step,height=109800//step,crs=CRS.from_epsg(32736),
                                window_transform=lambda w: b.rio.windows.transform(w,projection))
            w, geo=b.geometry(src,step)
            self.assertEqual(geo["transform"][2:6:3],[900840,9949060])
            self.assertGreater(w.width*step,s.WIDTH*20)
            self.assertGreater(w.height*step,s.HEIGHT*20)
            src.transform=projection*Affine.translation(.5,0)
            with self.assertRaises(ValueError):
                b.geometry(src,step)
        with b.rio.MemoryFile() as mem:
            with mem.open(driver="GTiff",height=5490,width=5490,count=1,dtype="uint8",
                          transform=projection,crs="EPSG:32736",tiled=True,compress="DEFLATE",nodata=0) as dst:
                pixels=b.np.full((167,168),4,dtype="uint8")
                pixels[0,0]=0
                pixels[1,0]=9
                dst.write(pixels,1,window=w)
            mask,detail=b.classify(mem.read())
            self.assertEqual(s.unpack(mask).bit_count(),s.N-2)
            self.assertEqual(s.unpack(detail["valid"]).bit_count(),s.N-1)

    def test_gaps_are_not_zero_filled(self):
        rdr=b.Reader([(0,2,b"ab"),(2,3,b"c"),(4,5,b"d")],5)
        self.assertEqual(rdr.read(3),b"abc")
        with self.assertRaises(ValueError):
            rdr.read(1)
        with self.assertRaises(ValueError):
            b.colour_image(dict(total=12,ranges=[[0,7,"a"*64],[6,9,"b"*64]]),Mock())
