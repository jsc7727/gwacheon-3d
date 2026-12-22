"""Numerical candidate checks only. Does not open or write Blender files."""
from collections import Counter
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import sys
from unittest.mock import patch

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
R1=HERE.parents[1]/'r1/sources'
BLENDER=HERE.parents[3]
PACKAGES=BLENDER.parents[1]/'packages'
sys.path.extend(map(str,(PACKAGES/'gis',BLENDER)))
from contact_audit import Surface
from road_audit import records
from test_studies import scene,load,grade
with patch.dict(sys.modules,fieldwork=SimpleNamespace(lettering=None)):
    import gail_ten as ten

class Body(dict):
    pass


def fit_plan(parcel,footprint):
    # Four approximate corners of the published plan thumbnail.
    # Used only as a discrepancy check. Never place model vertices from it.
    p=np.asarray(parcel.exterior.coords)[:-1]-[198450,534750]
    assert p.shape==(4,2)
    sw,nw,ne,se=(np.argmin(p[:,1]),np.argmin(p[:,0]),np.argmax(p[:,1]),np.argmax(p[:,0]))
    ref=p[[sw,nw,ne,se]]
    corners=np.array([[636,949,1],[212,305,1],[1538,261,1],[1639,949,1]])
    m=np.linalg.lstsq(corners,ref,rcond=None)[0]
    error=np.linalg.norm(corners@m-ref,axis=1)
    yard=sh.Polygon(np.array([[1144,599,1],[1493,599,1],[1541,924,1],[1144,924,1]])@m)
    front=sh.LineString(np.array([[652,850,1],[1127,850,1]])@m)
    assert error.max()<.23 and 8<footprint.intersection(yard).area<9
    return dict(maxResidualM=round(float(error.max()),4),yardSampleOverlapM2=round(yard.intersection(footprint).area,3),
                frontGapM=round(front.distance(footprint),3),frontLengthM=round(front.length,3))


def build(key,glb,surface,city,mesh,terrain,mats,parcel):
    old=load(R1/'gail-ten-review.json')[key]
    spec=load(HERE/'gail-ten-review.json')[key]
    assert all(spec[k]==old[k] for k in ('gis','sign','obstacles','obstacleKinds'))
    assert not spec['reviewQueue']['blenderChecked'] and spec['reviewQueue']['status']=='pending'
    row=city['buildings'][key]
    assert all(row[k]==spec['gis'][k] for k in ('register','height','floors','groundM'))
    assert tuple(f[0] for f in mesh['faces'] if len(f)==4)==ten.BASE[key]
    footprint=sh.Polygon(np.asarray(mesh['vertices'])[list(ten.BASE[key]),:2])
    # The district area is computed before rounding mesh vertices to mm.
    original=next(g for rec,g in records(15146680,'TL_SPBD_BULD',buildings=True)
                  if f'B_{rec.BUL_MAN_NO}'==key)
    assert round(original.area,3)==row['area']
    xy=np.round(sh.get_coordinates(original)-[198450,534750],3)
    assert set(map(tuple,xy))==set(map(tuple,sh.get_coordinates(footprint)))
    ground=grade(mesh,terrain)
    assert abs(ground+55-row['groundM'])<.001
    body=Body(floors=row['floors'])
    body.name=key
    body.location=SimpleNamespace(x=0,y=0)
    body.data=SimpleNamespace(vertices=[SimpleNamespace(co=p[:]) for p in mesh['vertices']],
                              polygons=[SimpleNamespace(vertices=f) for f in mesh['faces']])
    batches={}
    for node in glb.parts[key]:
        layer=node['extras']['layer']
        for mat,tris in glb.triangles(node,ground):
            batches[key,layer,mat]=(tris.reshape(-1,3).tolist(),np.arange(tris.shape[0]*3).reshape(-1,3).tolist())
    def fixed():
        saved={str(slot):v for slot,v in batches.items() if slot[1] in ('Roof','Equipment','Foundation','Sign')}
        return hashlib.sha256(json.dumps(saved,sort_keys=True).encode()).hexdigest()
    before=fixed()
    calls=[]
    signs=[]
    def pavement(x,y):
        z=surface.heights(np.array([[x,y]]))[0]-ground
        assert np.isfinite(z)
        return min(z,0.)
    def component(layer):
        def add(mat,v,faces=None):
            xyz=np.asarray(v)
            assert mat in mats and layer in ('Facade','Trim','Glazing','Detail')
            assert np.isfinite(xyz).all() and xyz[:,2].max()<=row['height']+.001
            faces=faces or [tuple(range(len(v)))]
            assert all(0<=min(f)<=max(f)<len(v) and len(set(f))==len(f)>=3 for f in faces)
            calls.append((layer,mat,xyz,faces))
        return add
    with patch.object(ten,'Pavement',lambda body:pavement), \
         patch.object(ten.Face,'text',lambda f,*args:signs.append(args)):
        ten.build(body,component,row['height'],batches)
    assert fixed()==before and [v.co for v in body.data.vertices]==mesh['vertices']
    assert signs==([('키움어린이집','Navy',8.431,9.222,.337,5.873,.863)] if key==ten.TEN else [])
    triangles=np.asarray([v[[f[0],f[i-1],f[i]]] for _,_,v,fs in calls for f in fs for i in range(2,len(f))])
    normal=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
    assert np.linalg.norm(normal,axis=1).min()>1e-10
    points=np.concatenate([v for _,_,v,_ in calls])
    lo=points[points[:,2]<0]
    gap=lo[:,2]-surface.heights(lo[:,:2])+ground
    assert gap.min()>-.013
    cnt=Counter((layer,mat)for layer,mat,v,_ in calls)
    summary=dict(calls=len(calls),triangles=len(triangles),vertices=len(points),groundM=round(float(ground+55),4),
                 belowBaseVertices=len(lo),minGapM=round(float(gap.min()),4))
    if key==ten.TEN:
        assert cnt['Facade','Crimson']==4 and len(ten.BLUE_SQUARES)==7
        assert sum(layer=='Trim' and mat=='Navy' and np.isclose(np.ptp(v[:,2]),.638)
                   for layer,mat,v,_ in calls)==7
        # The four raspberry sections span the two sides of a yellow door.
        assert sum(m=='Crimson' and r<=9.981 for _,r,m in ten.LOWER)==2
        assert sum(m=='Crimson' and l>=10.926 for l,_,m in ten.LOWER)==2
        front=[v[::2] for layer,mat,v,_ in calls if layer=='Facade' and mat=='Smoked' and v[:,2].min()<0]
        assert len(front)==1
        samples=np.linspace(front[0][:-1],front[0][1:],9).reshape(-1,3)
        dz=samples[:,2]-surface.heights(samples[:,:2])+ground
        assert -.015<dz.min()<=dz.max()<-.008
        summary['entranceGlass']=dict(samples=len(dz),gapRangeM=[round(float(x),5)for x in (dz.min(),dz.max())])
    else:
        assert cnt['Glazing','Pane2']==3
        assert sum(layer=='Trim' and mat=='Zinc' and np.isclose(np.ptp(v[:,2]),.361)
                   for layer,mat,v,_ in calls)==4
        a,b=np.array(mesh['vertices'])[[5,7],:2]
        t=(b-a)/np.linalg.norm(b-a)
        n=t[[1,0]]*[1,-1]
        fence=sh.Polygon(spec['obstacles'][0])
        assert ten.WALL==(1.763,12.554,1.295,1.603)
        # The existing polygon includes the leaf tips, coping and side lips.
        owned=points[(points[:,:2]-a)@n>1.1,:2]
        assert np.all(sh.covers(fence.buffer(.0001),sh.points(owned)))
        summary['wallVertices']=len(owned)
        summary['planFit']=fit_plan(parcel,footprint)
    print(key,json.dumps(summary,ensure_ascii=False))


if __name__=='__main__':
    assets=PACKAGES/'assets'
    city=load(assets/'map.json')
    meshes={m['name']:m for m in load(PACKAGES/'gis/generated/meshes.json')}
    terrain=load(PACKAGES/'gis/generated/terrain.json')
    terrain['grid']=np.asarray(terrain['grid'])
    mats=load(assets/'daylight.json')['colors']
    parcel=next(p for r,p in records(15144894,'LP_PA_BBND') if r.PNU=='4129010300100130050')
    with scene(assets) as glb:
        surface=Surface(glb)
        for key in ten.KEYS:
            build(key,glb,surface,city,meshes[key],terrain,mats,parcel)
