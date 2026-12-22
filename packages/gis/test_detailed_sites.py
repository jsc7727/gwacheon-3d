"""Inspect the actual exported revised bodies, roof geometry and street parts."""
from pathlib import Path
import json
import numpy as np
import shapely as sh

from test_studies import scene

root=Path(__file__).resolve().parent
assets=root.parent/'assets'
def load(p):
    return json.loads(p.read_text())


def verify():
    meta=load(assets/'map.json')
    bld=meta['buildings']
    datum=meta['terrain']['datumM']
    finish=load(root/'roof-coverings.json')
    houses=load(root/'house-roofs.json')
    docs={}
    for name in ('sangsang-review','smartk-review','bori-review','verified-storefronts'):
        docs.update(load(root/(name+'.json')))
    targets=set(docs)|set(finish)|set(houses)|{'B_445','B_466','B_8144'}
    assert len(targets)==21
    sources={m['name']:m for m in load(root/'generated/meshes.json') if m['name'] in targets}
    with scene(assets) as data:
        total=0
        for key in sorted(targets):
            node=data.nodes[key]
            b=bld[key]
            grade=b['groundM']-datum
            src=sources[key]
            vertices=np.asarray(src['vertices'])
            floor=[f for f in src['faces'] if len(f)==3 and vertices[f,2].max()<.001]
            base=sh.union_all(sh.polygons(vertices[floor,:2]))
            body=np.concatenate([v for _,v in data.triangles(node,grade)])
            z=body[:,:,2]
            assert abs(z.max()-b['height'])<.001 and abs(z.min())<.001,key
            top=sh.polygons(body[z.min(axis=1)>.001,:,:2])
            mask=sh.area(top)>1.e-7
            diff=base.symmetric_difference(sh.union_all(top[mask])).area
            assert diff<.09,(key,'perimeter',diff)
            assert abs(sh.area(top).sum()-base.area)<.09,(key,'overlap')
            parts={}
            for part in data.parts[key]:
                for mat,tris in data.triangles(part,grade):
                    layer=part['extras']['layer']
                    parts[layer,mat]=tris
                    total+=len(tris)
            layers={layer for layer,_ in parts}
            assert {'Facade','Foundation','Roof'}<=layers,key
            if key in docs:
                assert 'Sign' in layers
                assert docs[key]['sign']==node['extras']['observed_sign']==b['observed']['sign']
            if key in finish:
                assert ('Roof',finish[key]['finish']) in parts,key
                assert 'Detail' in layers
                assert b['roofReview']['type']=='covering'
            if key in houses:
                assert 'Detail' in layers and b['roofReview']['type']=='geometry'
                bounds=base.buffer(.004)
                for (layer,_),tris in parts.items():
                    if layer!='Detail':continue
                    assert sh.contains_xy(bounds,*tris[:,:,:2].reshape(-1,2).T).all(),key
            if key in ('B_11853','B_11272','B_3550','B_445'):
                for level in {'B_11853':[11.,63.1,68.25,71.1,78.07],
                              'B_11272':[15.3,77.1],
                              'B_3550':[7.45,8.45,11.45],
                              'B_445':[6.62,6.68,8.12,8.69]}[key]:
                    assert np.min(abs(z-level))<.002,(key,level)
            if key=='B_445':assert len(np.unique(z.round(3)))>31
            if key=='B_3550':assert node['extras']['photo_elevations']==3
            if key in ('B_11251','B_10651'):assert node['extras']['street_walls']==1
        print('Checked',len(targets),'footprints, split heights, finishes and sign records;',total,'part triangles')
    print('Verified shared GIS elevations and orientations against revised GLB')


if __name__=='__main__':verify()
