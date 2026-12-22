"""Read-only numeric check of the two frontage proposals; no editor required."""
import csv
import json
import hashlib
from pathlib import Path
from types import SimpleNamespace
import sys

import numpy as np
import shapely as sh

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
GIS = ROOT/'packages/gis'
R1 = HERE.parents[1]/'r1'
sys.path[:0] = [str(GIS),str(HERE),str(R1/'sources')]
from contact_audit import Surface
from test_studies import scene, load
import nagil_gables as mod


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


class Mesh:
    def from_pydata(self,verts,edges,faces):
        self.vertices = [SimpleNamespace(co=np.asarray(v)) for v in verts]
        self.polygons = [SimpleNamespace(vertices=tuple(f)) for f in faces]

    def clear_geometry(self):
        self.vertices,self.polygons = [],[]

    def update(self):
        pass


class Origin:
    x,y=0.,0.

    def __array__(self,dtype=None,copy=None):
        return np.zeros(3,dtype=dtype)


class Parcel(dict):
    location = Origin()


def test(k,doc,info,mesh,surface,roads,city):
    ref = doc['gis']
    assert info['register']==ref['register']
    assert info['height']==ref['height']
    assert info['floors']==ref['floors']==3
    assert city['groundM']==ref['groundM']
    with (GIS/'source/register.csv').open() as f:
        row = next(r for r in csv.DictReader(f) if r['id']==ref['register'])
    assert float(row['height'])==ref['height'] and int(row['floors'])==3
    assert row['main']==info['address'].split()[-1]
    for name,h in ref['sha256'].items():
        assert digest(GIS/name)==h,name
    obj = Parcel(floors=3)
    obj.name = k
    obj.data = Mesh()
    obj.data.from_pydata(mesh['vertices'],[],mesh['faces'])
    g = ref['groundM']-55
    def pavement(x,y,*,clip):
        result = float(surface.heights(np.array([[x,y]]))[0])-g
        assert np.isfinite(result)
        return min(0.,result) if clip else result
    mod.Pavement = lambda obj:pavement
    def component(layer):
        def emit(mat,vertices,faces=None):
            v,f = groups.setdefault((k,layer,mat),([],[]))
            n = len(v)
            v.extend(vertices)
            if faces is None:
                faces = [tuple(range(len(vertices)))]
            f.extend(tuple(n+i for i in face) for face in faces)
        return emit
    groups = {(k,'Roof','Roof2'):([],[]),(k,'Equipment','Frame'):([],[])}
    initial = np.array(mesh['vertices'])
    mod.build(obj,component,info['height'],groups)
    after = np.array([v.co for v in obj.data.vertices])
    assert np.array_equal(initial[initial[:,2]==0],after[after[:,2]==0])
    assert after[:,2].max()==info['height']
    if k==mod.CHU:
        assert len(after)==16 and (k,'Roof','Roof2') not in groups
        assert (k,'Equipment','Frame') not in groups
    else:
        assert np.array_equal(initial,after) and (k,'Roof','Roof2') in groups
        assert (k,'Equipment','Frame') in groups
    ring = [p[:2] for p in mesh['faces'] if len(p)==4]
    base = sh.union_all(sh.polygons(initial[[f for f in mesh['faces'] if len(f)==3 and initial[f[0],2]==0],:2]))
    for i,j in ref['wallVertexPairs']:
        assert [i,j] in ring
    p = np.array([q for v,f in groups.values() for q in v])
    assert np.isfinite(p).all()
    assert p[:,2].max()<=info['height']+.00001
    triangles = []
    for name,(v,f) in groups.items():
        for face in f:
            assert min(face)>=0 and max(face)<len(v)
            triangles.extend((v[face[0]],v[a],v[b]) for a,b in zip(face[1:],face[2:]))
    t = np.array(triangles)
    area = np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)*.5
    assert area.min()>1.e-10
    q = p[p[:,2]<.32]
    gap = q[:,2]+g-surface.heights(q[:,:2])
    assert gap.min()>-.052 and (gap<-.01).any()
    clearance = float(sh.distance(sh.convex_hull(sh.MultiPoint(p[:,:2])),roads))
    assert clearance>0
    if k==mod.CHU:
        verts,faces = groups[k,'Roof','Zinc']
        z = np.array(verts)[faces]
        roof = sh.union_all(sh.polygons(z[:,:,:2]))
        assert base.symmetric_difference(roof).area<.00001
    return dict(profile=obj['profile'],baseAreaM2=round(base.area,8),preservedBaseVertices=7,
                bodyMaxM=round(float(after[:,2].max()),6),generatedMaxM=round(float(p[:,2].max()),6),
                vertices=len(p),triangles=len(t),minTriangleAreaM2=round(float(area.min()),11),
                embeddedCorners=int((gap<-.01).sum()),minimumGapM=round(float(gap.min()),6),
                roadClearanceM=round(clearance,5))


def main():
    docs = load(HERE/'nagil-gables-review.json')
    parent = load(R1/'sources/nagil-gables-review.json')
    info = load(GIS/'generated/map.json')['buildings']
    mesh = {m['name']:m for m in load(GIS/'generated/meshes.json') if m['name'] in docs}
    city = load(ROOT/'packages/assets/map.json')['buildings']
    assert docs.keys()==parent.keys()==set(mod.KEYS)
    out = {}
    with scene(ROOT/'packages/assets') as glb:
        ground = Surface(glb)
        for k,doc in docs.items():
            for f in ('sign','obstacles','addressRecord'):
                assert doc[f]==parent[k][f]
            bounds = np.array(mesh[k]['vertices'])[:,:2]
            roads = [np.concatenate([t for _,t in glb.triangles(n,0)])
                     for label,n in glb.nodes.items() if label=='Roads' or n.get('extras',{}).get('layer')=='Road']
            all_tri = np.concatenate(roads)[:,:,:2]
            keep = ((all_tri.min(1)<=bounds.max(0)+25)&(all_tri.max(1)>=bounds.min(0)-25)).all(1)
            near = sh.union_all(sh.polygons(all_tri[keep]))
            assert not near.is_empty
            out[k]=test(k,doc,info[k],mesh[k],ground,near,city[k])
    print(json.dumps(out,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
