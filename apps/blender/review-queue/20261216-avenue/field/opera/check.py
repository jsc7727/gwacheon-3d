"""Read-only check with the existing city shell and ground. No Blender API."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np
import shapely as sh

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
sys.path += [str(ROOT/'packages/gis'),str(ROOT/'apps/blender')]
from test_studies import scene,load,SRC
from contact_audit import Surface
from walk import polygon
import gail_opera as model


def ground_obstacle(e):
    l,r,d = model.TERRACE
    a,b,f = model.STAIRS
    assert a == l
    return [[round(float(v),5) for v in e.p(x,depth,0)[:2]]
            for x,depth in ((l,-.01),(l,f),(b,f),(b,d),(r,d),(r,-.01))]


def main():
    key = model.KEY
    assets = ROOT/'packages/assets'
    city = load(assets/'map.json')
    b = city['buildings'][key]
    assert (b['register'],b['floors'],b['height'],b['groundM']) == ('110811056',3,10.5,58.2609)
    assert city['origin']==[198450,534750] and city['terrain']['datumM']==55
    meshes = {m['name']:m for m in load(SRC/'meshes.json') if m['name'] in city['buildings']}
    xy = np.asarray(meshes[key]['vertices'])[:,:2]
    assert np.array_equal(xy[[13,12,9,8]],(*model.WEST,model.EAST[0],model.EAST[1]))
    with scene(assets) as glb:
        node = glb.nodes[key]
        pos = node['translation'][1]
        vs = np.unique(np.vstack([t for _,t in glb.triangles(node,pos)]).reshape(-1,3),axis=0)
        ground = Surface(glb)
        old = {}
        for part in glb.parts[key]:
            for mat,faces in glb.triangles(part,pos):
                old[key,part['extras']['layer'],mat] = (
                    faces.reshape(-1,3).tolist(),np.arange(faces.size//3).reshape(-1,3).tolist())
    class Body(dict):
        name = key
        location = np.zeros(3)
        data = NS(vertices=[NS(co=v) for v in vs])
    obj = Body(floors=3)
    samples = []
    def surface(x,y,*,clip):
        assert clip is False
        z = ground.heights(np.asarray([[x,y]]))[0]-pos
        samples.append(z)
        return z
    groups = {}
    def component(layer):
        def submit(mat,vs,faces=None):
            v = np.array(vs)
            f = [range(len(v))] if faces is None else list(faces)
            assert np.isfinite(v).all() and len(f)>0 and mat in colors
            groups.setdefault((layer,mat),[]).append(v)
            for face in f:
                assert len(set(face))==len(face)>=3
                p = v[list(face)]
                x = p[1:-1]-p[0]
                y = p[2:]-p[0]
                assert np.linalg.norm(np.cross(x,y),axis=1).min()>1.e-9,(mat,p)
        return submit
    colors = load(assets/'daylight.json')['colors']
    letters = []
    model.Pavement = lambda obj:surface
    sys.modules['fieldwork'] = NS(lettering=lambda submit,frame,text,mat,*args:letters.append((mat,text)))
    retained = {name:value for name,value in old.items() if name[1] in ('Foundation','Roof')}
    model.build(obj,component,b['height'],old)
    assert obj['profile']=='opera_garden' and len(retained)==2
    assert all(old[k] is value for k,value in retained.items())
    assert letters==[(m,s) for m in ('Obsidian','Frame') for s in ('OPERA','MUSEUM')]
    e = model.Front(obj,component,surface,model.EAST)
    ring = ground_obstacle(e)
    footprint = sh.Polygon(ring)
    assert footprint.is_valid and footprint.intersects(polygon(meshes[key]))
    assert not [k for k,v in meshes.items() if k!=key and footprint.intersects(polygon(v))]
    points = np.vstack([v for part in groups.values() for v in part])
    assert points[:,2].max() <= 10.50
    assert min(samples)>-.6 and max(samples)<.2
    evidence=HERE/'gail-opera-review.json'
    if evidence.exists():
        docs = load(evidence)
        assert set(docs)=={key}
        assert docs[key]['obstacles']==[ring] and docs[key]['sign']=='OPERA MUSEUM'
    print(json.dumps(dict(groups=len(groups),submittedVertices=len(points),highestM=points[:,2].max(),
                   surfaceSampleCount=len(samples),relativeSurfaceM=[min(samples),max(samples)],ring=ring,
                   obstacleAreaM2=footprint.area,otherBuildingIntersections=0,lettersRequested=letters),indent=2))


if __name__=='__main__':
    main()
