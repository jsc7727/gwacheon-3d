"""Read-only ENU tests of the candidate, excluding Blender text outlines.

Run from the project root with packages/gis/.venv/bin/python -B.
"""
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
GIS = ROOT/'packages/gis'
BLENDER = ROOT/'apps/blender'
FIRST = HERE.parents[1]/'r1'
ASSETS = ROOT/'packages/assets'
sys.path[:0] = [str(GIS),str(BLENDER)]
from test_studies import scene, grade, load
from contact_audit import Surface
from frontage_grade import _surfaces


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def wall_source(path):
    spec = importlib.util.spec_from_file_location('audit_brick',path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def survey(key,mesh,plan,info,doc,tin,surface,glb):
    g = doc['gis']
    register = g['register']
    with (GIS/'source/register.csv').open() as f:
        row = next(r for r in csv.DictReader(f) if r['id']==register)
    assert row['main']==plan['address'].split()[-1]
    assert register==plan['register']==info['register']
    assert g['height']==float(row['height'])==info['height']==plan['height']
    assert g['floors']==int(row['floors'])==info['floors']==plan['floors']
    assert g['groundM']==info['groundM']
    base = grade(mesh,tin)
    assert abs(base+55-g['groundM'])<.0001
    assert g['meshSha256']==sha(GIS/'generated/meshes.json')
    assert g['registerExtractSHA256']==sha(GIS/'source/register.csv')
    for source in g['sources']:
        assert source['sha256']==sha(GIS/'source'/(source['url'].split('/')[-2]+'.zip'))
    queue = load(FIRST/'queue.json')
    entry = next(r for r in queue['entries'] if r['id']==key)
    assert entry['sha256']==sha(FIRST/entry['file'])
    assert entry['status']=='pending'
    # Interpolate a site-local subset of the same triangle sources used
    # by Pavement, then compare to an independent GLB Surface sample.
    pts = np.array(mesh['vertices'])
    low,high = pts[:,:2].min(0)-6,pts[:,:2].max(0)+6
    _,_,_,tri,a,b = _surfaces()
    active = tri[((a<=high)&(b>=low)).all(axis=1)].astype(float)
    e1,e2 = (active[:,1:]-active[:,:1]).transpose(1,0,2)
    det = e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]
    ok = np.abs(det)>1.e-9
    samples = []
    def pavement(x,y,clip=True):
        dx,dy = x-active[:,0,0],y-active[:,0,1]
        u = (dx*e2[:,1]-dy*e2[:,0])/np.where(ok,det,1)
        v = (dy*e1[:,0]-dx*e1[:,1])/np.where(ok,det,1)
        z = active[:,0,2]+e1[:,2]*u+e2[:,2]*v
        top = float(z[ok&(u>=-1.e-8)&(v>=-1.e-8)&(u+v<=1+1.e-8)].max())-base
        value = min(0,top) if clip else top
        samples.append((x,y,value+base-.012))
        return value
    roof = next(n for n in glb.parts[key] if n['extras']['layer']=='Roof')
    material,tris = next(glb.triangles(roof,base))
    def run(path):
        samples.clear()
        parts,letters = [],[]
        def lettering(submit,frame,text,mat,x,z,depth,w,h):
            letters.append((text,mat,frame(x,-depth,z),w,h))
        sys.modules['fieldwork'].lettering = lettering
        module = wall_source(path)
        # xiella imports the lettering function once by value.
        sys.modules['xiella'].lettering = lettering
        module.Pavement = lambda obj: pavement
        class Point(tuple):
            x=property(lambda self:self[0])
            y=property(lambda self:self[1])
            z=property(lambda self:self[2])
        class Obj(dict):
            name=key
            location=Point((0,0,0))
            data=SimpleNamespace(vertices=[SimpleNamespace(co=Point(p)) for p in pts])
        obj=Obj(floors=g['floors'])
        def component(layer):
            def emit(mat,vertices,faces=None):
                coords = np.array(vertices,dtype=float)
                assert np.isfinite(coords).all()
                if faces is None:
                    faces = [tuple(range(len(coords)))]
                parts.append((layer,mat,coords.tolist(),[tuple(f) for f in faces]))
            return emit
        slot = (key,'Roof',material)
        batches = {slot:(tris.reshape(-1,3).tolist(),np.arange(tris.size//3).reshape(-1,3).tolist())}
        before = repr(batches)
        module.build(obj,component,g['height'],batches)
        assert before==repr(batches)
        return obj,parts,letters
    old,oldparts,oldletters = run(FIRST/'sources/gail1_brick.py')
    obj,parts,letters = run(HERE/'gail1_brick.py')
    assert letters==oldletters and obj['profile']==old['profile']
    assert obj['street_walls']==(3 if key=='B_14192' else 6)
    # The r1 signed portico and both stair profiles are retained.
    def low_boxes(items):
        return [p for p in items if p[0] in ('Trim','Detail') and min(q[2] for q in p[2])<.01]
    if key=='B_423':
        # The bottom ends of the new sloping stair screens drop slightly
        # below the plinth reference while remaining clear of the local TIN.
        screens = [p for p in parts if p[:2]==('Detail','PearlWhite') and
                   len(p[2])==8 and len(p[3])==6 and p[3][0]==(0,1,2,3)]
        assert len(screens)==60
        xyz = np.array([v for _,_,pts,_ in screens for v in pts])
        clearance = float((xyz[:,2]+base-surface.heights(xyz[:,:2])).min())
        assert clearance>.12
        assert [p for p in low_boxes(parts) if p not in screens]==low_boxes(oldparts)
    else:
        clearance = None
    points = np.array(samples)
    gap = points[:,2]-surface.heights(points[:,:2])
    assert np.max(abs(gap+.012))<.002, (key,gap.min(),gap.max())
    vertices = np.array([v for _,_,pts,_ in parts for v in pts])
    assert vertices[:,2].max()<=g['height']+.0001
    triangles = []
    for layer,mat,verts,faces in parts:
        for face in faces:
            assert min(face)>=0 and max(face)<len(verts)
            triangles.extend((verts[face[0]],verts[i],verts[j]) for i,j in zip(face[1:],face[2:]))
    triangles = np.array(triangles)
    area = np.linalg.norm(np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0]),axis=1)*.5
    assert np.min(area)>1.e-10, (key,area.min())
    return dict(walls=obj['street_walls'],profile=obj['profile'],floorCalls=len(points),
                signedGapRangeM=[round(float(gap.min()),6),round(float(gap.max()),6)],
                triangles=len(triangles),minTriangleAreaM2=round(float(area.min()),10),
                sameLetterCalls=[x[0] for x in letters],highestFittingM=round(float(vertices[:,2].max()),6),
                stairScreenMinVertexClearanceM=None if clearance is None else round(clearance,6),
                obstacleCount=len(doc['obstacles']),r1BlendSHA256=entry['sha256'])


def main():
    sys.modules['fieldwork'] = ModuleType('fieldwork')
    docs = load(HERE/'gail1-brick-review.json')
    orig = load(FIRST/'sources/gail1-brick-review.json')
    assert docs.keys()==orig.keys()=={'B_14192','B_423'}
    plan = load(GIS/'generated/map.json')
    info = load(ASSETS/'map.json')
    meshes = {m['name']:m for m in load(GIS/'generated/meshes.json')}
    grid,origin,step,*_ = _surfaces()
    tin = dict(grid=grid,origin=origin,step=step)
    out = {}
    with scene(ASSETS) as glb:
        ground = Surface(glb)
        for key,doc in docs.items():
            for field in ('gis','obstacles','obstacleKinds','sign','addressEvidence'):
                assert doc[field]==orig[key][field]
            assert doc['gis']['origin']==plan['origin']==[198450,534750]
            assert doc['gis']['crs']==plan['crs']=='EPSG:5186'
            out[key] = survey(key,meshes[key],plan['buildings'][key],info['buildings'][key],
                              doc,tin,ground,glb)
    print(json.dumps(out,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
