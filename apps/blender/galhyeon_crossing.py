"""Build a single estimated P6-P7 crossing in a separate georeferenced city.

From root, open the released city in Blender background mode with this script
and pass -- <new output folder>. Never publish this local review as road data.
"""
import hashlib
import json
from pathlib import Path
import sys

import bpy
import bmesh
import math
import numpy as np
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import galhyeon_section as section
from galhyeon_girders import build_girders
from galhyeon_piers import build_pier

GIS=ROOT.parents[1]/'packages/gis'
FIT=GIS/'galhyeon-span-fit.json'
KEY='J104-P6-P7'


def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def material(name):
    r,g,b,metal,rough=section.FINISH[name]
    alpha={'Opal':.60,'Pane':.26}.get(name,1.)
    mat=bpy.data.materials.new('GH_Crossing_'+name)
    mat.use_nodes=True
    mat.diffuse_color=(r,g,b,alpha)
    node=mat.node_tree.nodes.get('Principled BSDF')
    for k,val in [('Base Color',(r,g,b,1.)),('Metallic',metal),('Roughness',rough),('Alpha',alpha)]:
        node.inputs[k].default_value=val
    if alpha<1:mat.surface_render_method='DITHERED'
    return mat


def deck(span, *, bays=22, first_frame=True, shared_materials=None, terminal_joint=False):
    # Use the r2 CAD-derived arc and section widths. Roof frame pitch and
    # the position of the illustrative expansion joint remain estimates.
    r=section.REF
    r.update(sampleLength=span,bays=bays,jointY=(span/2-.45)*(1 if terminal_joint else -1),
             slotRows=5,slotCols=8)
    model,_=section.make()
    z0=r['railTop']-r['fall']*(section.HALF-r['flatCrown'])+.05
    h=r['spring']-r['fall']*(section.HALF-r['flatCrown'])-z0-.055
    step=span/r['bays']
    for sign,side in [(1,'Seongnam'),(-1,'Anyang')]:
        # The crossing shows an opaque blue lower band and transparent
        # upper lights. Replace the r2 sample's solid outer panels here.
        for key in list(model.parts):
            if key[0] in (side+'_Plate',side+'_Slots'):del model.parts[key]
        x=section.HALF*sign
        for k in range(r['bays']):
            y=(k+.5)*step-span/2
            for j,tone in enumerate(('Cobalt','Cobalt','Sky','Sky','Pane','Pane','Pane','Pane')):
                z=z0+(j+.5)*h/8
                model.box(side+'_Shield',tone,x,y,z,.072 if j<4 else .03,step-.202,h/8-.012)
                model.box(side+'_Rails','Zinc',x,y,z-h/16,.106,step-.189,.028)
                if j<4:
                    for line in range(1,5):
                        model.box(side+'_Rib','Steel',x+.037*sign,y,z+(line-2.5)*h/40,.012,step-.219,.009)
            model.box(side+'_Coping','Slab',sign*15.875,y,z0-1.24,.05,step-.003,.64)
            if k%4==2:
                model.box(side+'_Runoff','Zinc',sign*15.943,y,z0-1.42,.14,.14,1.28)
    mats={} if shared_materials is None else shared_materials
    objects=[]
    groups={}
    for (part,finish),(verts,faces) in model.parts.items():
        if not first_frame and part.endswith('_Frame_0'):
            continue
        if finish not in mats:mats[finish]=material(finish)
        family='_'.join(part.split('_')[:2])
        if family not in groups:
            col=bpy.data.collections.new('GH_'+family)
            bpy.context.scene.collection.children.link(col)
            groups[family]=col
        name='GH_'+part+'_'+finish
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(verts,[],faces)
        mesh.update()
        if mesh.validate():raise ValueError(name)
        mesh.materials.append(mats[finish])
        obj=bpy.data.objects.new(name,mesh)
        obj['part']=part
        obj['finish']=finish
        groups[family].objects.link(obj)
        objects.append(obj)
    return objects


def cut_cartography(objects,centre,normal,half):
    """Mask only the planar map cover in this copy; retain the ground road."""
    report={}
    for obj in objects:
        if obj.type!='MESH' or not (obj.name in ('Highway_Cover','Highway_Alu','Highway_Edge')
                                     or obj.get('layer')=='Highway'):continue
        mesh=obj.data.copy()
        before=len(mesh.polygons)
        bm=bmesh.new()
        bm.from_mesh(mesh)
        m=obj.matrix_world
        point=m.inverted()@centre
        axis=m.to_3x3().transposed()@normal
        for endpoint in (-half,half):
            plane=m.inverted()@(centre+normal*endpoint/normal.length_squared)
            bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                                   plane_co=plane,plane_no=axis,dist=.00001)
        middle=[f for f in bm.faces if abs((f.calc_center_median()-point).dot(axis))<half]
        if not middle:
            bm.free()
            continue
        bmesh.ops.delete(bm,geom=middle,context='FACES')
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        obj.data=mesh
        mesh.update()
        report[obj.name]=[before,len(middle),len(mesh.polygons)]
    if not report:raise ValueError('No highway cover found')
    return report


def photo_sightlines(scene,origin,dx,dy,skew):
    """Mask candidate conflicts only on the trial. Keep a record of every stem."""
    rows=json.loads((GIS/'generated/street.json').read_text())['trees']
    candidates={}
    for row in rows:
        delta=Vector((*row['xy'],0))-origin
        u=delta.dot(dx)
        v=delta.dot(dy)-u*skew
        if abs(u)<40 and abs(v)<30.5:
            candidates[row['id']]=row['xy']
    objects=[o for o in scene.objects if o.type=='MESH' and o.get('layer')=='Trees']
    sites=[]
    removed=[]
    for obj in sorted(objects,key=lambda ob: ob.data.materials[0].name!='Bark'):
        stem=obj.data.materials[0].name=='Bark'
        width=10 if stem else 12
        mesh=obj.data.copy()
        coords=np.empty(3*len(mesh.vertices),dtype=np.float32)
        mesh.vertices.foreach_get('co',coords)
        xyz=coords.reshape(-1,width,3)
        trans=np.array(obj.matrix_world)
        mids=xyz[:,:5].mean(axis=1) if stem else xyz[:,0]
        xy=mids@trans[:2,:3].T+trans[:2,3]
        if stem:
            ref=np.array(list(candidates.values()))
            dist=np.linalg.norm(xy[:,None]-ref[None,:],axis=2)
            keepout=np.where(dist.min(axis=1)<.025)[0]
            for i in keepout:
                ident=list(candidates)[dist[i].argmin()]
                sites.append(xy[i])
                removed.append(dict(id=ident,xy=candidates[ident]))
        else:
            if not sites:raise ValueError('No trial tree positions recovered')
            keepout=np.where(np.linalg.norm(xy[:,None]-np.array(sites)[None,:],axis=2).min(axis=1)<1.52)[0]
        if len(keepout):
            bm=bmesh.new()
            bm.from_mesh(mesh)
            bm.verts.ensure_lookup_table()
            drop=[bm.verts[i*width+j] for i in keepout for j in range(width)]
            bmesh.ops.delete(bm,geom=drop,context='VERTS')
            bm.to_mesh(mesh)
            bm.free()
            mesh.update()
            obj.data=mesh
    if len(sites)!=len(set(r['id'] for r in removed)):raise ValueError('Duplicate tree')
    return removed


def pier_footprint(scene,points):
    """Subtract only the parts of the mapped path inside the trial piers."""
    obj=scene.objects.get('Garden_Walk')
    if not obj:raise ValueError('Garden_Walk missing')
    mesh=obj.data.copy()
    bm=bmesh.new()
    bm.from_mesh(mesh)
    tr=obj.matrix_world
    removed=0.
    for x,y in points:
        centre=Vector((x,y,0))
        near=[f for f in bm.faces if all(min((tr@v.co)[i] for v in f.verts)<=centre[i]+1.01
                and max((tr@v.co)[i] for v in f.verts)>=centre[i]-1.01 for i in (0,1))]
        if not near:continue
        # Each cut keeps the untouched outside half. New edge heights and UVs
        # are interpolated on the original faces by bisect_plane.
        todo=set(near)
        for i in range(32):
            a=i*math.tau/32
            n=Vector((math.cos(a),math.sin(a),0))
            q=centre+n*1.01
            group=set(todo)
            for f in todo:
                group.update(f.verts)
                group.update(f.edges)
            pieces=bmesh.ops.bisect_plane(bm,geom=list(group),plane_co=tr.inverted()@q,
                      plane_no=tr.to_3x3().transposed()@n,dist=.000001)
            faces={f for f in pieces['geom'] if isinstance(f,bmesh.types.BMFace) and f.is_valid}
            todo={f for f in faces if (tr@f.calc_center_median()-q).dot(n)<0}
            if not todo:break
        if todo:
            removed+=sum(f.calc_area() for f in todo)
            bmesh.ops.delete(bm,geom=list(todo),context='FACES')
    if not (2.30<removed<2.48):raise ValueError(('Footprint check',removed))
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj.data=mesh
    return removed


def main():
    source=Path(bpy.data.filepath).resolve()
    if not bpy.app.background or source!=ROOT/'Gwacheon-Real.blend':raise ValueError('Start from the released map')
    out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    out.mkdir(parents=True,exist_ok=False)
    cfg=json.loads(FIT.read_text())
    assert not cfg['applied'] and cfg['crs']=='EPSG:5186'
    for name,sha in cfg['inputs'].items():
        p=GIS/name if name!='terrain.json' else GIS/'generated'/name
        assert digest(p)==sha
    origin=Vector((*cfg['localCentre'],0))
    dx=Vector((*cfg['axisX'],0)).normalized()
    dy=Vector((*cfg['axisY'],0)).normalized()
    rotation=Matrix((dx,dy,Vector((0,0,1)))).transposed().to_4x4()
    half=cfg['spanM']/2
    skew=cfg['skew']
    top=cfg['lowerHeightFit']['modelCrownZ']
    assert min(cfg['clearanceToRoadsM'])>0 and top>max(cfg['groundZ'])+6
    scene=bpy.context.scene
    bpy.ops.object.select_all(action='DESELECT')
    mask=cut_cartography(list(scene.objects),origin,dy-skew*dx,half)
    mask['trialOnlyTreeHold']=photo_sightlines(scene,origin,dx,dy,skew)
    mask['pathCutM2']=pier_footprint(scene,np.array(cfg['estimatedPierXY'])-cfg['origin'])
    placed=[]
    def place(items,category,lift=0.):
        for obj in items:
            mesh=obj.data
            # The line between the two shafts is oblique to the road.
            # Move round columns rigidly instead of shearing their section.
            if '_Column' in obj.get('part',''):
                x=7.85 if 'Right' in obj['part'] else -7.85
                shear=Matrix.Translation((0,skew*x,0))
            else:
                shear=Matrix.Identity(4)
                shear[1][0]=skew
            mesh.transform(shear)
            obj.matrix_world=Matrix.Translation(origin+Vector((0,0,lift)))@rotation
            obj['category']=category
            obj['spanId']=KEY
            obj['estimate']=True
            obj['notNavigable']=True
            obj['placementSource']='galhyeon-span-fit.json'
            obj.select_set(True)
            placed.append(obj)
    place(deck(cfg['spanM']),'Deck',top)
    place(build_girders(-half,half,top),'Girders')
    for idx,(label,station) in enumerate((('P6',-half),('P7',half))):
        levels=cfg['groundZ'][2*idx:2*idx+2][::-1]
        place(build_pier(label,station,top,cfg['xs'],[g-.25 for g in levels]),'Pier')
    bpy.context.view_layer.update()
    assert set(bpy.context.selected_objects)==set(placed)
    assert not any(ob.get('buildingId') for ob in placed)
    files=[Path(__file__),ROOT/'galhyeon_girders.py',ROOT/'galhyeon_piers.py',
           ROOT/'galhyeon_section.py',FIT,GIS/'galhyeon_span.py']
    report=dict(estimate=True,approved=False,sourceSHA256=digest(source),fit=cfg,
                masking=mask,partCount=len(placed),triangles=sum(len(o.data.polygons)for o in placed),
                scripts={p.name:digest(p) for p in files},
                notes=['한 경간만 남긴 검토 사본이다. 양단은 다른 경간에 연결되지 않는다.',
                       '중앙 고가의 교면·기둥 높이·배수관과 보·상세 치수는 추정이다.',
                       '검토 사본의 평면 덮개만 이 구간에서 잘랐다. 기존 도로와 보행망은 편집하지 않았다.'])
    scene['inspectionOnly']=KEY
    bpy.data.texts.new('J104_estimated.json').write(json.dumps(report,ensure_ascii=False,indent=2))
    blend=out/'J104-context.blend'
    glb=out/'J104-span.glb'
    bpy.context.view_layer.objects.active=placed[0]
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.region_3d.view_location=origin+Vector((0,0,top-2))
            space.region_3d.view_distance=84
            space.region_3d.view_rotation=Vector((.47,.84,-.37)).to_track_quat('-Z','Y')
            space.region_3d.view_perspective='PERSP'
            space.overlay.show_overlays=False
            space.shading.color_type='MATERIAL'
            space.shading.show_shadows=True
            space.shading.show_cavity=True
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True,copy=True)
    bpy.ops.export_scene.gltf(filepath=str(glb),use_selection=True,export_format='GLB',export_yup=True,
                              export_extras=True,export_normals=True,export_animations=False)
    report['outputs']={f.name:digest(f)for f in [blend,glb]}
    assert digest(source)==report['sourceSHA256']
    (out/'metadata.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print('J104_ESTIMATE',report['partCount'],report['triangles'],mask)

if __name__=='__main__':main()
