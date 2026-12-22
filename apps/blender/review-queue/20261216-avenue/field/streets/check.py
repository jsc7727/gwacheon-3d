"""Read-only geometry checks with the existing GLB shell and common GIS triangles.

packages/gis/.venv/bin/python -B apps/blender/review-queue/20261216-avenue/field/streets/check.py
No bpy. Capture label placements only. Source polygons do not represent an export.
"""
from collections import Counter, defaultdict
import csv
from functools import lru_cache
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
BLENDER=HERE.parents[3]
GIS=BLENDER.parents[1]/'packages/gis'
ASSETS=GIS.parent/'assets'
R1=HERE.parents[1]/'r1'
sys.path[:0]=[str(HERE),str(BLENDER),str(GIS)]

from contact_audit import Surface
from frontage_grade import _surfaces
from test_studies import grade,load,scene

KEYS=('B_13611','B_447','B_3113')


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def pavement(verts,base):
    """Use the terrain layers sampled in frontage_grade, not a flat test pad."""
    _,_,_,tri,lo,hi=_surfaces()
    keep=((lo<=verts[:,:2].max(axis=0)+8)&(hi>=verts[:,:2].min(axis=0)-8)).all(axis=1)
    local=tri[keep].astype(float)
    polygons=sh.polygons(local[:,:,:2])
    valid=sh.area(polygons)>1e-8
    surf=Surface.__new__(Surface)
    surf.tri=local[valid]
    surf.index=sh.STRtree(polygons[valid])
    samples=[]

    @lru_cache(maxsize=None)
    def sample(e,n,*,clip=True):
        z=float(surf.heights(np.array([[e,n]]))[0])-base
        assert np.isfinite(z)
        samples.append((e,n,z+base))
        return min(0.,z) if clip else z
    return sample,samples


def simulate(file,key,raw,xyz,source,paving,keep):
    spec=importlib.util.spec_from_file_location(file.stem,file)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.KEY==key
    assert set(getattr(mod,'KEEP',()))==keep
    labels=[]
    def label(w,component,text,x,z,d,width,height,mat):
        assert f'{key}_Sign_{mat}' not in keep
        assert width>0 and height>0
        labels.append(dict(text=text,material=mat,size=[width,height],wall=[x,d,z],
                           enu=list(w.p(x,d,z))))
    mod.lettering_on=label
    mod.Pavement=lambda obj:paving
    class Body(dict):
        name=key
        location=np.zeros(3)
        data=SimpleNamespace(vertices=[SimpleNamespace(co=v.copy()) for v in xyz])
    obj=Body(floors=source['floors'])
    batches={name:(points[:],faces[:]) for name,(points,faces) in raw.items()}
    submitted=defaultdict(list)
    def component(layer):
        assert layer in ('Trim','Facade','Detail','Glazing')
        def submit(mat,points,faces=None):
            name=(key,layer,mat)
            assert '_'.join(name) not in keep
            if faces is None:
                faces=[tuple(range(len(points)))]
            pts,fs=batches.setdefault(name,([],[]))
            for face in faces:
                assert len(face)>=3 and min(face)>=0 and max(face)<len(points)
                fs.append(tuple(i+len(pts) for i in face))
                submitted[name].append([points[i] for i in face])
            pts.extend(points)
        return submit
    mod.build(obj,component,source['height'],batches)
    assert np.array_equal(np.stack([p.co for p in obj.data.vertices]),xyz)
    assert obj['floors']==source['floors'] and not np.any(obj.location)
    protected={name for name in raw if name[1] in ('Foundation','Sign','Roof','Equipment')
               or '_'.join(name) in keep}
    assert keep<=set(map('_'.join,protected))
    for name in protected:
        assert raw[name]==batches[name],name
    polygons=[face for faces in submitted.values() for face in faces]
    positions=np.asarray([v for p in polygons for v in p])
    assert np.isfinite(positions).all() and positions[:,2].max()<=source['height']+.001
    for count in {len(p) for p in polygons}:
        p=np.asarray([p for p in polygons if len(p)==count])
        normals=np.cross(p[:,1:-1]-p[:,:1],p[:,2:]-p[:,:1])
        assert np.linalg.norm(normals.sum(axis=1),axis=1).min()>1e-9,(key,count)
    unremoved={k[1]+'_'+k[2]:len(f)-len(submitted.get(k,[])) for k,(p,f) in batches.items()
               if k in raw and k not in protected and len(f)>len(submitted.get(k,[]))}
    if key=='B_13611' and file.parent==HERE:
        assert not unremoved,unremoved
    extra={}
    if key=='B_447' and file.parent==HERE:
        axis=np.subtract(*mod.SOUTH[::-1])
        axis/=np.linalg.norm(axis)
        def plane(points):
            p=np.asarray(points)
            return np.stack(((p[...,:2]-mod.SOUTH[0])@axis,p[...,2]),axis=-1)
        # A positive projected gap also rules out a physical intersection.
        letter=plane(raw[(key,'Sign','Navy')][0]).reshape(-1,3,2)
        corner=sh.union_all(sh.polygons(plane(submitted[(key,'Trim','Aqua')])))
        gap=float(sh.distance(sh.polygons(letter),corner).min())
        assert gap>.05
        extra['curveToOriginalTextGapM']=round(gap,6)
    return labels,dict(sourcePolygons=len(polygons),layers=dict(Counter(k[1] for k,fs in submitted.items() for _ in fs)),
                       oldTrianglesRemaining=unremoved,
                       protected=sorted(map('_'.join,protected)),maxZ=round(positions[:,2].max(),5),**extra)


def main():
    queue=load(R1/'queue.json')
    recipe=queue['recipe']
    with (GIS/'source/register.csv').open() as fp:
        registry={r['id']:r for r in csv.DictReader(fp)}
    views=load(HERE/'observations.json')['views']
    assert len(views)==len({v['sha256'] for v in views})==15
    source=load(GIS/'generated/map.json')
    current=load(ASSETS/'map.json')
    terrain=load(GIS/'generated/terrain.json')
    terrain['grid']=np.asarray(terrain['grid'])
    meshes={m['name']:m for m in load(GIS/'generated/meshes.json') if m['name'] in KEYS}
    report={}
    assert len(current['buildings'])==435 and current['origin']==[198450,534750]
    assert terrain['meta']['datumM']==55
    with scene(ASSETS) as sc:
        exported=Surface(sc)
        for key in KEYS:
            py,doc,ids=next(row for row in recipe['sources'] if key in row[2])
            keep={name for name in recipe['keep'] if name.startswith(key+'_')}
            assert ids==[key]
            filename=doc+'-review.json'
            data=load(HERE/filename)
            assert list(data)==ids
            old=load(R1/'sources'/filename)[key]
            entry=next(item for item in queue['entries'] if item['id']==key)
            assert entry['status']=='pending' and digest(R1/entry['file'])==entry['sha256']
            evidence=data[key]['fieldReview']
            assert digest(R1/'sources'/filename)==evidence['reviewSHA256']
            assert digest(R1/'sources'/(py+'.py'))==evidence['moduleSHA256']
            assert set(evidence['keep'])==keep and not evidence['newGlyphs']
            assert {v['sha256'] for v in views if v['buildingId']==key}=={v['sha256'] for v in evidence['views']}
            assert data[key]['obstacles']==old['obstacles']
            assert data[key]['reviewQueue']['status']=='pending'
            assert data[key]['reviewQueue']['blenderChecked'] is False
            info=source['buildings'][key]
            record=current['buildings'][key]
            row=registry[info['register']]
            assert float(row['height'])==info['height'] and int(row['floors'])==info['floors']
            assert row['main']==info['address'].split()[-1]
            for field in ('height','floors','register','address','area'):
                assert record[field]==info[field]==sc.nodes[key]['extras'][field]
            base=grade(meshes[key],terrain)
            assert abs(record['groundM']-55-base)<.001
            xyz=np.unique(np.concatenate([t for _,t in sc.triangles(sc.nodes[key],base)]).reshape(-1,3),axis=0)
            assert abs(xyz[:,2].max()-info['height'])<.001
            for v in meshes[key]['vertices']:
                if v[2]==0:
                    assert np.min(np.linalg.norm(xyz-v,axis=1))<.001
            surface,samples=pavement(xyz,base)
            raw={}
            for node in sc.parts[key]:
                name=tuple(node['name'].rsplit('_',2))
                for _,t in sc.triangles(node,base):
                    assert name not in raw
                    raw[name]=(t.reshape(-1,3).tolist(),np.arange(3*len(t)).reshape(-1,3).tolist())
            before,a=simulate(R1/'sources'/(py+'.py'),key,raw,xyz,info,surface,keep)
            samples.clear()
            surface.cache_clear()
            after,b=simulate(HERE/(py+'.py'),key,raw,xyz,info,surface,keep)
            points=np.array(samples)
            dz=np.abs(exported.heights(points[:,:2])-points[:,2])
            assert np.isfinite(dz).all() and dz.max()<.001,(key,dz.max())
            assert len(before)==len(after) and a['protected']==b['protected']
            changes=[]
            for u,v in zip(before,after):
                if u!=v:
                    assert key=='B_447' and u['text']==v['text']=='8'
                    assert u['material']==v['material'] and u['size']==v['size']
                    changes.append(dict(before=u,after=v,delta=np.subtract(v['enu'],u['enu']).tolist()))
            assert len(changes)==int(key=='B_447')
            if changes:
                plate=evidence['addressPlate']
                assert plate['newAddress']==plate['oldAddress']==info['address']
                assert np.allclose(plate['delta'],changes[0]['delta'],atol=.0001)
            assert a!=b
            report[key]=dict(address=info['address'],register=info['register'],height=info['height'],
                             floors=info['floors'],groundM=record['groundM'],labels=len(after),moved=changes,
                             r1=a['sourcePolygons'],candidate=b,obstacles=len(old['obstacles']),
                             groundSamples=len(points),maxGradeDeltaM=round(float(dz.max()),7),
                             moduleSHA256=digest(HERE/(py+'.py')))
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
