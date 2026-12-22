"""Add two 25 m approaches to the immutable A1-A2 r1/city study.

Open that Galhyeon-city.blend in Blender background mode, then pass
-- NUMERIC_DIRECTORY NEW_CITY_DIRECTORY. The complete numeric input is
geometry.json. Only the added objects are included in Galhyeon-approach.glb.
No changes to the city master, the line study or navigation data.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT=Path(__file__).resolve().parent
ORIGINAL=ROOT/'review-queue/infrastructure/galhyeon-whole/r1/city/Galhyeon-city.blend'
PRIOR='A1-A2'
SPAN='A1-A2-approach'
ENDS=('A1','A2')
MASKS=('Highway_Cover','Highway_Alu')
LENGTH=25.


def require(ok,detail):
    if not ok:raise ValueError(detail)


def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def terminals(source,rows):
    """A separate pair of directed planes per end, with the local skew."""
    result={}
    old={p['label']:p for p in source['terminalPlanes']}
    for key in ENDS:
        sections=rows[key]
        start=sections[0]
        target,=[s for s in sections if abs(s['distanceM']-LENGTH)<1.e-6]
        origin=np.array(start['centre'],dtype='d')
        end=np.array(target['centre'],dtype='d')
        require(abs(start['distanceM'])<1.e-7 and np.linalg.norm(origin-old[key]['centre'])<.0001,
                (key,'wrong station origin'))
        require(np.linalg.norm(np.subtract(start['across'],old[key]['across']))<.0001,
                (key,'wrong initial bearing'))
        first=-np.asarray(old[key]['inward'],dtype='d')
        u,v=target['across']
        last=np.array([-v,u],dtype='d')/np.hypot(u,v)
        if (end-origin)@last<0:last=-last
        require(24<np.linalg.norm(end-origin)<26 and (end-origin)@first>20 and last@first>.9,
                (key,'unexpected approach length or rotation'))
        result[key]=dict(start=origin.tolist(),end=end.tolist(),near=first.tolist(),far=last.tolist(),
                         across=target['across'],distanceM=LENGTH)
    return result


def cut_vertex(p,q,uv0,uv1,sp,sq,origin,normal):
    # Interpolate only the crossing edge. UV is per loop, including seams.
    ratio=sp/(sp-sq)
    pt=p+(q-p)*ratio
    tex=uv0+(uv1-uv0)*ratio
    stored=pt.astype('f')
    # Keep the nearest float32 position on the retained side of the cut.
    # A single ULP along the dominant axis suffices in this ENU frame.
    if (stored[:2]-origin)@normal<0:
        i=int(np.argmax(abs(normal)))
        for _ in range(2):
            stored[i]=np.nextafter(stored[i],np.float32(np.copysign(np.inf,normal[i])))
            if (stored[:2]-origin)@normal>=0:break
    require((stored[:2]-origin)@normal>=0 and np.linalg.norm(stored-pt)<.00007,
            'unrepresentable overlay boundary')
    return stored,tex.astype('f')


def clip_overlay(verts,faces,uv,planes):
    """Keep original loops away from the terminal planes.

    The r1 copy already has an opening between A1 and A2. Classify triangles
    by the existing cut first, then clip only the *outer* end of each strip.
    Thus a residual millimetre-wide slice cannot survive at the original joint.
    """
    tris=verts[faces].astype('d')
    kept=np.ones(len(faces),bool)
    added=[]
    added_uv=[]
    parents=[]
    results={}
    for key,plane in planes.items():
        origin=np.asarray(plane['end'])
        normal=np.asarray(plane['far'])
        start=(tris[:,:,:2]-plane['start'])@plane['near']
        stop=(tris[:,:,:2]-origin)@normal
        # Only the source's two disconnected highway overlay components.
        # Old bisected vertices are stored at float32 precision.
        candidate=(start.max(axis=1)>=-.001)&(stop.min(axis=1)<0)
        require(candidate.any() and kept[candidate].all(),(key,'missing or overlapping masks'))
        require(start[candidate].min()>-.001,(key,'source overlay still crosses the original joint'))
        kept[candidate]=False
        count=len(added)
        boundary=[]
        for i in np.flatnonzero(candidate & (stop.max(axis=1)>0)):
            poly=[]
            for a,b in ((0,1),(1,2),(2,0)):
                p,q=tris[i,a],tris[i,b]
                da,db=stop[i,a],stop[i,b]
                if da>=0:poly.append((p.astype('f'),uv[i,a]))
                if da*db<0:
                    v,t=cut_vertex(p,q,uv[i,a].astype('d'),uv[i,b].astype('d'),da,db,origin,normal)
                    poly.append((v,t))
                    boundary.append(float((v[:2]-origin)@normal))
            for j in range(1,len(poly)-1):
                part=(poly[0],poly[j],poly[j+1])
                xyz=np.array([v for v,t in part])
                # An exact hit on an old vertex may collapse a fragment.
                n=np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0])
                if np.linalg.norm(n)<1.e-11:continue
                require(n@np.cross(tris[i,1]-tris[i,0],tris[i,2]-tris[i,0])>0,
                        (key,'flipped boundary triangle',i))
                added.append(xyz)
                added_uv.append([t for v,t in part])
                parents.append(i)
        results[key]=dict(removedOrSplit=int(candidate.sum()),newFaces=len(added)-count,
                          maxCutRoundingM=max(boundary,default=0.))
    require(kept.any(),'would remove the entire highway overlay')
    # Preserve existing indexed vertices, including intentionally unwelded
    # seams. Reuse exact source points of every clipped triangle.
    points=verts.tolist()
    new_ids={}
    new_faces=faces[kept].tolist()
    for i,tri in zip(parents,added,strict=True):
        old={tuple(verts[j]):int(j) for j in faces[i]}
        f=[]
        for p in tri:
            value=tuple(map(float,p))
            if value in old:
                f.append(old[value])
            else:
                if value not in new_ids:
                    new_ids[value]=len(points)
                    points.append(value)
                f.append(new_ids[value])
        new_faces.append(f)
    used,ids=np.unique(np.asarray(new_faces,dtype='i'),return_inverse=True)
    points=np.array(points,dtype='f')[used]
    ids=ids.reshape(-1,3).astype('i')
    tex=np.concatenate((uv[kept],np.asarray(added_uv,'f').reshape(-1,3,2)))
    sources=np.concatenate((np.flatnonzero(kept),np.asarray(parents,dtype='i')))
    n=int(kept.sum())
    require(np.array_equal(points[ids[:n]],verts[faces[kept]]) and np.array_equal(tex[:n],uv[kept]),
            'unchanged overlay triangles or UVs differ')
    residual(points,ids,planes)
    return points,ids,tex,sources,dict(before=len(faces),after=len(ids),unchanged=n,ends=results)


def residual(points,faces,planes):
    xy=points[faces][:,:,:2].astype('d')
    for label,p in planes.items():
        start=(xy-p['start'])@p['near']
        end=(xy-p['end'])@p['far']
        require(not np.any((start.max(axis=1)>=-.001)&(end.min(axis=1)<-1.e-9)),
                (label,'remaining flat cover'))


def data_array(seq,name,n,dtype='f'):
    a=np.empty((len(seq),n),dtype=dtype)
    seq.foreach_get(name,a.ravel())
    return a


def overlay_arrays(obj):
    mesh=obj.data
    require(np.array_equal(np.asarray(obj.matrix_world),np.eye(4)),obj.name+' expected ENU mesh')
    require(len(mesh.materials)==1 and len(mesh.uv_layers)==1 and
            np.all(data_array(mesh.polygons,'loop_total',1,'i')==3),'unsupported overlay '+obj.name)
    return (data_array(mesh.vertices,'co',3),
            data_array(mesh.loops,'vertex_index',1,'i').reshape(-1,3),
            data_array(mesh.uv_layers[0].data,'uv',2).reshape(-1,3,2))


def trim_overlay(obj,planes):
    import bpy
    old=obj.data
    v,f,uv,parents,report=clip_overlay(*overlay_arrays(obj),planes)
    mesh=bpy.data.meshes.new('ApproachCut_'+obj.name)
    mesh.from_pydata(v.tolist(),[],f.tolist())
    mesh.materials.append(old.materials[0])
    smooth=data_array(old.polygons,'use_smooth',1,'?').ravel()
    mesh.polygons.foreach_set('use_smooth',smooth[parents])
    layer=mesh.uv_layers.new(name=old.uv_layers[0].name)
    layer.data.foreach_set('uv',uv.ravel())
    mesh.update()
    require(not mesh.validate(),obj.name+' invalid mesh')
    obj.data=mesh
    require(all(np.array_equal(a,b) for a,b in zip(overlay_arrays(obj),(v,f,uv),strict=True)),
            obj.name+' changed on installation')
    report['uvSHA256']=hashlib.sha256(uv).hexdigest()
    return report


def uv_projection(local,faces):
    tri=local.astype('d')[faces]
    normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    require(np.all(np.linalg.norm(normal,axis=1)>1.e-10),'collapsed approach triangle')
    axes=np.array([[1,2],[0,2],[0,1]])[np.argmax(abs(normal),axis=1)]
    return tri[np.arange(len(tri))[:,None,None],np.arange(3)[None,:,None],axes[:,None,:]].astype('f')


def material_data(table):
    import bpy
    mats={}
    for key,parameters in table.items():
        require(len(parameters)==6 and all(0<=v<=1 for v in parameters),('bad material',key))
        r,g,b,metal,rough,alpha=parameters
        name='GH_Approach_'+key
        require(not bpy.data.materials.get(name),('material collision',name))
        mat=bpy.data.materials.new(name)
        require(mat.name==name,('truncated material',name))
        mat.use_nodes=True
        bsdf=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        mat.diffuse_color=(r,g,b,alpha)
        bsdf.inputs['Base Color'].default_value=(r,g,b,1.)
        bsdf.inputs['Metallic'].default_value=metal
        bsdf.inputs['Roughness'].default_value=rough
        bsdf.inputs['Alpha'].default_value=alpha
        if alpha<1:
            mat.surface_render_method='BLENDED'
        mats[key]=mat
    return mats


def part_data(part,rows):
    key=part['name'].split('_',1)[0]
    require(key in ENDS,part['name'])
    row=rows[key][0]
    pivot=np.array([*row['centre'],row['crownZ']],dtype='d')
    source=np.asarray(part['vertices'],dtype='d')
    faces=np.asarray(part['faces'])
    require(source.ndim==2 and source.shape[1]==3 and np.isfinite(source).all(),part['name'])
    require(faces.ndim==2 and faces.shape[1]==3 and faces.dtype.kind in 'iu'
            and faces.min()>=0 and faces.max()<len(source),('invalid index',part['name']))
    local=(source-pivot).astype('f')
    uv=uv_projection(local,faces)
    error=float(np.abs(local.astype('d')+pivot.astype('f')-source).max())
    require(error<.00005 and np.isfinite(uv).all(),('precision',part['name'],error))
    return key,pivot,local,faces.astype('i'),uv,error


def attach(scene,geometry,sha):
    import bpy
    parent=bpy.data.collections.new('A1-A2 · 25m 접속부 검토 사본')
    scene.collection.children.link(parent)
    groups={}
    for key in ENDS:
        group=bpy.data.collections.new('GH_Approach_'+key)
        parent.children.link(group)
        groups[key]=group
    mats=material_data(geometry['materials'])
    manifest={}
    for index,part in enumerate(geometry['parts']):
        key,pivot,local,faces,uv,error=part_data(part,geometry['rows'])
        name,finish=part['name'],part['material']
        token=(name,finish)
        require(token not in manifest and finish in mats,('invalid or duplicate part',token))
        label=f'GH_AP_{index:04}_'+name+'_'+finish
        mesh=bpy.data.meshes.new(label)
        mesh.from_pydata(local.tolist(),[],faces.tolist())
        mesh.materials.append(mats[finish])
        mesh.uv_layers.new(name='UVMap').data.foreach_set('uv',uv.ravel())
        mesh.update()
        require(not mesh.validate() and len(mesh.polygons)==len(faces),('invalid approach',token))
        obj=bpy.data.objects.new(label,mesh)
        obj.location=tuple(pivot)
        obj['spanId']=SPAN
        obj['segment']=key
        obj['part']=name
        obj['finish']=finish
        obj['estimate']=True
        obj['applied']=False
        obj['approved']=False
        obj['notNavigable']=True
        obj['geometrySHA256']=sha
        groups[key].objects.link(obj)
        manifest[token]=dict(object=obj.name,segment=key,part=name,finish=finish,vertices=len(local),
                             triangles=len(faces),maxPlacementErrorM=error,
                             uvSHA256=hashlib.sha256(uv).hexdigest())
    require({r['segment'] for r in manifest.values()}==set(ENDS),'missing approach')
    bpy.context.view_layer.update()
    return manifest


def inventory(objects):
    """Hash every prior mesh including its placement, bindings, loops and UVs."""
    counts=Counter()
    hashes={}
    for obj in sorted(objects,key=lambda o:o.name):
        if obj.type!='MESH' or obj.name in MASKS or obj.get('spanId')==SPAN:continue
        layer=obj.get('layer')
        if obj.get('spanId')==PRIOR:group='bridge'
        elif layer in ('Trees','Grove','Canopy'):group='trees'
        elif obj.name.startswith(('Road','Width_','Signals_')):group='roads'
        elif obj.name.startswith(('River_','Water','Garden_')):group='groundAndWater'
        elif obj.name.startswith('B_') or obj.get('buildingId'):group='buildings'
        else:group='other'
        counts[group]+=1
        sha=hashes.setdefault(group,hashlib.sha256())
        mesh=obj.data
        fields=[obj.name,layer,obj.get('buildingId'),obj.get('part'),obj.get('finish'),
                obj.hide_render,obj.hide_viewport,len(mesh.vertices),len(mesh.polygons),len(mesh.loops),
                [m.name if m else None for m in mesh.materials],[uv.name for uv in mesh.uv_layers]]
        if group=='trees':fields.append(obj.hide_get())
        sha.update(json.dumps(fields,ensure_ascii=False).encode())
        sha.update(np.asarray(obj.matrix_world,'f').tobytes())
        sha.update(data_array(mesh.vertices,'co',3))
        sha.update(data_array(mesh.loops,'vertex_index',1,'i'))
        for field in ('loop_start','material_index'):
            sha.update(data_array(mesh.polygons,field,1,'i'))
        for uv in mesh.uv_layers:sha.update(data_array(uv.data,'uv',2))
    require(counts['bridge']==6108 and all(counts[k] for k in ('trees','roads','buildings','groundAndWater')),
            ('wrong source inventory',counts))
    return {k:dict(nodes=counts[k],sha256=h.hexdigest()) for k,h in hashes.items()}


def selection(scene,geometry,manifest,sha):
    result=[]
    seen=set()
    for part in geometry['parts']:
        row=manifest[part['name'],part['material']]
        ob=scene.objects[row['object']]
        name,pivot,local,faces,uv,error=part_data(part,geometry['rows'])
        require(ob.get('spanId')==SPAN and ob.get('estimate') and not ob.get('approved')
                and not ob.get('applied') and ob.get('geometrySHA256')==sha
                and ob.get('segment')==name and ob.get('part')==part['name']
                and ob.get('finish')==part['material'] and ob.get('notNavigable'),ob.name)
        mesh=ob.data
        require(len(mesh.materials)==1 and mesh.materials[0].name=='GH_Approach_'+part['material'],ob.name)
        require(np.array_equal(np.asarray(ob.matrix_world)[:3,:3],np.eye(3)) and
                np.array_equal(np.asarray(ob.matrix_world)[:3,3],pivot.astype('f')),ob.name)
        require(np.array_equal(data_array(mesh.vertices,'co',3),local)
                and np.array_equal(data_array(mesh.loops,'vertex_index',1,'i').reshape(-1,3),faces)
                and len(mesh.uv_layers)==1 and np.array_equal(
                    data_array(mesh.uv_layers[0].data,'uv',2).reshape(-1,3,2),uv),ob.name)
        seen.add(ob.name)
        result.append(ob)
    require(seen=={o.name for o in scene.objects if o.get('spanId')==SPAN},'unlisted approach object')
    return result


def export_only(objects,glb):
    import bpy
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:obj.select_set(True)
    require({o.name for o in bpy.context.selected_objects}=={o.name for o in objects},'selection leaked')
    result=bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',use_selection=True,
                export_yup=True,export_apply=True,export_animations=False,export_extras=True,
                export_texcoords=True,export_normals=True,export_materials='EXPORT')
    require('FINISHED' in result and glb.stat().st_size>0,'GLB export failed')
    # Refuse a silent whole-city export, missing UV sets or lost ownership.
    with glb.open('rb') as stream:
        header=stream.read(20)
        require(header[:4]==b'glTF' and header[16:20]==b'JSON',glb.name)
        doc=json.loads(stream.read(int.from_bytes(header[12:16],'little')))
    require(len(doc['nodes'])==len(objects)==len(doc['meshes']),'GLB object count mismatch')
    keys=set()
    for node in doc['nodes']:
        tags=node['extras']
        require(tags['spanId']==SPAN,('unexpected GLB object',node['name']))
        keys.add((tags['part'],tags['finish']))
        prim,=doc['meshes'][node['mesh']]['primitives']
        require({'POSITION','NORMAL','TEXCOORD_0'}<=prim['attributes'].keys(),node['name'])
        require(doc['materials'][prim['material']]['name']=='GH_Approach_'+tags['finish'],node['name'])
    require(keys=={(o['part'],o['finish']) for o in objects},'GLB identity mismatch')


def main():
    import bpy
    require(bpy.app.background and Path(bpy.data.filepath).resolve()==ORIGINAL.resolve(),
            'open the original A1-A2 r1/city/Galhyeon-city.blend')
    args=sys.argv[sys.argv.index('--')+1:]
    require(len(args)==2,'expected geometry folder and new output directory')
    numeric,out=[Path(arg).expanduser().resolve() for arg in args]
    require(not out.exists() and not out.is_symlink() and not out.is_relative_to(ORIGINAL.parent),
            'choose an unused directory outside the r1 city')
    require(not out.is_relative_to(ROOT.parents[1]/'packages') and not out.is_relative_to(ROOT.parent/'web'),
            'public asset directories are not review destinations')
    geom=numeric/'geometry.json'
    prior=ORIGINAL.with_name('context.json')
    inputs={path:digest(path) for path in (ORIGINAL,prior,geom,Path(__file__).resolve())}
    source,geometry=read(prior),read(geom)
    require(source['span']==PRIOR and source['packedSHA256']==inputs[ORIGINAL]
            and source['bridgeNodes']==6108 and source['bodyCount']==435,'unexpected city baseline')
    for doc in (source,geometry):
        require(doc['estimate'] is True and doc['approved'] is False and doc['applied'] is False,
                'only isolated review inputs are supported')
    scene=bpy.context.scene
    require(scene.get('inspectionOnly')==PRIOR,'missing source review marker')
    city=bpy.data.texts['map.json'].as_string()
    planes=terminals(source,geometry['rows'])
    bpy.context.view_layer.update()
    baseline=inventory(scene.objects)
    out.mkdir(parents=True,exist_ok=False)
    path=out/'Galhyeon-city.blend'
    glb=out/'Galhyeon-approach.glb'
    cuts={name:trim_overlay(scene.objects[name],planes) for name in MASKS}
    clipped={k:[hashlib.sha256(a).hexdigest() for a in overlay_arrays(scene.objects[k])] for k in MASKS}
    parts=attach(scene,geometry,inputs[geom])
    report=dict(span=SPAN,estimate=True,applied=False,approved=False,verifiedElevation=False,
                notNavigable=True,origin=[198450,534750],crs='EPSG:5186',datumM=55,
                sourceSHA256=inputs[ORIGINAL],sourceContextSHA256=inputs[prior],
                geometrySHA256=inputs[geom],contextCode=inputs[Path(__file__).resolve()],
                bridgeNodes=baseline['bridge']['nodes'],bodyCount=len(json.loads(city)['buildings']),
                partCount=len(parts),triangles=sum(r['triangles'] for r in parts.values()),
                parts=list(parts.values()),protectedMeshes=baseline,terminalPlanes=planes,
                cartography=cuts,overlaySHA256=clipped,trialOnlyTreeHold=[],
                hold=source['hold'],riverPathConflictsKept=source['riverPathConflictsKept'],
                scope='Two estimated approach studies. No route update, approval or public import.')
    scene['inspectionOnly']=SPAN
    bpy.data.texts.new(SPAN+'-review.json').write(json.dumps(report,ensure_ascii=False,indent=2))
    bpy.ops.object.select_all(action='DESELECT')
    require('FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(path),copy=True,compress=True),
            'copy was not saved')
    require('FINISHED' in bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False),'cannot read saved city')
    bpy.context.view_layer.update()
    scene=bpy.context.scene
    require(scene.get('inspectionOnly')==SPAN and bpy.data.texts['map.json'].as_string()==city,'map changed')
    require(inventory(scene.objects)==baseline,'prior city meshes, coordinates or UVs changed')
    for k in MASKS:
        arrays=overlay_arrays(scene.objects[k])
        require([hashlib.sha256(a).hexdigest() for a in arrays]==clipped[k],('changed cut overlay',k))
        residual(*arrays[:2],planes)
    require(all(im.packed_file for im in bpy.data.images if im.source=='FILE' and im.filepath and im.users),
            'unpacked source texture')
    for key,row in json.loads(city)['buildings'].items():
        ob=scene.objects[key]
        require(np.linalg.norm(np.asarray(ob.location)[:2]+[198450,534750]-row['centroid'])<.01,key)
        if row.get('height'):
            require(abs(max(pt.co.z for pt in ob.data.vertices)-row['height'])<.002,key)
    export_only(selection(scene,geometry,parts,inputs[geom]),glb)
    for p,sha in inputs.items():require(sha==digest(p),('changed input',p))
    report.update(packedSHA256=digest(path),glb=glb.name,glbSHA256=digest(glb))
    with (out/'context.json').open('x',encoding='utf-8') as stream:
        json.dump(report,stream,ensure_ascii=False,indent=2,allow_nan=False)
        stream.write('\n')
    print('Isolated approach copy verified:',len(parts),report['packedSHA256'])


if __name__=='__main__':
    main()
