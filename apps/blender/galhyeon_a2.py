"""Extend a verified P2-P12 review copy to the estimated A2 joint. Map study only."""
import json
import math
from pathlib import Path
import shutil
import sys
import bpy
import numpy as np

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import galhyeon_line as line
import galhyeon_a2_wall as wall
from galhyeon_line import crossing, light, piers, transform, HASH, GIS

SPAN='P2-A2'
MODEL='Galhyeon-'+SPAN
SEGMENT='P12-A2'
ABUTMENT=GIS/'galhyeon-abutment-review.json'


def plates(length, label='A2'):
    """Small white labels on the sloping inner faces of the terminal barriers."""
    if label not in ('A1','A2'):
        raise ValueError(label)
    sign=1 if label=='A2' else -1
    digit=(((.017,.027),(.025,.045),(.042,.052),(.073,.052),
            (.092,.039),(.092,.017),(.019,-.05),(.098,-.05)),) if label=='A2' else (
                ((.024,.026),(.062,.052),(.062,-.05)),((.022,-.05),(.1,-.05)))
    section=crossing.section
    model=section.Model()
    ref=section.REF
    base=-ref['fall']*(section.HALF-ref['flatCrown'])
    height=.736
    for d in (-1,1):
        def stamp(poly,material,start,end):
            def point(u,v,offset):
                h=height+v
                x=section.HALF-.27+.08*(h-.41)/(ref['railTop']-.41)
                return d*(x-offset),sign*(length*.5-.666)-d*u,base+h
            model.prism(label+'_Plaque',material,*[[point(x,z,t) for x,z in poly] for t in (start,end)])
        stamp([(-.14,-.084),(.14,-.084),(.14,.084),(-.14,.084)],'Paint',-.002,.009)
        # Local strokes keep the two letters independent of the building font.
        for stroke in (((-.101,-.052),(-.061,.052),(-.019,-.052)),
                       ((-.085,-.014),(-.036,-.014)),
                       *digit):
            for (x,z),(u,v) in zip(stroke,stroke[1:]):
                scale=.008/math.hypot(u-x,v-z)
                dx,dz=(v-z)*scale,(x-u)*scale
                stamp([(x+dx,z+dz),(u+dx,v+dz),(u-dx,v-dz),(x-dx,z-dz)],
                      'Charcoal',.008,.012)
    for (name,finish),(verts,faces) in model.parts.items():
        mesh=bpy.data.meshes.new(name+'_'+finish)
        mesh.from_pydata(verts,[],faces)
        mesh.update()
        if mesh.validate():raise ValueError(name)
        mesh.materials.append(crossing.material(finish))
        obj=bpy.data.objects.new(mesh.name,mesh)
        obj['part']=name
        obj['finish']=finish
        obj['source']=('Kakao 2024-03 1180280711 303/17 and 1180282226 303/16' if label=='A2'
                       else 'Kakao 2024-03 1180281070 90/30 and 1180281884 151/37')
        bpy.context.scene.collection.objects.link(obj)
        yield obj


def seat_alignment(station,terminal):
    """Recompute only the sloping top plates, as in the prior two-sided piers."""
    label=station['label']
    direction={'P12':'BearingNext','P2':'BearingPrev'}[label]
    parts=piers.make_pier(label,0,station['crownZ'],[-7.85,7.85],station['footingZs']).parts
    count=0
    for obj in list(bpy.context.scene.objects):
        if obj['segment']!=label or direction not in obj['part'] or obj['finish']!='Steel':
            continue
        raw=np.asarray(parts[obj['part'],'Steel'][0],dtype='f')
        original=np.empty(raw.size,dtype='f')
        obj.data.vertices.foreach_get('co',original)
        assert len(obj.data.vertices)==len(raw)
        obj.data.vertices.foreach_set('co',raw.ravel())
        name=obj.name
        transform(obj,label,'Pier',station,**({'nxt':terminal} if label=='P12' else {'prev':terminal}))
        corrected=np.empty_like(original)
        obj.data.vertices.foreach_get('co',corrected)
        dz=raw[:,2]-raw[:,2].max()
        assert obj.name==name and np.array_equal(original.reshape(-1,3)[dz<=-.06],
                                                  corrected.reshape(-1,3)[dz<=-.06])
        count+=1
    assert count==14
    return count


def main():
    source=Path(bpy.data.filepath).resolve()
    assert bpy.app.background and source.name=='Galhyeon-P2-P12.blend'
    prev=source.parent
    old=json.loads((prev/'metadata.json').read_text())
    report=json.loads((prev/'inspection.json').read_text())
    assert not old['approved'] and old['estimate'] and not report['approved']
    assert HASH(source)==old['outputs'][source.name]
    assert HASH(prev/'metadata.json')==report['metadataSHA256']
    assert report['sha256']==HASH(prev/'Galhyeon-P2-P12.glb')
    scene=bpy.context.scene
    assert len(scene.objects)==old['partCount'] and scene['inspectionOnly']=='P2-P12'
    trial=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    trial.mkdir(parents=True,exist_ok=False)
    (trial/'sources').mkdir()
    study=json.loads(ABUTMENT.read_text())
    terminal=study['candidate']
    assert terminal['label']=='A2' and terminal['estimate'] and not terminal['approved']
    ref=old['fit']
    p=ref['piers'][-1]
    assert p['label']=='P12' and np.linalg.norm(np.subtract(p['centre'],terminal['P12']['centre'][:2]))<1e-4
    s=float(np.linalg.norm(np.subtract(terminal['centre'],p['centre'])))
    assert abs(s-terminal['axisM'])<1e-5
    changed=seat_alignment(p,terminal)
    n=2*round(s/6)
    for obj in crossing.deck(s,bays=n,first_frame=False,terminal_joint=True)+list(plates(s)):
        transform(obj,SEGMENT,'Deck',p,terminal)
    for obj in light.build_girders(-s/2,s/2,0.,median_screen=False):
        transform(obj,SEGMENT,'Girders',p,terminal)
    for obj in wall.build_a2(terminal['crownZ']):
        transform(obj,'A2','Abutment',terminal,prev=p)
    scene['inspectionOnly']=SPAN
    bpy.context.view_layer.update()
    for obj in scene.objects:
        assert obj.type=='MESH' and obj['estimate'] and obj['notNavigable']
        obj['spanId']=SPAN
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_distance=490
    ref['piers'].append(terminal)
    ref['segmentLengthsM'].append(s)
    ref['spanM']=sum(ref['segmentLengthsM'])
    ref['scope']='P2–P12 구간 및 P12 이후 A2 교대 상부의 추정 모델. 북서단과 접속도로, A2 양측 지반은 미연결.'
    ref['sourceSHA256'][ABUTMENT.name]=HASH(ABUTMENT)
    old['segments'].append(dict(segment=SEGMENT,lengthM=s,bays=n,kind='light',medianScreen=False))
    files=[Path(__file__),ABUTMENT,GIS/'galhyeon_abutment.py',Path(wall.__file__)]
    # The previous static meshes remain intact except the 14 seat contacts.
    # Preserve the exact archived input hashes separately from the active recipe.
    for name in old['scripts']:
        f=ROOT/name if (ROOT/name).exists() else GIS/name
        if name!='galhyeon_crossing.py':assert HASH(f)==old['scripts'][name],name
        files.append(f)
    for f in files:
        shutil.copyfile(f,trial/'sources'/f.name)
    data=dict(approved=False,applied=False,estimate=True,notNavigable=True,
              fit=ref,segments=old['segments'],wallSources=wall.sources(),
              scripts={f.name:HASH(f) for f in files},
              parent=dict(name=source.name,sha256=HASH(source),metadataSHA256=HASH(prev/'metadata.json'),
                          glbSHA256=report['sha256'],partCount=old['partCount'],changedSeats=changed),
              terminalDetail=dict(jointInsetM=.45,plaqueInsetM=.666,plaqueCount=2),
              partCount=len(scene.objects),triangles=sum(len(o.data.polygons) for o in scene.objects),
              limitations=[ref['scope'],*old['limitations'][1:],
                  '카카오 2024년 3월 두 차도의 A2 표찰 및 신축이음과 2026년 6월 측면을 대조했다. 표찰 크기와 아스팔트 끝에서의 이격은 근사다.',
                  '현재 지형과 제방의 표고 차이가 크다. 교대 하단, 기초와 우측 비탈, 연결로·도로 종단은 보류했다.'])
    bpy.data.texts.new('Estimated-P2-A2.json').write(json.dumps(data,ensure_ascii=False,indent=2))
    blend,glb=[trial/(MODEL+ext) for ext in ('.blend','.glb')]
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True,copy=True)
    bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',export_yup=True,export_extras=True,
                              export_normals=True,export_animations=False)
    assert HASH(source)==old['outputs'][source.name]
    data['outputs']={f.name:HASH(f) for f in (blend,glb)}
    (trial/'metadata.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print('Verified parent hashes, extended estimated line',ref['spanM'],data['partCount'],data['triangles'])

if __name__=='__main__':main()
