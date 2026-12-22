"""Check only the additions exported from a reopened Galhyeon approach copy.

python -B test_approach_copy.py --geometry geometry.json \
    --glb Galhyeon-approach.glb --report /tmp/new-report.json

Input points are metres in the map's east/north/up frame. The glTF exporter
may split vertices at UV and normal seams and reorder faces. Preserve winding
and triangle multiplicity, including geometrically coincident faces.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct

import numpy as np

from galhyeon_grade import APPROACH, crown_z
from test_galhyeon_section import read_glb
from test_galhyeon_span import ORIGIN, close, digest, enu_matrix, require

SPAN='A1-A2-approach'
ENDS=('A1','A2')
MAX_ERROR_M=.00005
MATERIAL_PREFIX='GH_Approach_'


def no_duplicates(pairs):
    obj={}
    for k,v in pairs:
        require(k not in obj,'Duplicate JSON key: '+k)
        obj[k]=v
    return obj


def bounds(points):
    return np.round([points.min(axis=0),points.max(axis=0)],8).tolist()


def array_sha(values,dtype):
    return sha256(np.ascontiguousarray(values,dtype=dtype).tobytes()).hexdigest()


def source_parts(geometry):
    expected={}
    for flag,b in [('estimate',True),('approved',False),('applied',False)]:
        require(geometry.get(flag) is b,'Not an isolated study: '+flag)
    rows=geometry['rows']
    require(set(rows)==set(ENDS),'Expected both abutments')
    axes=json.loads(APPROACH.read_bytes())['axes']
    pivots={}
    for end in ENDS:
        require([v['distanceM'] for v in rows[end]]==[0,5,10,15,20,25],end+' sections')
        for item,ref in zip(rows[end],axes[end][:6],strict=True):
            for key in ('centre','along','across','leftM','rightM'):
                actual=np.asarray(item[key],dtype=float)
                require(actual.shape==np.shape(ref[key]),end+' '+key+' shape')
                close(actual,ref[key],end+' source section '+key,1.e-6)
            close(item['crownZ'],crown_z(end,item['distanceM']),end+' road elevation',1.e-6)
        first=rows[end][0]
        pivots[end]=np.array([*first['centre'],first['crownZ']],dtype=float)
    for part in geometry['parts']:
        name,finish=part['name'],part['material']
        require(name.startswith(('A1_','A2_')) and len(name)>3,'Unknown approach: '+name)
        require(finish and finish in geometry['materials'],'Missing material for '+name)
        key=(name,finish)
        require(key not in expected,'Duplicate source part: '+str(key))
        expected[key]=part
    require({name[:2] for name,_ in expected}==set(ENDS),'Missing approach parts')
    return expected,pivots


def check_material(material,finish,source):
    require(material['name']==MATERIAL_PREFIX+finish,'Wrong material: '+finish)
    pbr=material.get('pbrMetallicRoughness',{})
    require(not any(k.endswith('Texture') for k in (*material,*pbr)) and
            not material.get('extensions'),'Unexpected textured or extended material: '+finish)
    colour=pbr.get('baseColorFactor',[1.,1.,1.,1.])
    require(len(colour)==4,'Bad RGBA: '+finish)
    got=np.asarray([*colour[:3],pbr.get('metallicFactor',1.),pbr.get('roughnessFactor',1.),colour[3]])
    target=np.asarray(source,dtype=float)
    require(target.shape==(6,) and np.all((target>=0)&(target<=1)),'Bad source PBR: '+finish)
    close(got,target,'Linear RGB / metallic / roughness / alpha mismatch: '+finish,1.e-6)
    mode='OPAQUE' if target[5]==1 else 'BLEND'
    require(material.get('alphaMode','OPAQUE')==mode,'Wrong alpha mode: '+finish)
    return dict(name=material['name'],linearPBR=got.tolist(),alphaMode=mode)


def canonical_faces(indices):
    """Cyclic rotations only. Reversing a face changes its canonical triple."""
    shift=indices.argmin(axis=1)[:,None]
    rows=np.arange(len(indices))[:,None]
    order=(shift+np.arange(3))%3
    canon=indices[rows,order]
    sort=np.lexsort(canon[:,::-1].T)
    return canon[sort]


def read_uv(doc,raw,idx,n):
    """The shared GLB reader handles only positions, normals and indices."""
    require(0<=idx<len(doc['accessors']),'Invalid UV accessor')
    a=doc['accessors'][idx]
    v=doc['bufferViews'][a['bufferView']]
    start=v.get('byteOffset',0)
    offset=a.get('byteOffset',0)
    require(a['type']=='VEC2' and a['count']==n and a['componentType']==5126 and
            not a.get('normalized') and 'sparse' not in a and v['buffer']==0 and
            v.get('byteStride',8)==8 and start>=0 and offset>=0 and
            offset+8*n<=v['byteLength'] and start+v['byteLength']<=doc['buffers'][0]['byteLength'],
            'Invalid UV layout')
    json_size=struct.unpack_from('<I',raw,12)[0]
    values=np.frombuffer(raw,dtype='<f4',offset=28+json_size+start+offset,count=n*2).reshape(-1,2)
    require(np.isfinite(values).all(),'Non-finite UV')
    return values


def check_triangles(part,local,normals,ix,pivot,translation,uv):
    """Check the exact expected float32 local coordinates, then world error."""
    label=part['name']+'/'+part['material']
    v=np.asarray(part['vertices'],dtype='<f8')
    faces=np.asarray(part['faces'])
    require(v.ndim==2 and v.shape[1]==3 and len(v)>0 and np.isfinite(v).all(),label+' source vertices')
    require(faces.ndim==2 and faces.shape[1]==3 and len(faces)>0 and faces.dtype.kind in 'iu'
            and faces.min()>=0 and faces.max()<len(v),label+' source triangle indices')
    require(len(np.unique(faces))==len(v),label+' unreferenced source vertex')
    require(ix.shape==faces.shape and ix.max()<len(local),label+' GLB triangle count or index')
    require(len(np.unique(ix))==len(local),label+' unreferenced GLB vertex')
    require(local.shape==normals.shape,label+' normal count')
    close(np.linalg.norm(normals,axis=1),1.,label+' non-unit normals',.002)

    # Blender stores local points in single precision after subtracting the
    # double precision abutment origin. Require exact float32 agreement, not
    # bins which can hide a vertex at the wrong side of a narrow joint.
    projected=(v-pivot).astype('<f4')
    src_unique,src_ids=np.unique(projected,axis=0,return_inverse=True)
    glb_unique,glb_ids=np.unique(local.astype('<f4'),axis=0,return_inverse=True)
    require(np.array_equal(src_unique,glb_unique),label+' GLB local positions differ')
    source_key=canonical_faces(src_ids.reshape(-1)[faces])
    output_key=canonical_faces(glb_ids.reshape(-1)[ix])
    require(np.array_equal(source_key,output_key),label+' changed triangle, count or winding')
    triangles=local[ix]
    cross=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
    areas=np.linalg.norm(cross,axis=1)*.5
    require(areas.min()>1.e-12,label+' degenerate face after export')
    require(np.all(np.einsum('ij,ij->i',cross,normals[ix].mean(axis=1))>0),
            label+' face normal points through the back')
    # Reconstruct every corner's UV in local metres after reindexing.
    # Faces drop the coordinate aligned to their largest normal component.
    axes=np.array([[1,2],[0,2],[0,1]])[np.argmax(np.abs(cross),axis=1)]
    target=np.take_along_axis(triangles,axes[:,None,:],axis=2)
    target[:,:,1]=1.-target[:,:,1]
    uv_error=float(np.max(np.abs(uv[ix]-target)))
    require(uv_error<=5.e-6,f'{label} GLB UV projection error {uv_error:.9f}')
    # Re-expand by source vertex rather than GLB vertex. Every original
    # triangle corner, including coincident positions, was matched above.
    restored=glb_unique[src_ids.reshape(-1)].astype(float)+translation
    difference=np.linalg.norm(restored-v,axis=1)
    worst=float(difference.max())
    require(worst<=MAX_ERROR_M,f'{label} ENU error {worst:.9f} m')
    return dict(part=part['name'],finish=part['material'],sourceVertices=len(v),glbVertices=len(local),
                distinctLocalPositions=len(src_unique),triangles=len(ix),maxPositionErrorM=worst,maxUVError=uv_error,
                sourceBoundsENU=bounds(v),glbBoundsENU=bounds(restored),smallestTriangleM2=float(areas.min()),
                sourceENUSHA256=array_sha(v,'<f8'),sourceFacesSHA256=array_sha(faces,'<u8'),
                restoredENUSHA256=array_sha(restored,'<f8'),matchedLocalPositionsSHA256=array_sha(glb_unique,'<f4'),
                matchedOrientedTrianglesSHA256=array_sha(output_key,'<u8'))


def inspect(geometry,geometry_hash,raw):
    expected,pivots=source_parts(geometry)
    doc,read=read_glb(raw)
    require(len(doc['nodes'])==len(expected),'Missing or surplus exported objects')
    require(not doc.get('textures') and not doc.get('cameras'),'Unexpected external scene components')
    seen=set()
    materials={}
    members={end:[] for end in ENDS}
    for node in doc['nodes']:
        name=node['name']
        require(name and name not in seen,'Duplicate GLB object: '+name)
        seen.add(name)
        require(not node.get('children') and 'skin' not in node and not node.get('extensions'),
                'Unexpected hierarchy or instances: '+name)
        props=node['extras']
        end=props['segment']
        key=(props['part'],props['finish'])
        require(key in expected,'Unknown or repeated GLB part: '+str(key))
        require(end in ENDS and key[0].startswith(end+'_'),name+' wrong abutment')
        require(props.get('spanId')==SPAN and not props.get('buildingId') and
                props.get('estimate') is True and props.get('approved') is False and
                props.get('applied') is False and props.get('notNavigable') is True,
                name+' isolated study flags')
        require(props.get('geometrySHA256')==geometry_hash,name+' geometry SHA-256')
        part=expected.pop(key)
        matrix=enu_matrix(node)
        close(matrix[:3,:3],np.eye(3),name+' rotation or scale',1.e-8)
        translation=matrix[:3,3]
        close(translation,pivots[end].astype('<f4'),name+' abutment pivot',1.e-6)
        mesh=doc['meshes'][node['mesh']]
        require(len(mesh['primitives'])==1,name+' expected one mesh material')
        prim=mesh['primitives'][0]
        require(prim.get('mode',4)==4 and not prim.get('targets') and not prim.get('extensions'),
                name+' expected static triangles')
        attrs=prim['attributes']
        require(not any(k.startswith('COLOR') for k in attrs),name+' unexpected vertex colour')
        mi=prim['material']
        require(0<=mi<len(doc['materials']),name+' invalid material reference')
        material=doc['materials'][mi]
        info=check_material(material,key[1],geometry['materials'][key[1]])
        if key[1] in materials:
            require(materials[key[1]]['index']==mi,'Duplicate material: '+key[1])
        materials[key[1]]=dict(index=mi,**info)
        xyz=read(attrs['POSITION'],True)
        normals=read(attrs['NORMAL'],True)
        indices=read(prim['indices'],False)
        uv=read_uv(doc,raw,attrs['TEXCOORD_0'],len(xyz))
        result=check_triangles(part,xyz,normals,indices,pivots[end],translation,uv)
        members[end].append(dict(node=name,**result))
    require(not expected,'Missing GLB objects: '+str(list(expected)[:4]))
    require(len(materials)==len(doc['materials']),'Unused or duplicate GLB material')
    unused=sorted(set(geometry['materials'])-set(materials))
    def summary(items):
        return dict(objects=len(items),triangles=sum(r['triangles'] for r in items),
                    sourceVertices=sum(r['sourceVertices'] for r in items),glbVertices=sum(r['glbVertices'] for r in items),
                    maxPositionErrorM=max(r['maxPositionErrorM'] for r in items),
                    maxUVError=max(r['maxUVError'] for r in items),
                    glbBoundsENU=bounds(np.array([r['glbBoundsENU'] for r in items]).reshape(-1,3)),
                    objectsByFinish=dict(Counter(r['finish'] for r in items)))
    totals=summary([r for rows in members.values() for r in rows])
    ends={e:dict(lengthM=25,sections=6,pivotENU=pivots[e].tolist(),**summary(members[e]),
                 parts=sorted(members[e],key=lambda r:(r['part'],r['finish']))) for e in ENDS}
    return dict(summary=totals,byEnd=ends,materials=materials,unusedPaletteEntries=unused)


def verify(geometry_path,glb_path):
    data=geometry_path.read_bytes()
    meta=json.loads(data,object_pairs_hook=no_duplicates)
    source_hash=sha256(data).hexdigest()
    raw=glb_path.read_bytes()
    model_hash=sha256(raw).hexdigest()
    result=inspect(meta,source_hash,raw)
    require(digest(geometry_path)==source_hash and digest(glb_path)==model_hash,'Input changed during inspection')
    return dict(geometry=geometry_path.name,geometrySHA256=source_hash,glb=glb_path.name,sha256=model_hash,
                approachSHA256=digest(APPROACH),spanId=SPAN,estimate=True,applied=False,approved=False,
                verifiedElevation=False,notNavigable=True,crs='EPSG:5186',origin=ORIGIN.tolist(),datumM=55,
                unitM=1.,axis='glTF (x,y,z) → ENU (x,−z,y)',maxAllowedPositionErrorM=MAX_ERROR_M,
                scope='별도 사본의 A1·A2 접속부를 각각 25m까지 대조했다. 저장 후 추가 부품의 좌표·면·재질·UV에 대한 수치 검사다.',
                methods=['로컬 정점을 단정밀도로 변환해 일치 여부를 확인하고 각 원본 정점의 월드 좌표 복원 오차를 계산했다.',
                         '면마다 첫 꼭짓점을 순환 정렬하고 방향과 중복 수를 유지해 삼각형 전체를 대조했다. UV와 법선 분할에 따른 정점 수 변화는 허용했다.',
                         '원본·복원 좌표는 원본 정점 순서로 little-endian float64, 원본 면은 uint64다. 대조용 로컬 위치는 정렬된 float32, 면은 그 위치의 순번을 이용한 정렬된 uint64다.'],
                limitations=['기존 교량 및 도시 부품은 이 GLB에 포함하지 않았다. 원본 보존 여부는 사본 제작 기록에서 따로 대조한다.',
                             '종단과 실제 접지, 토공 배치, 지상 보행 가능 여부는 이 검사로 확정하지 않는다.'],**result)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('geometry','glb','report'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    if args.report.exists() or args.report.is_symlink():
        parser.error('Choose a new report path. Existing files are never overwritten.')
    result=verify(args.geometry,args.glb)
    text=json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)+'\n'
    with args.report.open('x',encoding='utf-8') as f:
        f.write(text)
    print(json.dumps(result['summary'],ensure_ascii=False,allow_nan=False))


if __name__=='__main__':
    main()
