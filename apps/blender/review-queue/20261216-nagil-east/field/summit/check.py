"""Field candidate comparison without importing Blender or creating assets."""
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
import hashlib,json,sys
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
R1=HERE.parents[1]/'r1/sources'
BLENDER=HERE.parents[3]
BASE=BLENDER.parents[1]/'packages'
sys.path.extend(map(str,(BASE/'gis',BLENDER)))
from contact_audit import Surface
from road_audit import records
from test_studies import load,scene,grade
import nagil_summit as new
import two_lanes

spec=spec_from_file_location('summit_r1',R1/'nagil_summit.py')
old=module_from_spec(spec)
spec.loader.exec_module(old)

class Vec(np.ndarray):
    x=property(lambda self:self[0])
    y=property(lambda self:self[1])


class Mesh:
    def __init__(self,vertices,faces):
        self.from_pydata(vertices,[],faces)

    def clear_geometry(self):
        self.vertices=[]
        self.faces=[]

    def from_pydata(self,points,_,faces):
        self.vertices=[SimpleNamespace(co=np.asarray(v))for v in points]
        self.faces=faces

    def update(self):
        pass


class Body(dict):
    pass


def collect(module,key,mesh,row,base,surface,glb,materials):
    obj=Body(floors=row['floors'])
    obj.name=key
    obj.location=np.zeros(3).view(Vec)
    obj.data=Mesh(mesh['vertices'],mesh['faces'])
    batches={}
    for n in glb.parts[key]:
        for mat,t in glb.triangles(n,base):
            batches[key,n['extras']['layer'],mat]=(t.reshape(-1,3).tolist(),
                        np.arange(len(t)*3).reshape(-1,3).tolist())
    def original():
        data={str(slot):v for slot,v in batches.items() if slot[1] in
              ('Foundation','Equipment','Sign','Roof' if key==new.SUMMIT else '')}
        return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
    before=original()
    calls=[]
    signs=[]
    def letter(w,comp,text,x,z,d,width,height,mat):
        signs.append((text,x,z,d,width,height,mat,w.p(x,d,z)))
    def pavement(x,y,clip=True):
        z=surface.heights(np.array([[x,y]]))[0]-base
        assert np.isfinite(z)
        return min(0.,z)if clip else z
    def component(layer):
        def add(mat,points,faces=None):
            v=np.asarray(points)
            faces=faces or [tuple(range(len(v)))]
            assert mat in materials and layer in ('Facade','Glazing','Detail','Roof')
            assert np.isfinite(v).all() and v[:,2].max()<row['height']+.020
            assert all(0<=min(f)<=max(f)<len(v) and len(set(f))==len(f)>=3 for f in faces)
            calls.append((layer,mat,v,faces))
        return add
    with patch.object(module,'Pavement',lambda obj:pavement),patch.object(two_lanes,'lettering_on',letter):
        module.build(obj,component,row['height'],batches)
    assert before==original()
    return calls,signs[0],np.array([v.co for v in obj.data.vertices]),obj.data.faces


def audit(key,glb,surface,materials,original,mesh,row,terrain):
    info=load(HERE/'nagil-summit-review.json')[key]
    r1=load(R1/'nagil-summit-review.json')[key]
    for name in ('gis','sign','obstacles','obstacleKinds','preservedMeshes'):
        assert r1[name]==info[name]
    assert not info['reviewQueue']['blenderChecked'] and info['reviewQueue']['status']=='pending'
    base=grade(mesh,terrain)
    assert abs(base+55-row['groundM'])<.001
    assert all(row[k]==info['gis'][k] for k in ('height','floors','register','groundM'))
    assert round(original.area,3)==row['area']
    xy=np.round(sh.get_coordinates(original)-[198450,534750],3)
    assert set(map(tuple,xy))=={tuple(p[:2])for p in mesh['vertices'] if p[2]==0}
    args=key,mesh,row,base,surface,glb,materials
    prior,sign0,body0,faces0=collect(old,*args)
    current,sign1,body1,faces1=collect(new,*args)
    assert np.array_equal(body0,body1) and faces0==faces1
    assert body1[:,2].max()==row['height']
    assert set(map(tuple,xy))==set(map(tuple,body1[body1[:,2]==0,:2]))
    def roof(calls):
        return [(m,v.tobytes(),f)for g,m,v,f in calls if g=='Roof']
    assert roof(prior)==roof(current)
    assert sign0[0]==sign1[0]==info['sign'] and sign0[3:7]==sign1[3:7]
    triangles=np.asarray([v[[f[0],f[i-1],f[i]]]for _,_,v,faces in current
                          for f in faces for i in range(2,len(f))])
    areas=np.linalg.norm(np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0]),axis=1)*.5
    assert areas.min()>1.e-10
    stats=dict(vertices=sum(len(v)for _,_,v,_ in current),triangles=len(triangles),
               gradeM=round(float(base+55),4),minTriangleM2=round(float(areas.min()),10))
    if key==new.SUMMIT:
        assert sign0==sign1
        roads=np.concatenate([t for m,t in glb.triangles(glb.nodes['Roads'],0)])[:,:,:2]
        close=np.all(roads.min(axis=1)<[80,-130],axis=1)&np.all(roads.max(axis=1)>[42,-175],axis=1)
        paving=sh.union_all(sh.polygons(roads[close]))
        def contact(calls):
            samples=[]
            for g,m,v,faces in calls:
                if v[:,2].min()>.35:continue
                for face in faces:
                    for a,b in zip(face,(*face[1:],face[0])):
                        if max(v[a,2],v[b,2])>.35: continue
                        samples.append(np.linspace(v[a,:2],v[b,:2],9))
            p=sh.points(np.concatenate(samples))
            return float(max(sh.distance(p[sh.covers(paving,p)],paving.boundary),default=0.))
        stats['roadDepthOldM']=round(contact(prior),6)
        stats['roadDepthNewM']=round(contact(current),6)
        assert stats['roadDepthNewM']<=stats['roadDepthOldM']+.00001,stats
        f=new.Wall(SimpleNamespace(data=Mesh(mesh['vertices'],mesh['faces']),location=np.zeros(3)),
                   lambda name:None,None,new.SUMMIT_RUNS['front'])
        obstacle=sh.Polygon(info['obstacles'][0])
        pts=np.concatenate([v for g,m,v,faces in current if g=='Detail'])
        coords=np.array([f.local(x,y) for x,y,z in pts])
        keep=(coords[:,0]>3.8)&(coords[:,0]<4.99)&(coords[:,1]>.135)&(pts[:,2]<1.5)
        assert keep.any() and sh.covers(obstacle.buffer(.00001),sh.multipoints(pts[keep,:2]))
        stats['condenserPoints']=int(keep.sum())
    else:
        assert len(roof(current))==10
        assert abs(sign0[1]-.307)<1e-8 and abs(sign1[1]-2.9465)<1e-8
        assert sign1[1]-.23>2.674 and sign1[1]+.23<3.219
        assert set(load(BLENDER/'review-queue/batches.json')['20261216-nagil-east']['keep'])==set()
        stats['plate']={'oldENU':np.round(sign0[-1],6).tolist(),'newENU':np.round(sign1[-1],6).tolist(),
                        'deltaENU':np.round(np.subtract(sign1[-1],sign0[-1]),6).tolist(),
                        'localDeltaM':round(sign1[1]-sign0[1],6)}
    print(key,json.dumps(stats,ensure_ascii=False))


if __name__=='__main__':
    city=load(BASE/'assets/map.json')
    meshes={m['name']:m for m in load(BASE/'gis/generated/meshes.json')}
    terrain=load(BASE/'gis/generated/terrain.json')
    terrain['grid']=np.asarray(terrain['grid'])
    original={f'B_{r.BUL_MAN_NO}':g for r,g in records(15146680,'TL_SPBD_BULD',buildings=True)}
    materials=load(BASE/'assets/daylight.json')['colors']
    with scene(BASE/'assets') as glb:
        surface=Surface(glb)
        for key in new.KEYS:
            audit(key,glb,surface,materials,original[key],meshes[key],city['buildings'][key],terrain)
