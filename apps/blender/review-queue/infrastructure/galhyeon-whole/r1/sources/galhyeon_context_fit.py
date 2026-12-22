"""Build an isolated context, trimming only the P6 Garden_Walk conflict.

Open Gwacheon-Real.blend in Blender background mode and pass this script
-- LINE NEW_DIR [--span P2-A2|A1-A2]. Default is P2-P12. Extended studies use
the actual skew at each terminal instead of a common clipping direction.
Requires the existing GIS virtual environment. Reopen and
audit the saved copy before writing context.json. No promotion or export.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parent
GIS = ROOT.parents[1]/'packages/gis'
CHECKER = GIS/'test_galhyeon_context_fit.py'
SPAN = 'P2-P12'
EXTENDED = 'P2-A2'
FULL = 'A1-A2'
GARDEN = 'Garden_Walk'
PARTS = ('P6_Left_Column','P6_Right_Column')
P1_PARTS = ('P1_Left_Column','P1_Right_Column')
OVERLAYS = ('Highway_Cover','Highway_Alu','Highway_Edge')


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_snapshot(path, **arrays):
    with path.open('xb') as f:
        np.savez_compressed(f,**arrays)


def run_check(out, action, span=SPAN):
    # Blender does not ship the GEOS library. Dispatch only numeric snapshots
    # to the same locked GIS environment used for the independent inspection.
    py = Path(os.environ.get('GC_GIS_PYTHON',GIS/'.venv/bin/python'))
    env = {k:v for k,v in os.environ.items() if not k.startswith('PYTHON')}
    job = subprocess.run([str(py),'-I','-B',str(CHECKER),action,str(out),'--span',span],
                         cwd=out,env=env,stdout=subprocess.PIPE,text=True,check=True)
    return json.loads(job.stdout)


def values(seq,field,n,dtype):
    a=np.empty((len(seq),n),dtype=dtype)
    seq.foreach_get(field,a.ravel())
    return a


def points(obj):
    return values(obj.data.vertices,'co',3,'f')


def collars(objects,span=SPAN):
    parts=PARTS+P1_PARTS if span==FULL else PARTS
    result={}
    for obj in objects:
        part=obj.get('part')
        if obj.get('spanId')!=span or part not in parts or obj.get('finish')!='Pour':
            continue
        require(part not in result and obj['segment']==part.split('_')[0],('unexpected pier identity',obj.name))
        matrix=np.asarray(obj.matrix_world,dtype='d')
        xyz=points(obj) @ matrix[:3,:3].T + matrix[:3,3]
        # The lowest construction band is wider than the visible shaft.
        rim=xyz[xyz[:,2] < xyz[:,2].min()+.002,:2]
        result[part]=np.unique(rim,axis=0)
        require(result[part].shape==(64,2),(obj.name,'bottom rim',result[part].shape))
    require(result.keys()==set(parts),('missing pier collar',result.keys()))
    return result


def garden(obj):
    mesh=obj.data
    require(np.array_equal(np.asarray(obj.matrix_world),np.eye(4)),'expected absolute ENU garden')
    require(len(mesh.uv_layers)==1 and len(mesh.materials)==1,'unsupported garden layout')
    require(np.all(values(mesh.polygons,'loop_total',1,'i')==3),'garden must be triangulated')
    indices=values(mesh.loops,'vertex_index',1,'i').reshape(-1,3)
    uv=values(mesh.uv_layers[0].data,'uv',2,'f').reshape(-1,3,2)
    return indices,points(obj)[indices],uv


def install(obj,indices,patch):
    """Keep topology, loop UVs and smoothing of uncut faces, welding new seams."""
    import bpy
    original=obj.data
    keep=np.ones(len(indices),dtype=bool)
    keep[patch['removed']]=False
    # Retain the correspondence between coincident but unshared old vertices.
    # New corners are shared where the position and interpolated Z agree.
    verts=points(obj).tolist()
    new_ids={}
    faces=indices[keep].tolist()
    for parent,tri in zip(patch['parent'],patch['xyz'],strict=True):
        local={tuple(verts[i]):int(i) for i in indices[parent]}
        face=[]
        for corner in tri:
            p=tuple(map(float,corner))
            if p in local:
                face.append(local[p])
            else:
                if p not in new_ids:
                    new_ids[p]=len(verts)
                    verts.append(p)
                face.append(new_ids[p])
        require(len(set(face))==3,'collapsed cut face')
        faces.append(face)
    used,remap=np.unique(np.asarray(faces,dtype='i'),return_inverse=True)
    mesh=bpy.data.meshes.new('Garden_Walk_P6_review')
    mesh.from_pydata([verts[i] for i in used],[],remap.reshape(-1,3).tolist())
    mesh.materials.append(original.materials[0])
    smooth=values(original.polygons,'use_smooth',1,'?').reshape(-1)
    mesh.polygons.foreach_set('use_smooth',np.concatenate((smooth[keep],smooth[patch['parent']])))
    old_layer=original.uv_layers[0]
    uv=values(old_layer.data,'uv',2,'f').reshape(-1,3,2)
    layer=mesh.uv_layers.new(name=old_layer.name)
    layer.data.foreach_set('uv',np.concatenate((uv[keep],patch['uv'])).ravel())
    mesh.update()
    require(not mesh.validate() and len(mesh.polygons)==len(faces),'invalid clipped garden')
    obj.data=mesh


def protected(objects,span=SPAN):
    """Hash every other city mesh, including all tree and river-path meshes."""
    classes={}
    for obj in sorted(objects,key=lambda o:o.name):
        if obj.type!='MESH' or obj.get('spanId')==span or obj.name==GARDEN:
            continue
        layer=obj.get('layer','')
        if obj.name in OVERLAYS or (span!=FULL and layer=='Highway'):
            continue
        category=('trees' if layer in ('Trees','Canopy','Grove') else
                  'river' if obj.name.startswith(('River_','Water')) or layer=='Riverside' else
                  'road' if obj.name.startswith(('Road','Width_','Signals_')) else 'other')
        report=classes.setdefault(category,dict(nodes=0,vertices=0,faces=0,sha=hashlib.sha256()))
        mesh=obj.data
        report['nodes']+=1
        report['vertices']+=len(mesh.vertices)
        report['faces']+=len(mesh.polygons)
        sha=report['sha']
        fields=[obj.name,layer,len(mesh.vertices),len(mesh.polygons),len(mesh.loops),
                [m.name if m else None for m in mesh.materials],obj.hide_render,obj.hide_viewport]
        if category=='trees':
            fields.append(obj.hide_get())
        sha.update(json.dumps(fields,ensure_ascii=False).encode())
        sha.update(np.asarray(obj.matrix_world,dtype='f').tobytes())
        sha.update(points(obj))
        sha.update(values(mesh.loops,'vertex_index',1,'i'))
        sha.update(values(mesh.polygons,'loop_start',1,'i'))
    for item in classes.values():
        item['sha256']=item.pop('sha').hexdigest()
    require(set(classes)=={'trees','road','river','other'},'expected all protected city groups')
    return classes


def terminal_planes(a,b,span=EXTENDED):
    """Two vertical half spaces. Both normals point into the studied length."""
    require((a['label'],b['label'])==tuple(span.split('-')),'wrong ends of '+span+' study')
    planes=[]
    for station,other in ((a,b),(b,a)):
        centre=np.asarray(station['centre'],dtype='d')
        across=np.asarray(station['across'],dtype='d')
        delta=np.subtract(other['centre'],centre)
        require(centre.shape==across.shape==(2,) and np.isfinite([centre,across]).all()
                and np.linalg.norm(across)>.01,'invalid terminal frame')
        normal=np.array([-across[1],across[0]])/np.linalg.norm(across)
        if normal @ delta<0:
            normal=-normal
        require(normal @ delta>1.,'degenerate terminal planes')
        planes.append(dict(label=station['label'],centre=centre.tolist(),
                           across=across.tolist(),inward=normal.tolist()))
    return planes


def cut_terminals(objects,planes):
    """Mask only the schematic highway surface, never Roads or RoadWidths."""
    import bmesh
    from mathutils import Vector
    report={}
    for obj in objects:
        if obj.type!='MESH' or not (obj.name in OVERLAYS or
                                    (planes[0]['label']=='P2' and obj.get('layer')=='Highway')):
            continue
        matrix=obj.matrix_world
        planes_local=[(matrix.inverted()@Vector((*p['centre'],0)),
                       matrix.to_3x3().transposed()@Vector((*p['inward'],0))) for p in planes]
        bm=bmesh.new()
        try:
            bm.from_mesh(obj.data)
            before=len(bm.faces)
            for point,axis in planes_local:
                bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                                      plane_co=point,plane_no=axis,dist=.00001)
            def inside(face):
                p=face.calc_center_median()
                return all((p-o).dot(n)>0 for o,n in planes_local)
            middle=[f for f in bm.faces if inside(f)]
            if not middle:
                continue
            bmesh.ops.delete(bm,geom=middle,context='FACES')
            bmesh.ops.triangulate(bm,faces=list(bm.faces))
            require(not any(inside(f) for f in bm.faces),('uncut terminal overlay',obj.name))
            mesh=obj.data.copy()
            bm.to_mesh(mesh)
            mesh.update()
            obj.data=mesh
            report[obj.name]=[before,len(middle),len(mesh.polygons)]
        finally:
            bm.free()
    require('Highway_Cover' in report,'no planar highway cartography')
    return report


def line_groups(span):
    expected={f'P{i}' for i in range(2,13)} | {f'P{i}-P{i+1}' for i in range(2,12)}
    if span in (EXTENDED,FULL):
        expected.update(('P12-A2','A2'))
    if span==FULL:
        expected.update(('A1','A1-P1','P1','P1-P2'))
    return expected


def p1_conflicts(ins):
    """Keep all P1 contacts recorded by the independent line inspection."""
    rows=[r for r in ins['piers'] if r['part'] in P1_PARTS]
    require(len(rows)==2 and {r['part'] for r in rows}==set(P1_PARTS),'incomplete P1 survey')
    result={}
    for r in rows:
        hits=r['groundComparison']
        require('carriageway' in hits and 'walkPaths' in hits,'incomplete P1 collision report')
        result[r['part']]=dict(localXY=r['localXY'],holdReasons=r['holdReasons'],
                               groundComparison=hits,
                               overlapsM2={k:v['overlapM2'] for k,v in hits.items()
                                           if isinstance(v,dict) and v.get('overlapM2',0)>0})
    return dict(applied=False,geometryAdjusted=False,columns=result,
                scope='P1 overlaps retained for inspection only. No surface, tree or route adjustment at P1.')


def attach(scene,model,meta,span):
    import bpy
    coll=bpy.data.collections.new(span+' · P6 조경 절개 검토 사본')
    scene.collection.children.link(coll)
    with bpy.data.libraries.load(str(model),link=False) as (src,loaded):
        loaded.objects=list(src.objects)
    groups={}
    for obj in loaded.objects:
        require(obj.get('spanId')==span and obj.get('estimate') and not obj.get('buildingId'),obj.name)
        segment=obj['segment']
        if segment not in groups:
            groups[segment]=bpy.data.collections.new('GH '+segment)
            coll.children.link(groups[segment])
        groups[segment].objects.link(obj)
    expected=line_groups(span)
    require(set(groups)==expected and len(loaded.objects)==meta['partCount'],
            ('incomplete bridge assembly',sorted(set(groups)^expected)))
    bpy.context.view_layer.update()


def main():
    import bpy
    from mathutils import Vector
    sys.path.insert(0,str(ROOT))
    from galhyeon_crossing import cut_cartography
    source=Path(bpy.data.filepath).resolve()
    require(bpy.app.background and source==ROOT/'Gwacheon-Real.blend','open the released city in background')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('line',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--span',choices=(SPAN,EXTENDED,FULL),default=SPAN)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    span=args.span
    line,out=[p.expanduser().resolve() for p in (args.line,args.out)]
    require(not out.exists() and not out.is_symlink(),'use a new review directory')
    require(not out.is_relative_to(GIS.parent) and not out.is_relative_to(ROOT.parent/'web'),
            'do not store a review under public assets')
    model=line/f'Galhyeon-{span}.blend'
    metadata=line/'metadata.json'
    inspection=line/'inspection.json'
    meta,ins=read(metadata),read(inspection)
    require(meta['estimate'] and not meta['approved'] and not ins['approved']
            and not ins['applied'] and ins['spanId']==span,'not an inspected trial line')
    require(digest(metadata)==ins['metadataSHA256'] and digest(model)==meta['outputs'][model.name],
            'line metadata or geometry changed')
    glb=line/f'Galhyeon-{span}.glb'
    require(ins['sha256']==meta['outputs'][glb.name]==digest(glb),'line GLB inspection stale')
    summary=ins['summary']
    # P1 is diagnostic only. Existing P2–P12/A2 blockers must still pass.
    diagnostic=set(P1_PARTS) if span==FULL else set()
    require(not any(summary[k] for k in ('floatingBases','segmentsHeld','jointsHeld'))
            and not set(summary['roadHits'])-diagnostic,
            'unresolved road, segment or connection')
    require(set(summary['pathHits'])-diagnostic=={'P3_Right_Column','P6_Left_Column','P12_Right_Column'},
            'reassess the path conflicts before clipping')
    if span==FULL:
        require([r['label'] for r in meta['fit']['piers']]==
                ['A1',*(f'P{i}' for i in range(1,13)),'A2'],'unexpected A1-A2 axis order')
        conflicts=p1_conflicts(ins)
    city=json.loads(bpy.data.texts['map.json'].as_string())
    require(city==read(GIS.parent/'assets/map.json'),'current map metadata differs')
    require(city['origin']==meta['fit']['origin']==[198450,534750] and
            city['terrain']['datumM']==meta['fit']['datumM']==55,'reference mismatch')
    source_hash=digest(source)
    code_hash=digest(CHECKER)
    out.mkdir(parents=True,exist_ok=False)
    path=out/'Galhyeon-city.blend'
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    untouched=protected(scene.objects,span)
    tree_names={o.name for o in scene.objects if o.get('layer') in ('Trees','Canopy','Grove')}
    garden_obj=scene.objects[GARDEN]
    mat=garden_obj.data.materials[0].name
    indices,xyz,uv=garden(garden_obj)
    # The schematic highway cover is the sole cartographic mask. Never
    # suppress street trees, ground roads or either lower river corridor.
    a,b=meta['fit']['piers'][0],meta['fit']['piers'][-1]
    if span in (EXTENDED,FULL):
        terminals=terminal_planes(a,b,span)
        planes=cut_terminals(list(scene.objects),terminals)
    else:
        start,end=(Vector((*r['centre'],0)) for r in (a,b))
        centre=(start+end)*.5
        across=np.mean([a['across'],b['across']],axis=0)
        axis=Vector((-across[1],across[0],0)).normalized()
        planes=cut_cartography(list(scene.objects),centre,axis,(end-start).dot(axis)*.5)
    attach(scene,model,meta,span)
    write_snapshot(out/'garden-original.npz',xyz=xyz,uv=uv,**collars(scene.objects,span))
    prepared=run_check(out,'--prepare',span)
    with np.load(out/'garden-patch.npz',allow_pickle=False) as patch:
        install(garden_obj,indices,patch)
    bpy.context.view_layer.update()
    count=0
    for im in bpy.data.images:
        if im.source!='FILE' or not im.filepath or not im.users:continue
        if not im.packed_file:
            require(Path(bpy.path.abspath(im.filepath)).is_file(),im.filepath)
            im.pack()
        count+=1
    require(count>0,'no textures in city')
    audit=dict(estimate=True,applied=False,approved=False,verifiedElevation=False,span=span,
               sourceSHA256=source_hash,bridgeSHA256=meta['outputs'][model.name],
               inputSHA256=ins['metadataSHA256'],registry=digest(inspection),
               cartography=planes,trialOnlyTreeHold=[],protectedMeshes=untouched,
               pathCutM2=prepared['sourceOverlapM2'],gardenCut=prepared,packedTextures=count,
               hold=summary['columnsHeld'],riverPathConflictsKept=['P3_Right_Column','P12_Right_Column'],
               scope='Garden_Walk only at P6. Relief and placement estimated. No route or survey approval.')
    if span in (EXTENDED,FULL):
        audit['terminalPlanes']=terminals
    if span==FULL:
        audit['p1ConflictsKept']=conflicts
        audit['p1ConflictsKept']['gardenWalk']=prepared['p1GardenWalkUnchanged']
    scene['inspectionOnly']=span
    bpy.data.texts.new(span+'-review.json').write(json.dumps(audit,ensure_ascii=False,indent=2))
    bpy.ops.object.select_all(action='DESELECT')
    require(not path.exists(),'review file already exists')
    require('FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(path),copy=True,compress=True),
            'could not save review copy')
    require('FINISHED' in bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False),'could not reopen copy')
    bpy.context.view_layer.update()
    objects=bpy.context.scene.objects
    require(json.loads(bpy.data.texts['map.json'].as_string())==city,'city record changed')
    require(all(im.packed_file for im in bpy.data.images if im.source=='FILE' and im.filepath and im.users),
            'texture not packed')
    require(tree_names=={o.name for o in objects if o.get('layer') in ('Trees','Canopy','Grove')},
            'tree set changed')
    require(protected(objects,span)==untouched,'a protected city mesh or tree changed')
    for k,row in city['buildings'].items():
        ob=objects[k]
        require(np.linalg.norm(np.asarray(ob.location)[:2]+city['origin']-row['centroid'])<.01,k)
        if row.get('height'):
            require(abs(max(v.co.z for v in ob.data.vertices)-row['height'])<.002,k)
    require(objects[GARDEN].data.materials[0].name==mat,'garden material changed')
    _,xyz,uv=garden(objects[GARDEN])
    write_snapshot(out/'garden-saved.npz',xyz=xyz,uv=uv,**collars(objects,span))
    checked=run_check(out,'--check',span)
    require(checked==prepared and code_hash==digest(CHECKER),'garden changed during save')
    nodes=sum(o.get('spanId')==span for o in objects)
    require(nodes==meta['partCount'] and source_hash==digest(source),'source or trial changed')
    audit.update(bridgeNodes=nodes,bodyCount=len(city['buildings']),packedSHA256=digest(path),
                 contextCode=digest(Path(__file__)),checkerSHA256=code_hash,
                 snapshotSHA256={p.name:digest(p) for p in sorted(out.glob('garden-*.npz'))})
    with (out/'context.json').open('x',encoding='utf-8') as dest:
        json.dump(audit,dest,indent=2,ensure_ascii=False)
        dest.write('\n')
    print('Verified isolated P6 context:',path,checked)


if __name__=='__main__':
    main()
