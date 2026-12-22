"""Read-only draft check. Run with packages/gis/.venv/bin/python -B."""
from collections import namedtuple
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
BLENDER = HERE.parents[3]
PACKAGES = BLENDER.parents[1]/'packages'
sys.path.extend(map(str,(PACKAGES/'gis',BLENDER)))
from test_studies import scene,load,grade
from contact_audit import Surface

# The fieldwork font API is Blender-only. Capture calls without creating
# glyphs and compare positions to r1. Only test the two candidate builds.
with patch.dict(sys.modules, fieldwork=SimpleNamespace(lettering=None)):
    import gail_won as module

Vec = namedtuple('Vec','x y z')
class Body(dict):
    pass


def check(key,glb,surface,city,meshes,terrain,materials):
    spec = load(HERE/'gail-won-review.json')[key]
    r1 = load(HERE.parents[1]/'r1/sources/gail-won-review.json')[key]
    assert all(spec[k]==r1[k] for k in ('gis','obstacles','obstacleKinds','sign'))
    assert spec['reviewQueue']['status']=='pending' and not spec['reviewQueue']['blenderChecked']
    row = city['buildings'][key]
    assert all(row[k]==spec['gis'][k] for k in ('register','groundM','height','floors'))
    mesh = meshes[key]
    assert tuple(f[0] for f in mesh['faces'] if len(f)==4)==module.BASE[key]
    for i,p in module.XY[key].items():
        assert tuple(mesh['vertices'][i][:2])==p
    base = grade(mesh,terrain)
    assert abs(base+55-row['groundM'])<.001
    obj = Body(floors=row['floors'])
    obj.name = key
    obj.location = Vec(0,0,0)
    obj.data = SimpleNamespace(vertices=[SimpleNamespace(co=Vec(*v)) for v in mesh['vertices']])
    node = glb.nodes[key+'_Roof_Zinc']
    roof = np.concatenate([t for _,t in glb.triangles(node,base)]).reshape(-1,3).tolist()
    before = sha256(json.dumps(roof).encode()).hexdigest()
    batches = {(key,'Roof','Zinc'):(roof,[])}
    calls,signs = [],[]
    def component(layer):
        def add(mat,xyz,faces=None):
            assert mat in materials and layer in ('Facade','Trim','Glazing','Detail')
            v = np.asarray(xyz)
            assert np.isfinite(v).all() and v[:,2].max()<row['height']
            cells = faces or [tuple(range(len(v)))]
            for face in cells:
                assert len(set(face))==len(face)>=3 and 0<=min(face)<=max(face)<len(v)
            calls.append((layer,mat,v,cells))
        return add
    def pavement(x,y):
        z = surface.heights(np.array([[x,y]]))[0]-base
        assert np.isfinite(z)
        return min(z,0.)
    with patch.object(module,'Pavement',lambda obj:pavement), \
         patch.object(module.Face,'text',lambda f,*a:signs.append(a)):
        module.build(obj,component,row['height'],batches)
    assert sha256(json.dumps(roof).encode()).hexdigest()==before
    assert [v.co for v in obj.data.vertices]==[Vec(*v) for v in mesh['vertices']]
    assert obj['street_walls']==len(module.XY[key])-1
    assert signs==([('36-1','Frame',.802,1.549,.259,.517,.183)] if key==module.WON else [])
    triangles=np.array([v[[f[0],f[i-1],f[i]]] for _,_,v,faces in calls for f in faces
                        for i in range(2,len(f))])
    normal=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
    assert np.linalg.norm(normal,axis=1).min()>1e-9
    v=np.concatenate([a for _,_,a,_ in calls])
    print(key,'calls',len(calls),'vertices',len(v),'triangles',len(triangles),
          'z',v[:,2].min(),v[:,2].max(),'grade',base+55)
    # Includes buried landscaping. Do not conflate this with a door test.
    z = v[:,2]
    low = (z<0)
    clipped = surface.heights(v[low,:2])-base
    gaps = z[low]-clipped
    assert np.isfinite(gaps).all()
    print('below plinth vertices',len(gaps),'lowest gap',gaps.min())
    trim = np.concatenate([a for _,mat,a,_ in calls if not mat.startswith('Leaf')])
    trim = trim[trim[:,2]<0]
    gaps = trim[:,2]-surface.heights(trim[:,:2])+base
    print('without shrubs',len(gaps),'lowest gap',gaps.min())
    assert gaps.min()>-.013
    door = [a[::2] for layer,mat,a,_ in calls
            if layer=='Facade' and mat=='Smoked' and a[:,2].min()<0]
    if key==module.SCHOOL:
        assert len(door)==1
        strip = door[0]
        points=np.linspace(strip[:-1],strip[1:],9).reshape(-1,3)
        gap=points[:,2]-surface.heights(points[:,:2])+base
        assert gap.min()>-.014 and gap.max()<-.009
        print('door glass contact',len(gap),gap.min(),gap.max())
    if key==module.WON:
        assert sum(mat=='Obsidian' and len(v)==32 and len(faces)==16
                   for _,mat,v,faces in calls)==60
        assert sum(mat=='Zinc' and len(v)==28 for _,mat,v,faces in calls)==6
        a,b=(np.asarray(module.XY[key][i]) for i in (29,28))
        axis=(b-a)/np.linalg.norm(b-a)
        normal=axis[[1,0]]*[1,-1]
        for _,mat,v,_ in calls:
            if mat=='PearlWhite' and len(v)==8:
                depth=(v[:,:2]-a)@normal
                assert depth.min()>.356 and depth.max()<.756
        for j,k,x in module.EAST_UNITS:
            assert abs(x)+.416<module.EAST_BAYS[k][1]/2
    else:
        a,b=(np.asarray(module.XY[key][i]) for i in (15,14))
        axis=(b-a)/np.linalg.norm(b-a)
        glass=[v for layer,_,v,_ in calls if layer=='Glazing']
        assert sum(len(v)==3 for v in glass)==4
        lights=[(v[:,:2]-a)@axis for v in glass if np.isclose(v[:,2].min(),.424)]
        assert len(lights)==3 and np.allclose([q.min() for q in lights],
                                              np.linspace(11.437,15.524,4)[:-1])
        assert all(np.isclose(np.ptp(x),(15.524-11.437)/3) for x in lights)
        assert sum(len(v)==9 and len(faces)==12 for _,_,v,faces in calls)>50


if __name__=='__main__':
    city = load(PACKAGES/'assets/map.json')
    meshes = {v['name']:v for v in load(PACKAGES/'gis/generated/meshes.json')}
    terrain = load(PACKAGES/'gis/generated/terrain.json')
    terrain['grid']=np.array(terrain['grid'])
    materials = load(PACKAGES/'assets/daylight.json')['colors']
    with scene(PACKAGES/'assets') as glb:
        surface = Surface(glb)
        for key in module.KEYS:
            check(key,glb,surface,city,meshes,terrain,materials)
