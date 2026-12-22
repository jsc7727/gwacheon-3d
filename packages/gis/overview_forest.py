"""Windowed ESA/Sentinel tree cover for peripheral relief in the 3D web map.
Uses the saved sample bytes, not a satellite photograph or a tree inventory.
Run packages/gis/.venv/bin/python -B packages/gis/overview_forest.py --check.
"""
import argparse, hashlib, json, struct
import numpy as np
from pyproj import Transformer
import shapely as sh
from shapely.affinity import translate
from overview_streets import bridge_projection
from road_audit import ROOT, SRC, ASSETS, ORIGIN, load, official, digest
from test_studies import scene

SOURCE=ROOT/'source/overview-forest'
META=SOURCE/'windows.json'
OUT=ROOT.parents[1]/'apps/web/overview-forest.bin'
REPORT=ROOT/'overview-forest.json'

def raster(name):
    record=load(META)[name+'.bin']
    p=SOURCE/(name+'.bin')
    assert digest(p)==record['sha256']
    assert record['window'][2:]==record['shape'][::-1]
    data=np.frombuffer(p.read_bytes(),dtype=np.dtype(record['dtype']).newbyteorder('<'))
    return record,data.reshape(record['shape'])


def vegetation(img,e,n):
    samples={}
    for channel in ('red','nir','scl'):
        meta,band=raster(img+'-'+channel)
        assert meta['crs']=='EPSG:32652' and meta['earthsearch:boa_offset_applied']
        step,_,x,_,dy,y=meta['transform']
        r,c=np.floor((n-y)/dy).astype(int),np.floor((e-x)/step).astype(int)
        assert min(r.min(),c.min())>=0 and r.max()<len(band) and c.max()<band.shape[1]
        samples[channel]=band[r,c].astype(float)
    # earthsearch:boa_offset_applied=true. Do not subtract 1000 a second time.
    red,nir=samples['red'],samples['nir']
    ndvi=(nir-red)/np.maximum(nir+red,1)
    return (samples['scl']==4)&(red>0)&(nir>0)&(ndvi>.55),ndvi


def build():
    meta,wc=raster('worldcover')
    # Exact centres of WorldCover class 10 cells. Metric coordinates used for
    # all clipping and heights; native UTM coordinates for the two later dates.
    row,col=np.nonzero(wc==10)
    step,_,lon,_,dy,lat=meta['transform']
    x,y=Transformer.from_crs(meta['crs'],5186,always_xy=True).transform(lon+step*(col+.5),lat+dy*(row+.5))
    east,north=x-ORIGIN[0],y-ORIGIN[1]
    inside=(abs(east)<860)&(north>-810)&(north<760)
    x,y,east,north=(a[inside] for a in (x,y,east,north))
    utm=Transformer.from_crs(5186,32652,always_xy=True).transform(x,y)
    june,a=vegetation('S2C_52SCG_20260615_0_L2A',*utm)
    octo,b=vegetation('S2B_52SCG_20261008_0_L2A',*utm)
    candidates=june&octo
    # Exclude the common city and its mapped planting layers. The new visual
    # layer only fills areas around the existing mapped forest. Do not stack
    # crowns over the existing ones or turn a development site into a wood.
    layers=official()
    guards=[translate(g,-ORIGIN[0],-ORIGIN[1]) for g in
            (layers['build'],layers['walk'],layers['cars'],bridge_projection())]
    guards.extend(sh.from_wkb((SRC/f).read_bytes()) for f in ('river-corridor.wkb','river-bridges.wkb'))
    with scene(ASSETS) as g:
        for key,node in g.nodes.items():
            layer=node.get('extras',{}).get('layer')
            if not (key in ('Forest','Park','Water','Roads','RoadWidths','Highway_Cover','Road_Paving')
                    or layer in ('Garden','GardenGround','Grove','Riverside','Canopy','Trees')):continue
            for _,tri in g.triangles(node,0):
                polys=sh.polygons(tri[:,:,:2])
                if layer in ('Canopy','Trees','Grove'): # exclude their actual full projections
                    keep=sh.area(polys)>1.e-6
                    if keep.any():guards.append(sh.union_all(polys[keep],grid_size=.01))
                else:
                    guards.append(sh.union_all(polys[sh.area(polys)>1.e-6],grid_size=.01))
    forbidden=sh.union_all(guards,grid_size=.01)
    protection=forbidden.buffer(7.2,quad_segs=12)
    unblocked=candidates&~sh.intersects_xy(protection,east,north)
    points=sh.points(east[unblocked],north[unblocked])
    # Isolated pixels and small clusters are particularly prone to confusion
    # with ornamental shrubs and road medians.
    ii,jj=sh.STRtree(points).query(points,predicate='dwithin',distance=16)
    keep=np.flatnonzero(unblocked)[np.bincount(ii,minlength=len(points))>=5]
    terrain=load(SRC/'terrain.json')
    grid=np.asarray(terrain['grid'])
    u,v=(np.stack([east[keep],north[keep]],1)-terrain['origin']).T/terrain['step']
    i,j=u.astype(int),v.astype(int)
    u-=i;v-=j
    ground=(1-np.maximum(u,v))*grid[j,i]+np.minimum(u,v)*grid[j+1,i+1]+np.maximum(u-v,0)*grid[j,i+1]+np.maximum(v-u,0)*grid[j+1,i]
    vigour=np.minimum(a[keep],b[keep])
    z=np.stack([east[keep],north[keep],ground,vigour],axis=1).astype('<f4')
    assert len(z)>50 and np.isfinite(z).all()
    assert not sh.intersects_xy(forbidden.buffer(7),z[:,0],z[:,1]).any()
    raw=z.tobytes()
    info=dict(scope='외곽 수목 피복을 표현하는 웹 조감도 전용 레이어. 개별 수목의 좌표·높이·수종이나 현재 식생을 측량한 값이 아니다.',
        credit='© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021, 2026)',
        sources=['https://esa-worldcover.org/en/data-access','https://doi.org/10.5281/zenodo.7254221',
                 'https://creativecommons.org/licenses/by/4.0/','https://registry.opendata.aws/sentinel-2-l2a-cogs/'],
        samples='source/overview-forest/windows.json',samplesSha256=digest(META),
        dates=['2021','2026-06-15','2026-10-08'],crs='EPSG:5186',origin=ORIGIN,datumM=55,
        rule='WorldCover v200 class 10 셀 중심. 각 날짜에서 Sentinel-2 L2A SCL 4와 B08/B04 NDVI > 0.55를 모두 요구한다. 시가화 도형, 도로, 보도, 하천, 교량, 기존 조경과 수관에서 7.2m를 띄우고 반경 16m에 자신 포함 5개 이상인 표본만 쓴다.',
        resolutionM='명목 10m, SCL 20m. 수관 폭과 높이·미세한 굴곡은 표시를 위한 추정이다.',
        treeCoverSamples=len(x),bothScenes=int(candidates.sum()),unblocked=int(unblocked.sum()),shown=len(z),
        body='Little endian float32 east, north, local ground Z, minimum NDVI',output=OUT.name,sha256=hashlib.sha256(raw).hexdigest(),
        terrainSha256=digest(SRC/'terrain.json'),masterSha256=digest(ASSETS/'Gwacheon.glb'))
    return raw,info


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    raw,info=build()
    report=json.dumps(info,ensure_ascii=False,indent=2)+'\n'
    if args.check:
        assert raw==OUT.read_bytes() and report==REPORT.read_text()
    else:
        OUT.write_bytes(raw)
        REPORT.write_text(report)
    print({k:info[k] for k in ('treeCoverSamples','bothScenes','unblocked','shown','sha256')})
