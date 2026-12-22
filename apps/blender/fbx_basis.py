"""Repair null corner frames on very acute triangles using double precision."""
from pathlib import Path
import sys
import numpy as np
import bpy

addons=Path(bpy.utils.resource_path('LOCAL'))/'scripts/addons_core'
sys.path.insert(0,str(addons))
from io_scene_fbx import parse_fbx,encode_bin,data_types

def get(node,name):
    return next(item for item in node.elems if item.id==name.encode())

def data(node,name):
    return np.asarray(get(node,name).props[0])

def unit(v):
    return v/np.linalg.norm(v,axis=-1,keepdims=True)

def fix(geom):
    raw=data(geom,'PolygonVertexIndex')
    indices=np.where(raw<0,~raw,raw)
    nl=get(geom,'LayerElementNormal')
    normal=data(nl,'Normals').reshape(-1,3)
    ni=data(nl,'NormalsIndex')
    if get(nl,'MappingInformationType').props[0]==b'ByVertice':
        ni=ni[indices]
    assert len(ni)==len(indices)
    tan=data(get(geom,'LayerElementTangent'),'Tangents').reshape(-1,3)
    bit=data(get(geom,'LayerElementBinormal'),'Binormals').reshape(-1,3)
    assert tan.shape==bit.shape==(len(indices),3)
    # Blender's single precision corner weighting can collapse at a very
    # narrow angle. Recompute only the affected corners, never the geometry.
    mask=np.linalg.norm(normal[ni],axis=1)<1e-4
    mask|=np.linalg.norm(tan,axis=1)<1e-4
    mask|=np.linalg.norm(bit,axis=1)<1e-4
    bad=np.flatnonzero(mask)
    if not len(bad):return 0
    face=(bad//3)[:,None]*3+np.arange(3)
    xyz=data(geom,'Vertices').reshape(-1,3)[indices[face]]
    ul=get(geom,'LayerElementUV')
    uv=data(ul,'UV').reshape(-1,2)[data(ul,'UVIndex')[face]]
    a,b=xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]
    s,t=uv[:,1]-uv[:,0],uv[:,2]-uv[:,0]
    det=s[:,0]*t[:,1]-s[:,1]*t[:,0]
    assert np.all(np.abs(det)>1e-16)
    n=normal[ni[bad]]
    missing=np.linalg.norm(n,axis=1)<1e-4
    n[missing]=unit(np.cross(a[missing],b[missing]))
    normal[ni[bad[missing]]]=n[missing]
    n=normal[ni[bad]]
    tangent=(a*t[:,1,None]-b*s[:,1,None])/det[:,None]
    tangent=unit(tangent-n*(n*tangent).sum(axis=1,keepdims=True))
    tan[bad]=tangent
    bit[bad]=np.cross(n,tangent)*np.sign(det[:,None])
    assert np.isfinite(tan[bad]).all() and np.isfinite(bit[bad]).all()
    return len(bad)

types={getattr(data_types,t.upper()):t for t in ('bool','char','int8','int16','int32','int64',
       'float32','float64','bytes','string','int32_array','int64_array','float32_array',
       'float64_array','bool_array','byte_array')}

def encode(node):
    out=encode_bin.FBXElem(node.id)
    for dtype,value in zip(node.props_type,node.props):
        getattr(out,'add_'+types[dtype])(value)
    out.elems.extend(encode(e) for e in node.elems)
    return out

def repair(path):
    tree,version=parse_fbx.parse(str(path))
    objects=get(tree,'Objects')
    geometries=[node for node in objects.elems if node.id==b'Geometry']
    total=sum(fix(mesh) for mesh in geometries)
    if not total:return
    encode_bin.init_version(version)
    tmp=path.with_suffix('.fixed.fbx')
    with encode_bin.FBXElem.enable_multithreading_cm():
        output=encode(tree)
    encode_bin.write(str(tmp),output,version)
    del output,tree,objects,geometries
    verified,_=parse_fbx.parse(str(tmp))
    assert not any(fix(g) for g in get(verified,'Objects').elems if g.id==b'Geometry')
    tmp.replace(path)
    print('Repaired and re-read FBX corner frames:',total)

if __name__=='__main__':
    repair(Path(__file__).resolve().parents[2]/'packages/assets/Gwacheon.fbx')
