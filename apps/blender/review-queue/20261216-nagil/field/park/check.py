"""Numerical candidate test using the published mesh. It does not create text meshes or approve the drafts."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from hashlib import sha256

import numpy as np
import shapely as sh
from shapely.affinity import translate

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
GIS = ROOT / 'packages/gis'
ASSETS = ROOT / 'packages/assets'
sys.path.extend([str(ROOT/'apps/blender'), str(GIS)])
from contact_audit import Surface
from road_audit import records
from test_studies import load, scene
import nagil_parkview as model


def measure(glb, ground, colors, docs, city, meshes, lot, key):
    doc = docs[key]
    b = city['buildings'][key]
    gis = doc['gis']
    for name in ('floors', 'height', 'groundM', 'register'):
        assert b[name] == gis[name]
    assert gis['origin'] == city['origin'] == [198450,534750]
    assert gis['crs'] == city['crs'] == 'EPSG:5186'
    assert len(doc['fieldObservations']) == (9 if key==model.PARK else 5)
    assert doc['reviewQueue']['status']=='pending' and not doc['reviewQueue']['blenderChecked']
    assert doc['obstacles']==load(HERE/'../../r1/sources/nagil-parkview-review.json')[key]['obstacles']
    for filename,digest in gis['sha256'].items():
        assert sha256((GIS/filename).read_bytes()).hexdigest()==digest
    verts=np.asarray(meshes[key]['vertices'])
    edges=model.PARK_EDGES if key==model.PARK else model.MOY_EDGES
    assert doc['edgeIds'].keys()==edges.keys()
    for name,edge in edges.items():
        indices=doc['edgeIds'][name]
        assert np.array_equal(verts[[indices[0],indices[-1]],:2],edge)
        assert sh.LineString(edge).distance(sh.Point(verts[indices[1],:2]))<.002
    node = glb.nodes[key]
    base = node['translation'][1]
    assert abs(base-b['groundM']+city['terrain']['datumM'])<.001
    shell = np.unique(np.vstack([tris for _,tris in glb.triangles(node,base)]).reshape(-1,3),axis=0)
    assert abs(shell[:,2].max()-b['height'])<.001
    batches={}
    for part in glb.parts[key]:
        for mat,tris in glb.triangles(part,base):
            batches[key,part['extras']['layer'],mat]=(tris.reshape(-1,3).tolist(),np.arange(tris.size//3).reshape(-1,3).tolist())
    keep = {name:group for name,group in batches.items() if name[1] not in ('Facade','Trim','Glazing') or '_'.join(name) in model.KEEP}
    if key==model.PARK:
        def plaque():
            points,faces=batches[key,'Trim','Obsidian']
            a,b=model.PARK_EDGES['lobby']
            v=np.subtract(b,a)
            t=v/np.linalg.norm(v)
            pos=np.array(points)
            s,d=((pos[:,:2]-a)@np.column_stack((t,t[::-1]*[1,-1]))).T
            f=np.asarray(faces)
            mask=(s>4.01)&(s<6.71)&(d>.279)&(d<.691)&(pos[:,2]>4.319)&(pos[:,2]<4.871)
            return pos[f[mask[f].all(axis=1)]]
        fascia=plaque()
        assert len(fascia)==12
    class Body(dict):
        pass
    obj=Body(floors=b['floors'])
    obj.name=key
    obj.location=np.zeros(3)
    obj.data=SimpleNamespace(vertices=[SimpleNamespace(co=v) for v in shell])
    samples=[]
    def grade(east,north,*,clip):
        assert not clip
        z=ground.heights(np.array([[east,north]]))[0]-base
        assert np.isfinite(z)
        samples.append((east,north,z))
        return z
    points,areas,materials,labels=[],[],set(),[]
    def component(layer):
        def submit(mat, vertices, faces=None):
            v=np.asarray(vertices)
            assert mat in colors and np.isfinite(v).all()
            materials.add(mat)
            points.append(v)
            tri=[[f[0],u,w] for f in (faces if faces is not None else [list(range(len(v)))])
                 for u,w in zip(f[1:-1],f[2:])]
            p,q,r=v[tri].transpose(1,0,2)
            area=np.linalg.norm(np.cross(q-p,r-p),axis=1)/2
            assert area.min()>1.e-10,(layer,mat,area.min())
            areas.append(area)
        return submit
    def label(w,component,text,x,z,d,width,height,mat):
        assert mat in colors and text in doc['sign']
        assert key+'_Sign_'+mat not in model.KEEP
        labels.append(text)
        pts=np.asarray([w.p(x+s*width*.5,d,z+t*height*.5) for s in (-1,1) for t in (-1,1)])
        assert sh.contains_xy(lot,*pts[:,:2].T).all()
    model.Pavement=lambda obj:grade
    model.lettering_on=label
    model.build(obj,component,b['height'],batches)
    assert all(batches[name] is val for name,val in keep.items())
    if key==model.PARK: assert np.array_equal(fascia,plaque())
    assert all(name in ['_'.join(slot) for slot in keep] for name in doc['preservedMeshes'])
    assert sorted(labels)==sorted(['78-7'] if key==model.MOY else
        ['80',*'전자담배','bhc','CHICKEN','과천전자담배','bhc','CHICKEN','bhc','bhc'])
    p=np.concatenate(points)
    assert sh.contains_xy(lot,*p[:,:2].T).all()
    clearance=sh.distance(sh.points(p[:,:2]),lot.boundary)
    a=np.concatenate(areas)
    assert p[:,2].max()<=b['height']+.00001
    below=p[p[:,2]<1]
    level=below[:,2]+base-ground.heights(below[:,:2])
    assert level.min()>-.05,level.min()
    out=dict(triangles=len(a),vertices=len(p),minimumTriangleAreaM2=round(float(a.min()),9),
             highestRelativeM=round(float(p[:,2].max()),4),groundSamples=len(samples),
             groundEmbedM=round(float(-level.min()),4),lotClearanceM=round(float(clearance.min()),4),
             materials=sorted(materials),labelSlots=labels,
             limits='현재 공용 GLB의 원본과 지면에 새 부품을 수치 대입했다. 문자 위치는 배치 한계만 확인했고 글자 메시와 기존 부품은 수량에서 제외했다. Blender 검수는 별도다.')
    if key==model.PARK:
        canopy=p[np.isclose(p[:,2],3.557)]
        assert len(canopy)>=4
        out['awningMinClearanceM']=round(float((canopy[:,2]+base-ground.heights(canopy[:,:2])).min()),4)
        assert out['awningMinClearanceM']>3.5
    return out


def main():
    file=HERE/'nagil-parkview-review.json'
    docs=load(file)
    assert list(docs)==list(model.KEYS)
    lots={r.PNU:translate(g,-198450,-534750) for r,g in records(15144894,'LP_PA_BBND')
          if r.PNU in {d['gis']['pnu'] for d in docs.values()}}
    meshes={m['name']:m for m in load(GIS/'generated/meshes.json') if m['name'] in docs}
    city=load(ASSETS/'map.json')
    colors=load(ASSETS/'daylight.json')['colors']
    with scene(ASSETS) as glb:
        ground=Surface(glb)
        for key,doc in docs.items():
            out=measure(glb,ground,colors,docs,city,meshes,lots[doc['gis']['pnu']],key)
            print(key,out)
            if '--update' in sys.argv:
                doc['numericDraft']=out
            else:
                assert doc['numericDraft']==out
    if '--update' in sys.argv:
        file.write_text(json.dumps(docs,indent=2,ensure_ascii=False)+'\n')


if __name__=='__main__':
    main()
