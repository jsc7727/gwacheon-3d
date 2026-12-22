"""Check the exported Blender geometry, including each projected vertex and face centre."""
import json
import mmap
import struct

import numpy as np
import shapely as sh

from roof_plan import src,root,surfaces,survey,held,rotated_box

assets=root.parent/'assets'
import sys
sys.path.insert(0,str(root.parents[1]/'apps/blender'))
from dtech import is_low, SEAM_POINTS
import roof_levels
plans=json.loads((src/'roof-plan.json').read_text())
info=json.loads((assets/'map.json').read_text())
polys=dict(surfaces())
west=info['buildings']['B_12307']['roofEvidence']['westPodiumEstimateM']
assert set(plans['sites'])==set(polys)==set(survey)
assert set(plans['held'])==set(held)

def verify(glb):
    assert glb[:4]==b'glTF'
    length=struct.unpack_from('<I',glb,12)[0]
    doc=json.loads(glb[20:20+length])
    def read(idx):
        acc=doc['accessors'][idx]
        view=doc['bufferViews'][acc['bufferView']]
        assert 'byteStride' not in view and not acc.get('sparse')
        dim={'VEC3':3,'SCALAR':1}[acc['type']]
        dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[acc['componentType']]
        offset=28+length+view.get('byteOffset',0)+acc.get('byteOffset',0)
        return np.frombuffer(glb,dtype=dtype,count=acc['count']*dim,offset=offset).copy().reshape(-1,dim)
    total=0
    covered={k:[] for k in survey}
    for obj in doc['nodes']:
        ext=obj.get('extras',{})
        key=ext.get('buildingId')
        if ext.get('layer')!='RoofStudy':continue
        assert key in polys and key not in held,key
        assert not {'rotation','scale','matrix','children'}.intersection(obj)
        b=info['buildings'][key]
        x,y=np.subtract(b['centroid'],info['origin'])
        ground=b['groundM']-info['terrain']['datumM']
        for p in doc['meshes'][obj['mesh']]['primitives']:
            data=read(p['attributes']['POSITION'])+np.array(obj.get('translation',[0.,0.,0.]))
            xy=np.stack((data[:,0]-x,-data[:,2]-y),axis=1)
            z=data[:,1]-ground
            low=np.where((key=='B_12307')&(xy[:,0]<-8.6),west,b['height'])
            if key in roof_levels.AT and (key not in roof_levels.PENDING or b.get('architectureReview',{}).get('districtStudy')=='2026-12-frontage'):
                assert tuple(b['roofEvidence']['levelsM'])==roof_levels.LEVELS[key]
                low=roof_levels.AT[key](*xy.T)
            if b.get('roofEvidence',{}).get('splitLine'):
                step=b['roofEvidence']
                assert np.allclose(step['splitLine'],SEAM_POINTS[key])
                low=np.where(is_low(key,*xy.T),step['podiumEstimateM'],b['height'])
            assert (z>=low-.002).all() and (z<low+4.1).all(),(key,z.min(),z.max())
            tri=read(p['indices']).reshape(-1,3)
            centers=xy[tri].mean(axis=1)
            inside=polys[key].buffer(-.44)
            sh.prepare(inside)
            assert sh.contains_xy(inside,*xy.T).all() and sh.contains_xy(inside,*centers.T).all(),key
            covered[key].append(centers)
            total+=len(tri)
    count=0
    for k,parts in covered.items():
        assert parts,k
        xy=np.concatenate(parts)
        zones=plans['sites'][k]['zones']
        assert len(zones)==len(survey[k]['zones'])
        for zone in zones:
            p=sh.Polygon(rotated_box(**{name:v for name,v in zone.items() if name!='kind'}))
            assert sh.contains_xy(p,*xy.T).any(),(k,zone)
            count+=1
    print('Verified',len(covered),'roofs,',count,'observed zones,',total,'triangles, including stepped supports and open courtyards')

if __name__=='__main__':
    with (assets/'Gwacheon.glb').open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as glb:
        verify(glb)
