"""Consolidate the UE static mesh by surface after exporting the editable hierarchy to GLB."""
from collections import defaultdict

import bpy
import numpy as np

def values(seq,prop,n,kind=np.float32):
    data=np.empty((len(seq),n),kind)
    seq.foreach_get(prop,data.ravel())
    return data

def batch(profiles):
    # Unreal imports one combined mesh. Avoid making FBX triangulate and
    # recompute thousands of separate mesh data blocks on reimport.
    scene=bpy.context.scene
    groups=defaultdict(list)
    index={}
    for ob in scene.objects:
        ob.select_set(False)
        # Street trees, residential gardens and forest crowns are exported as
        # individual Zelkova instances with 3 LODs in the UE importer.
        # Keep hand-made site planting with the main city, including Bark.
        if ob.type=='MESH' and ob.get('layer') not in ('Entry','Equipment','Trees','Canopy','Grove'):
            assert len(ob.data.materials)==1
            groups[ob.data.materials[0]].append(ob)
    skipped=0
    omitted_area=0.0
    for material,items in groups.items():
        positions,faces,uv=[],[],[]
        ranges=index[material.name]={}
        offset=first=0
        for ob in items:
            mesh=ob.data
            vertices=values(mesh.vertices,'co',3)
            matrix=np.array(ob.matrix_world,np.float32)
            vertices=vertices @ matrix[:3,:3].T+matrix[:3,3]
            corners=values(mesh.loop_triangles,'loops',3,np.int32)
            tris=values(mesh.loop_triangles,'vertices',3,np.int32)
            # Untextured ground layers (water) may have no UV after draping.
            uv_layer=mesh.uv_layers.active
            coords=values(uv_layer.data,'uv',2)[corners] if uv_layer else vertices[tris,:2].copy()
            v=vertices[tris]
            a,b=v[:,1]-v[:,0],v[:,2]-v[:,0]
            # Tangent generation on near-zero area slivers at clipping
            # boundaries is unstable. The original GIS meshes are unchanged.
            normal=np.cross(a,b)
            area2=np.linalg.norm(normal,axis=1)
            longest=np.maximum.reduce([np.linalg.norm(t,axis=1) for t in (a,b,b-a)])
            keep=area2>longest*.00030
            # Preserve the surveyed masses and floors. The threshold is
            # exclusively for detail slivers and clipped, coplanar overlays.
            if ob.name.startswith('B_') and not ob.get('buildingId'):
                keep=area2>0
            skipped+=int((~keep).sum())
            omitted_area+=float(area2[~keep].sum())/2
            # Integer UV shifts preserve tiled materials. Keep values near
            # zero to limit precision loss when the engine builds half UVs.
            coords-=np.floor(coords[:,:1,:])
            if 'asset' not in profiles[material.name]:
                coords[:]=[(0.,0.),(1.,0.),(0.,1.)]
            left,right=coords[:,1]-coords[:,0],coords[:,2]-coords[:,0]
            bad=(np.abs(left[:,0]*right[:,1]-left[:,1]*right[:,0])<1e-10)&keep
            if bad.any():
                drop=np.abs(normal[bad]).argmax(axis=1)
                local=v[bad]-v[bad,:1]
                coords[bad]=local.transpose(0,2,1)[drop[:,None]!=np.arange(3)].reshape(-1,2,3).transpose(0,2,1)
            positions.append(vertices)
            faces.append(tris[keep]+offset)
            uv.append(coords[keep])
            offset+=len(vertices)
            count=len(faces[-1])
            ranges[ob.name]=[first,count]
            first+=count
        merged=bpy.data.meshes.new('UE_'+material.name)
        verts=np.concatenate(positions)
        tri=np.concatenate(faces)
        merged.vertices.add(len(verts))
        merged.vertices.foreach_set('co',verts.ravel())
        merged.loops.add(3*len(tri))
        merged.loops.foreach_set('vertex_index',tri.ravel())
        merged.polygons.add(len(tri))
        merged.polygons.foreach_set('loop_start',np.arange(0,3*len(tri),3,dtype=np.int32))
        merged.update(calc_edges=True)
        assert len(merged.polygons)==first
        merged.uv_layers.new().data.foreach_set('uv',np.concatenate(uv).ravel())
        merged.materials.append(material)
        if material.name.startswith('Leaf'):
            merged.polygons.foreach_set('use_smooth',np.ones(first,dtype=bool))
        obj=bpy.data.objects.new(merged.name,merged)
        scene.collection.objects.link(obj)
        obj.select_set(True)
    bpy.context.view_layer.update()
    assert omitted_area<.01,omitted_area
    print('FBX batches',len(groups),'sliver triangles skipped',skipped,'area m2',omitted_area)
    return index
