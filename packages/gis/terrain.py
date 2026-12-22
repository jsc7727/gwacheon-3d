# /// script
# requires-python = ">=3.12,<3.14"
# dependencies = ["pyshp>=3", "numpy", "scipy", "rasterio", "pyproj", "shapely>=2.1"]
# ///
"""uv run terrain.py [directory containing cop.tif and 15129913.zip]"""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
import shapely as s

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source/terrain.json"
OUT = ROOT / "generated"
STEP = 10
DATUM = 55
X, Y = np.meshgrid(np.arange(-870, 871, STEP), np.arange(-820, 771, STEP))
NOTICE = ("produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence "
          "and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.")
SOURCES = {
    'cop.tif': ['2022-05-09', 'https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N37_00_E126_00_DEM/Copernicus_DSM_COG_10_N37_00_E126_00_DEM.tif',
                'f530dd28308ecd6c5ceb0405dc1ffb7113bcafdec30d023de50f16dc433a274f'],
    '15129913.zip': ['2026-06-25', 'https://www.data.go.kr/data/15129913/fileData.do',
                     '2e89e6d71396a9eea0b16bff03e95c643c6fb2e7a48b352324626c80118f318b']
}

def extract(folder):
    from scipy import ndimage as nd
    import shapefile, rasterio, pyproj
    for filename, (_, _, sha) in SOURCES.items():
        assert hashlib.sha256((folder/filename).read_bytes()).hexdigest() == sha
    points = []
    with shapefile.Reader(str(folder/'15129913.zip'), encoding='cp949', encodingErrors='replace') as reader:
        for item in reader.iterShapeRecords(bbox=(197500,533850,199400,535600)):
            x,y = item.shape.points[0]
            r = item.record
            if r.BSE_HGT:
                points.append([r.FTR_IDN, x-198450, y-534750, r.BSE_HGT, str(r.OBS_YMD)])
    with rasterio.open(folder/'cop.tif') as f:
        trans = pyproj.Transformer.from_crs(5186,4326,always_xy=True)
        a,b = (~f.transform)*trans.transform(X+198450,Y+534750)
        dsm = nd.map_coordinates(f.read(1),[b-.5,a-.5],order=1)
        assert 0 < dsm.min() and dsm.max() < 200
    SOURCE.write_text(json.dumps(dict(sources=SOURCES,notice=NOTICE,controls=points,
        crs="EPSG:5186 relative to 198450,534750",origin=[-870,-820],step=STEP,
        dsmCM=np.rint(dsm*100).astype(int).tolist()),ensure_ascii=False)+'\n')

def solid(m):
    v = np.array(m['vertices'])
    faces = np.array([f for f in m['faces'] if len(f)==3])
    return s.union_all(s.polygons(v[faces,:2]))

def sample(grid,x,y):
    """Barycentric interpolation. Diagonal from southwest to northeast."""
    u,v = (x-X.min())/STEP,(y-Y.min())/STEP
    i,j = np.clip(np.floor(u).astype(int),0,X.shape[1]-2), np.clip(np.floor(v).astype(int),0,X.shape[0]-2)
    a,b = np.clip(u-i,0,1), np.clip(v-j,0,1)
    return ((1-np.maximum(a,b))*grid[j,i] + np.minimum(a,b)*grid[j+1,i+1] +
            np.maximum(a-b,0)*grid[j,i+1] + np.maximum(b-a,0)*grid[j+1,i])

def grade(source, buildings, roads):
    from scipy import ndimage as nd
    raw = np.array(source['dsmCM'])/100
    # Suppress tree crowns and pre-development relief more strongly in built-up areas.
    sites = s.union_all([*buildings.values(),roads])
    developed = nd.gaussian_filter(s.contains_xy(sites.buffer(20),X,Y).astype(float),3)
    urban = nd.gaussian_filter(nd.percentile_filter(raw,20,size=13),5)
    hill = nd.gaussian_filter(nd.percentile_filter(raw,35,size=5),2)
    grid = urban*developed + hill*(1-developed)
    # Fit local residuals at the municipal control marks. Edge marks outside
    # the raster are retained in the archive but excluded from the fit.
    marks = [(x,y,z) for _,x,y,z,_ in source['controls'] if X.min()<=x<X.max() and Y.min()<=y<Y.max()]
    x,y,z = np.array(marks).T
    kernels = np.exp(-((X-x[:,None,None])**2+(Y-y[:,None,None])**2)/(2*115**2))
    matrix = np.stack([sample(k,x,y) for k in kernels], axis=1)
    grid += np.einsum('i,ijk->jk',np.linalg.solve(matrix+np.eye(len(x))*.012,z-sample(grid,x,y)),kernels)
    # Blend each site towards a level floor, preserving road continuity.
    delta, weight = np.zeros_like(grid), np.zeros_like(grid)
    for poly in buildings.values():
        l,b,r,t = poly.bounds
        mask = (X>=l-15)&(X<=r+15)&(Y>=b-15)&(Y<=t+15)
        d = s.distance(poly,s.points(X[mask],Y[mask]))
        w = np.clip(1-d/15,0,1)**2
        level = np.median(sample(grid,*s.get_coordinates(poly).T))
        delta[mask] += w*(level-grid[mask])
        weight[mask] += w
    grid += delta/np.maximum(weight,1)
    print("Control residuals (m)",np.round(sample(grid,x,y)-z,2))
    return np.round(grid-DATUM,4),len(marks)

def fit_urbanhub_frontage(grid, mesh, center):
    """Local slope estimate by C107/108. Hold the previously computed plinth,
    blend the outer column into the street and leave all control sites intact.
    No new measured heights are introduced here.
    """
    vertices=np.asarray(mesh['vertices'])
    edges=[f[:2] for f in mesh['faces'] if len(f)==4]
    samples=np.linspace(*vertices[edges,:2].transpose(1,0,2),31).reshape(-1,2)
    plinth=sample(grid,*samples.T).max()
    east,north=X-center[0],Y-center[1]
    front=(east>=25)&(east<=54)&(north>=-8)&(north<=18)
    assert front.sum()==9
    weight=np.where(east[front]>52,.38,1.)
    grid[front]=(grid[front]+(plinth-.027-grid[front])*weight).round(4)
    assert abs(sample(grid,*samples.T).max()-plinth)<.0001
    entry=sample(grid,center[0]+43.32,center[1]+.41)
    assert .01 < plinth-entry < .04


def river_surface(layers,deck):
    """Clip only the walking TIN, preserving the Blender surface under bridges.

    A centre test lets partial triangles replace the road height on one side
    and leaves holes in the bank on the other. Reuse the original 3D plane
    at every new vertex, so the clipped and rendered slopes coincide.
    """
    streams=[np.asarray(v,dtype=float)[f] for name,(v,f) in layers.items()
             if (name.startswith('River_') or name=='Water') and len(f)]
    if not streams:
        return [[],[]]
    tri=np.concatenate(streams)
    polygons=s.polygons(tri[:,:,:2])
    # Curbs and markings can project millimetres past the original road
    # edge. Use their rendered boundaries too, without widening all bridges.
    road=[np.asarray(v,dtype=float)[f,:2] for name,(v,f) in layers.items()
          if name.startswith(('Road','Width','Highway')) and len(f)]
    if road:
        patches=s.polygons(np.concatenate(road))
        relevant=np.unique(s.STRtree(polygons).query(patches,predicate='intersects')[0])
        s.prepare(deck)
        extra=patches[relevant][~s.covers(deck,patches[relevant])]
        if len(extra):
            deck=deck.union(s.union_all(extra))
    s.prepare(deck)
    touching=s.intersects(deck,polygons)
    parts=[tri[~touching]]
    cut=touching & ~s.covers(deck,polygons)
    if cut.any():
        outside=s.difference(polygons[cut],deck)
        pieces,owner=s.get_parts(s.constrained_delaunay_triangles(outside),return_index=True)
        keep=s.area(pieces)>1.e-10
        xy=s.get_coordinates(s.orient_polygons(pieces[keep])).reshape(-1,4,2)[:,:3]
        old=tri[cut][owner[keep]]
        normal=np.cross(old[:,1]-old[:,0],old[:,2]-old[:,0])
        assert (np.abs(normal[:,2])>1.e-10).all()
        delta=xy-old[:,:1,:2]
        dz=-np.einsum('ijk,ik->ij',delta,normal[:,:2])/normal[:,2,None]
        parts.append(np.dstack((xy,old[:,:1,2]+dz)))
    points,ids=np.unique(np.concatenate(parts).reshape(-1,3).round(8),axis=0,return_inverse=True)
    return [points.tolist(),ids.reshape(-1,3).tolist()]


def main():
    if len(sys.argv)>1: extract(Path(sys.argv[1]))
    src=json.loads(SOURCE.read_text())
    meshes=json.loads((OUT/'meshes.json').read_text())
    street=json.loads((OUT/'street.json').read_text())
    buildings={m['name']:solid(m) for m in meshes if m['material']=='Building'}
    # The two lower courtyards use the same rings as the building model.
    # Cut actual triangles, retaining the source heights and grid elsewhere.
    sys.path.insert(0,str(ROOT.parents[1]/'apps/blender'))
    from urbanhub import COURTS
    city=json.loads((OUT/'map.json').read_text())
    center=np.subtract(city['buildings']['B_12292']['centroid'],city['origin'])
    voids=s.union_all([s.Polygon(np.asarray(ring)+center) for ring in COURTS])
    assert buildings['B_12292'].contains(voids)
    # Transport paint and resurfacing do not establish new elevation controls.
    roads=s.from_wkb((OUT/'terrain-roads.wkb').read_bytes())
    channel=s.from_wkb((OUT/'river-corridor.wkb').read_bytes())
    deck=s.from_wkb((OUT/'river-bridges.wkb').read_bytes())
    from river_plan import Riverbed
    # Adding register heights to previously flat outlines supplies no new
    # elevation data. Keep the original set of terrain fitting footprints
    # and sample the new foundations on the same ground as their neighbours.
    late_titles=json.loads((ROOT/'height-review.json').read_text())['candidates']
    late_titles.update(json.loads((ROOT/'permit-review.json').read_text())['links'])
    assert all(k in buildings for k in late_titles)
    grid, count=grade(src,{k:p for k,p in buildings.items() if k not in late_titles},roads)
    fit_urbanhub_frontage(grid,next(m for m in meshes if m['name']=='B_12292'),center)
    bed=Riverbed(lambda x,y:sample(grid,x,y),channel,deck)
    xy=np.stack([X,Y],axis=2).reshape(-1,2)
    row=X.shape[1]
    start=np.arange(X.size).reshape(X.shape)[:-1,:-1].reshape(-1,1)
    tin=s.polygons(xy[np.concatenate([start+[0,1,row+1],start+[0,row+1,row]])])
    tree=s.STRtree(tin)
    model={'grid':grid.tolist(),'origin':[int(X.min()),int(Y.min())],'step':STEP,'layers':{},
           'meta':dict(datumM=DATUM,estimated=True,sourceResolutionM=30,controlCount=count,notice=NOTICE,
                       rangeM=[round(float(grid.min()+DATUM),2),round(float(grid.max()+DATUM),2)])}
    # Clip every ground decal to the identical TIN before triangulating. This
    # preserves millimetre offsets even for long, thin crossing and curb faces.
    for m in meshes+street['overlays']:
        name=m['name']
        if name.startswith(('B_','Roof_')):continue
        if '_' in name: name=name.split('_')[0]+'_'+m['material']
        poly=solid(m)
        if name=='Ground':
            # Preserve the 20 m measured-data margin of this terrain grid.
            # Boundary buildings were retained in full by centroid. Do not
            # add roads, lots or destinations beyond the GIS selection.
            margin=s.box(X.min(),Y.min(),X.max(),Y.max())
            assert margin.covers(poly) and all(margin.covers(p) for p in buildings.values())
            poly=margin.difference(voids).difference(channel)
        else:
            assert poly.intersection(voids).area<.0001,name
        if name.startswith('Garden_') or name in ('Forest','Park'):
            poly=poly.difference(channel)
        # Long river edges need samples at the local bends, not just at
        # intersections with the ground grid.
        river=name=='Water' or name.startswith('River_')
        if river:poly=s.segmentize(poly,2.5)
        pieces=s.intersection(tin[tree.query(poly)],poly)
        tris=s.get_parts(s.constrained_delaunay_triangles(pieces))
        tris=tris[s.area(tris)>1e-7]
        assert abs(s.area(tris).sum()-poly.area)<.01,name
        coords=s.get_coordinates(s.orient_polygons(tris)).reshape(-1,4,2)[:,:3,:]
        pts,ids=np.unique(coords.reshape(-1,2).round(5),axis=0,return_inverse=True)
        alt=bed.elevation(pts,wet=name=='Water') if river else sample(grid,*pts.T)+m['vertices'][0][2]
        assert len(set(v[2] for v in m['vertices']))==1
        model['layers'][name]=[np.column_stack([pts,alt.round(5)]).tolist(),ids.reshape(-1,3).tolist()]
    model['riverside']=bed.details()
    model['riverSurface']=river_surface(model['layers'],deck)
    for site in street['traffic']['sites']:
        x,y=site['x'],site['y']
        site['z']=round(float(sample(grid,x,y))-.08,4)
    model['signals']=street['traffic']['sites']
    print('River surface triangles',len(model['riverSurface'][1]),'strips',len(model['riverside']),'signal masts',len(model['signals']))
    print(model['meta'],list(model['layers']))
    (OUT/'terrain.json').write_text(json.dumps(model,separators=(',',':'))+'\n')

if __name__=='__main__': main()
