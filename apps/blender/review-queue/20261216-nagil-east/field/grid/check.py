"""Dry-run both recipes on the same GIS polygons and published ground, without Blender."""
import importlib.util
import json
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace as NS
import sys

import numpy as np
import shapely as sh
from shapely.affinity import translate

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[5]
GIS=ROOT/'packages/gis'
ASSETS=ROOT/'packages/assets'
PREVIOUS=HERE/'../../r1/sources'
FILE='nagil-grid-review.json'
sys.path.extend([str(GIS),str(ROOT/'apps/blender')])
from test_studies import load,scene
from contact_audit import Surface
from road_audit import records
import nagil_grid as candidate

spec=importlib.util.spec_from_file_location('prior',PREVIOUS/'nagil_grid.py')
prior=importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)


class Vector(np.ndarray):
    @property
    def x(self):return self[0]
    @property
    def y(self):return self[1]


class Body(dict):
    def from_pydata(self,vertices,edges,faces):
        self.vertices=[NS(co=np.asarray(v,dtype=float)) for v in vertices]
        self.polygons=[NS(vertices=tuple(f)) for f in faces]

    def clear_geometry(self):
        self.vertices,self.polygons=[],[]


def run(module,k,m,rec,ground,glb,lot,colors):
    base=glb.nodes[k]['translation'][1]
    assert abs(rec['groundM']-base-55)<.001
    obj=Body(floors=rec['floors'])
    obj.name=k
    obj.location=np.array(rec['centroid']+[0.])-np.array([198450,534750,0.])
    obj.location=obj.location.view(Vector)
    obj.data=obj
    obj.from_pydata(np.asarray(m['vertices'])-obj.location,[],m['faces'])
    saved={}
    for part in glb.parts[k]:
        for mat,tris in glb.triangles(part,base):
            saved[k,part['extras']['layer'],mat]=(tris.reshape(-1,3).tolist(),np.arange(tris.size//3).reshape(-1,3).tolist())
    keep={name:v for name,v in saved.items() if name[1]=='Foundation'}
    assert keep
    coordinates,areas,labels,roofs,samples=[],[],[],[],[]
    def surface(e,n,*,clip):
        assert clip is False
        z=ground.heights(np.array([[e,n]]))[0]-base
        samples.append(float(z))
        assert np.isfinite(z)
        return z
    def component(layer):
        def add(mat,verts,faces=None):
            assert mat in colors
            v=np.asarray(verts)
            assert np.isfinite(v).all()
            if layer=='Roof':
                roofs.append((mat,v.tolist()))
                return
            coordinates.append(v)
            faces=faces or [tuple(range(len(v)))]
            ix=[[f[0],u,w] for f in faces for u,w in zip(f[1:-1],f[2:])]
            p,q,r=v[ix].transpose(1,0,2)
            ar=np.linalg.norm(np.cross(q-p,r-p),axis=1)/2
            assert ar.min()>1e-9,(mat,ar.min())
            areas.append(ar)
        return add
    def label(w,component,body,x,z,d,width,height,mat):
        assert mat in colors
        labels.append((body,mat,x,z,d))
        assert sh.contains_xy(lot,*np.array([w.p(x+t*width/2,d,z)[:2]for t in (-1,1)]).T).all()
    module.Pavement=lambda obj:surface
    module.lettering_on=label
    module.build(obj,component,rec['height'],saved)
    assert all(saved[name] is v for name,v in keep.items())
    pts=np.asarray([v.co+obj.location for v in obj.vertices])
    bottom=np.array([i for i,v in enumerate(m['vertices']) if v[2]==0])
    assert np.array_equal(pts[bottom],np.asarray(m['vertices'])[bottom])
    assert abs(pts[:,2].max()-rec['height'])<1e-6
    assert len(labels)==1 and labels[0][0]==('151' if k==candidate.TAN else '152')
    if module is candidate:
        if k==candidate.GRID:
            assert labels[0][2]<4.133-.613
            assert sum(len(v)>1000 for v in coordinates)==9
        else:
            assert labels[0][2]<.914 and labels[0][2]>.463
    v=np.concatenate(coordinates)
    assert v[:,2].max()<=rec['height']+.001
    assert sh.contains_xy(lot,*v[:,:2].T).all()
    low=v[v[:,2]<.75]
    gap=low[:,2]+base-ground.heights(low[:,:2])
    assert gap.min()>-.065,(k,gap.min(),low[gap.argmin()])
    shell=(pts.tolist(),[f.vertices for f in obj.polygons],roofs,saved)
    area=np.concatenate(areas)
    stats=dict(triangles=len(area),vertices=len(v),minimumAreaM2=round(float(area.min()),9),
               groundSamples=len(samples),minimumGapM=round(float(gap.min()),5),
               lotClearanceM=round(float(sh.distance(sh.points(v[:,:2]),lot.boundary).min()),5),
               highestDetailM=round(float(v[:,2].max()),5),bodyBaseCount=len(bottom),roofFaces=len(roofs),
               limits='현행 지형과 GIS 위의 수치 모델이다. 부품 수치는 기존 부품·지붕·문자 메시를 제외한다. 실제 문자·재질·가림과 보행은 미검수다.')
    return shell,stats


def main():
    docs=load(HERE/FILE)
    original=load(PREVIOUS/FILE)
    city=load(ASSETS/'map.json')
    assert list(docs)==list(candidate.KEYS)
    colors=load(ASSETS/'daylight.json')['colors']
    lots={r.PNU:translate(g,-198450,-534750) for r,g in records(15144894,'LP_PA_BBND')
          if r.PNU in {d['gis']['pnu'] for d in docs.values()}}
    source={m['name']:m for m in load(GIS/'generated/meshes.json') if m['name'] in docs}
    shapes={'B_'+str(item.BUL_MAN_NO):(item,g) for item,g in records(15146680,'TL_SPBD_BULD',buildings=True)
            if 'B_'+str(item.BUL_MAN_NO) in docs}
    with scene(ASSETS)as glb:
        ground=Surface(glb)
        for k,row in docs.items():
            rec=city['buildings'][k]
            item,shape=shapes[k]
            assert item.BD_MGT_SN==row['sourceBuildingNo'] and item.BULD_MNNM==int(row['sign'])
            assert np.allclose(rec['centroid'],[shape.centroid.x,shape.centroid.y],atol=.001,rtol=0.)
            assert lots[row['gis']['pnu']].covers(translate(shape,-198450,-534750))
            assert [s['panoid'] for s in row['fieldObservations']]==[1211808039]*3+['mtBc_GiOoSoaN9fpyZrkMw']
            assert all(row[f]==original[k][f] for f in ('gis','obstacles','sign','groundFit'))
            assert all(rec[f]==row['gis'][f] for f in ('height','floors','register','groundM'))
            assert row['reviewQueue']['status']=='pending' and not row['reviewQueue']['blenderChecked']
            for file,digest in row['gis']['sha256'].items():
                assert sha256((GIS/file).read_bytes()).hexdigest()==digest
            args=(k,source[k],rec,ground,glb,lots[row['gis']['pnu']],colors)
            old,_=run(prior,*args)
            new,stats=run(candidate,*args)
            assert new==old,(k,'r1 shell, roof, foundation or non-target mesh changed')
            print(k,stats)
            if '--update' in sys.argv:row['numericDraft']=stats
            else:assert row['numericDraft']==stats
    if '--update' in sys.argv:
        (HERE/FILE).write_text(json.dumps(docs,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
