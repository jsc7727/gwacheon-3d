"""Build the measured-in-plan, estimated-in-height P2–P12 review model.

Run factory-startup in background mode with -- <empty new directory>.
Never read or write the editable city in this process.
"""
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import galhyeon_crossing as crossing
import galhyeon_girders as steel
import galhyeon_light_girders as light
import galhyeon_line_piers as piers

GIS=ROOT.parents[1]/'packages/gis'
PROFILE=GIS/'galhyeon-profile.json'
MODEL='Galhyeon-P2-P12'
HASH=crossing.digest


def along(span,a,b,x,y):
    """Interpolate the two observed cross sections, including the skew."""
    frac=(y/span+.5)[:,None]
    first=a['centre']+x[:,None]*a['across']
    last=b['centre']+x[:,None]*b['across']
    return first+(last-first)*frac, a['crownZ']+(b['crownZ']-a['crownZ'])*frac[:,0]


def transform(obj,label,category,a,b=None,prev=None,nxt=None):
    m=obj.data
    coords=np.empty(len(m.vertices)*3,'f')
    m.vertices.foreach_get('co',coords)
    x,y,z=coords.astype('d').reshape(-1,3).T
    part=obj['part']
    if b is not None:
        length=np.linalg.norm(np.subtract(a['centre'],b['centre']))
        xy,dz=along(length,a,b,x,y)
        z+=dz
    else:
        u=np.asarray(a['along'])
        v=np.asarray(a['across'])
        xy=np.asarray(a['centre'])+x[:,None]*v+y[:,None]*u
        if '_Column' in part:
            # Rotate the circular shaft about its own axis rather than
            # shearing it with the transverse cap.
            left=-7.85 if '_Left_' in part else 7.85
            xy-=(x-left)[:,None]*u*(v@u)
        direction=prev if '_BearingPrev' in part else nxt if '_BearingNext' in part else None
        if direction is not None and obj['finish']=='Steel':
            # Match the upper bearing plate to the sloping bottom of this
            # exact girder. Keep the pedestal level on the cap.
            delta=np.subtract(direction['centre'],a['centre'])
            length=np.linalg.norm(delta)
            run=y*np.sign(delta@u)
            end=a['centre']+x[:,None]*a['across']
            far=direction['centre']+x[:,None]*direction['across']
            high=z>z.max()-.06
            xy[high]=end[high]+(far-end)[high]*(run[high]/length)[:,None]
            z[high]+=run[high]*(direction['crownZ']-a['crownZ'])/length
    # A nearby edit pivot preserves sub-millimetre details even at the
    # station farthest from the city origin.
    pivot=np.r_[a['centre'],a['crownZ']]
    points=np.column_stack((xy,z))-pivot
    assert np.isfinite(points).all()
    m.vertices.foreach_set('co',np.asarray(points,dtype='f').ravel())
    m.update()
    obj.location=Vector(pivot)
    obj.name=label+'_'+part+'_'+obj['finish']
    obj['spanId']='P2-P12'
    obj['segment']=label
    obj['category']=category
    obj['estimate']=True
    obj['notNavigable']=True
    for key in ('startY','endY','axisY','deckCrownZ'):
        if key in obj:del obj[key]
    obj['crownAtPivotM']=a['crownZ']


def main():
    assert bpy.app.background and not bpy.data.filepath and '--factory-startup' in sys.argv
    out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    out.mkdir(parents=True,exist_ok=False)
    fit=json.loads(PROFILE.read_text())
    assert fit['estimate'] and not fit['approved'] and fit['origin']==[198450,534750]
    assert all(HASH(GIS/p)==d for p,d in fit['sourceSHA256'].items())
    steps=fit['piers']
    assert [r['label'] for r in steps]==[f'P{i}' for i in range(2,13)]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1
    scene['inspectionOnly']='P2-P12'
    script_files=[Path(__file__),GIS/'galhyeon_profile.py',PROFILE]
    script_files.extend(ROOT/(name+'.py') for name in ('galhyeon_crossing','galhyeon_girders','galhyeon_light_girders',
                           'galhyeon_section','galhyeon_line_piers','galhyeon_piers'))
    metadata=dict(approved=False,estimate=True,fit=fit,segments=[],
        scripts={f.name:HASH(f) for f in script_files},
        limitations=['P1과 양 교대, 다른 도로와의 연결은 제외했다. 추정 선형과 치수를 보행·교통 자료로 사용하지 않는다.',
                     'P5–P8의 6열 강재 거더와 그 바깥 밝은 14열 보의 깊이·형식과 개수는 사진에 근거한 모형값이다.',
                     '연결부의 고무 이음과 표지, 방음터널 기둥 간격, P8–P11 녹색망 위치는 추정이다.'])
    mats={}
    for i,(a,b) in enumerate(zip(steps,steps[1:])):
        label=a['label']+'-'+b['label']
        n=int(a['label'][1:])
        length=np.linalg.norm(np.subtract(a['centre'],b['centre']))
        half=length/2
        bays=2*round(length/6)
        kind='steel' if 5<=n<8 else 'light'
        screen=8<=n<11
        decks=crossing.deck(length,bays=bays,first_frame=(i==0),shared_materials=mats)
        for obj in decks:transform(obj,label,'Deck',a,b)
        beams=steel.build_girders(-half,half,0.) if kind=='steel' else light.build_girders(-half,half,0.,median_screen=screen)
        for obj in beams:transform(obj,label,'Girders',a,b)
        metadata['segments'].append(dict(segment=label,lengthM=float(length),bays=bays,kind=kind,medianScreen=screen))
        print('Built',label,bays,kind,flush=True)
    for i,a in enumerate(steps):
        label=a['label']
        objs=piers.build_pier(label,0,a['crownZ'],[-7.85,7.85],a['footingZs'])
        for obj in objs:
            transform(obj,label,'Pier',a,prev=steps[i-1] if i>0 else None,nxt=steps[i+1] if i<10 else None)
    bpy.context.view_layer.update()
    assert all(o.type=='MESH' and o.get('spanId')=='P2-P12' for o in scene.objects)
    metadata.update(partCount=len(scene.objects),triangles=sum(len(o.data.polygons)for o in scene.objects))
    bpy.data.texts.new('Estimated-P2-P12.json').write(json.dumps(metadata,ensure_ascii=False,indent=2))
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.region_3d.view_location=Vector((*steps[5]['centre'],4))
            space.region_3d.view_distance=430
            space.region_3d.view_rotation=Vector((.48,.82,-.5)).to_track_quat('-Z','Y')
            space.overlay.show_overlays=False
            space.shading.color_type='MATERIAL'
            space.shading.show_cavity=True
            space.clip_end=4500
    blend,glb=out/(MODEL+'.blend'),out/(MODEL+'.glb')
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True,copy=True)
    bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',export_yup=True,export_extras=True,
                              export_normals=True,export_animations=False)
    metadata['outputs']={f.name:HASH(f) for f in [blend,glb]}
    (out/'metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n')
    print('P2_P12',metadata['partCount'],metadata['triangles'],flush=True)

if __name__=='__main__':main()
