"""Plan and audit the P6 Garden_Walk cut in an isolated review directory.

Run with the GIS interpreter. --preflight LINE performs an in-memory GLB
comparison only. --check DIR verifies the original and reopened Garden_Walk
snapshots. --prepare DIR is called by galhyeon_context_fit.py in its new DIR.
Neither inspection uses a route mesh or modifies the public map.
"""
import argparse
import json
import mmap
from pathlib import Path

import numpy as np
import shapely as sh

GIS = Path(__file__).resolve().parent
ASSETS = GIS.parent/'assets'
PARTS = ('P6_Left_Column','P6_Right_Column')
MAX_XY = .000035  # 35 micrometres, float32 ENU storage at the P6 station
MAX_Z = .000002
MAX_LOST = .00015  # m², cumulative symmetric difference, not an inset radius


def require(ok, message):
    if not ok:
        raise ValueError(message)


def collars(data):
    """The 64 actual vertices of each embedded Pour ring, not a shaft radius."""
    result = {}
    for part in PARTS:
        ring = data[part]
        polygon = sh.convex_hull(sh.multipoints(ring))
        require(len(ring)==64 and len(polygon.exterior.coords)==65, (part,'bottom rim'))
        require(3.28 < polygon.area < 3.30, (part,'unexpected collar area',polygon.area))
        result[part] = polygon
    return result


def snapper(foot):
    """Round to the closest usable mesh point on the outside of every active edge.

    Ordinary float32 rounding can put a corner several microns inside the
    pier. At a rim vertex enforce both adjoining edge half-planes. Points
    away from the cut are never rounded again or shifted by a fixed buffer.
    """
    ring = np.asarray(sh.orient_polygons(foot).exterior.coords)
    a, edges = ring[:-1],np.diff(ring,axis=0)
    normals = edges[:,[1,0]] * [1.,-1.]
    normals /= np.linalg.norm(normals,axis=1)[:,None]
    offsets = np.array([(i,j) for i in range(-2,3) for j in range(-2,3)])
    def snap(xy):
        dist = np.einsum('ij,ij->i',xy-a,normals)
        active = abs(dist)<1.e-8
        if not active.any() or dist.max()>1.e-8:
            return xy
        centre = np.asarray(xy,dtype='f')
        nearby = centre + offsets*np.abs(np.spacing(centre))
        signed = np.einsum('ijk,jk->ij',nearby[:,None,:]-a[active],normals[active])
        valid = nearby[(signed>1.e-9).all(axis=1)]
        require(len(valid)>0, ('no exterior rounding found',xy))
        error = np.linalg.norm(valid-xy,axis=1)
        require(error.min()<MAX_XY, ('rim rounding',error.min()))
        return valid[error.argmin()]
    return snap


def weights(source, points):
    basis = (source[1:,:2]-source[:1,:2]).T
    uv = np.linalg.solve(basis,(points-source[0,:2]).T).T
    return np.column_stack((1.-uv.sum(axis=1),uv))


def projected(xyz):
    return sh.polygons(xyz[:,:,:2])


def overlapping(polys, mask):
    candidates = np.flatnonzero(sh.intersects(polys,mask))
    areas = sh.area(sh.intersection(polys[candidates],mask))
    return candidates[areas>0],float(areas.sum())


def cut(data):
    masks = collars(data)
    foot = masks[PARTS[0]]
    snap = snapper(foot)
    xyz = data['xyz'].astype('d')
    polys = projected(xyz)
    indices,area = overlapping(polys,foot)
    require(len(indices)>0 and 2.40<area<2.46, ('P6 moved: inspect this revision',area))
    require(not overlapping(polys,masks[PARTS[1]])[1], 'P6 right overlaps another path')
    triangles,parents,uvs = [],[],[]
    for i in indices:
        rest = polys[i].difference(foot)
        tri = xyz[i]
        source_uv = data['uv'][i].reshape(3,-1)
        for piece in sh.get_parts(sh.constrained_delaunay_triangles(rest)):
            pts = np.array([snap(xy) for xy in np.asarray(piece.exterior.coords)[:-1]])
            require(pts.shape==(3,2), ('unexpected polygon',i))
            if sh.is_ccw(piece.exterior)!=sh.is_ccw(polys[i].exterior):
                pts = pts[::-1]
            bary = weights(tri,pts)
            triangles.append(np.column_stack((pts,bary @ tri[:,2])))
            uvs.append((bary @ source_uv).reshape(data['uv'][i].shape))
            parents.append(i)
    return dict(removed=indices,parent=np.asarray(parents),xyz=np.asarray(triangles,dtype='f'),
                uv=np.asarray(uvs,dtype='f'))


def audit(before, after, changes):
    masks = collars(before)
    for part in PARTS:
        require(np.array_equal(before[part],after[part]), (part,'column moved'))
    foot = masks[PARTS[0]]
    old = before['xyz'].astype('d')
    new = after['xyz'].astype('d')
    polys = projected(old)
    removed, area = overlapping(polys,foot)
    require(np.array_equal(changes['removed'],removed), 'wrong faces selected')
    unchanged = np.ones(len(old),dtype=bool)
    unchanged[removed] = False
    first = int(unchanged.sum())
    for field in ('xyz','uv'):
        require(np.array_equal(before[field][unchanged],after[field][:first]),field+' outside cut changed')
        require(np.array_equal(changes[field],after[field][first:]),field+' changed on save')
    report = dict(removedFaces=removed.tolist(), replacementCount=len(new)-first,
                  untouchedCount=first, footprintM2=foot.area, sourceOverlapM2=area,
                  residualM2={}, side='P6_Left_Column', maxHeightErrorM=0., maxUVError=0.,
                  maxBoundaryErrorM=0., outsideChangeM2=0.)
    new_poly = projected(new)
    for part,mask in masks.items():
        _,old_area = overlapping(polys,mask)
        _,left = overlapping(new_poly,mask)
        if part==PARTS[1]:
            require(old_area==0., 'P6 right unexpectedly intersects pavement')
        require(left==0., (part,'residual projected area',left))
        report['residualM2'][part] = left
    require(2.40<area<2.46 and set(changes['parent'])==set(removed), 'unexpected P6 coverage')
    # Compare each original triangle separately. A missing sliver in one
    # triangle cannot be hidden by a duplicate elsewhere on the path.
    for index in removed:
        child = first+np.flatnonzero(changes['parent']==index)
        triangles = new_poly[child]
        require((sh.area(triangles)>1.e-10).all(), (int(index),'degenerate fragments'))
        require(all(sh.is_ccw(p.exterior)==sh.is_ccw(polys[index].exterior) for p in triangles),
                (int(index),'winding'))
        expected = polys[index].difference(foot)
        actual = sh.union_all(triangles)
        require(abs(actual.area-sh.area(triangles).sum())<1.e-9, (int(index),'overlapping triangles'))
        report['outsideChangeM2'] += expected.symmetric_difference(actual).area
        report['maxBoundaryErrorM'] = max(report['maxBoundaryErrorM'],
                                          float(sh.hausdorff_distance(expected.boundary,actual.boundary)))
        points = new[child].reshape(-1,3)
        bary = weights(old[index],points[:,:2])
        z = bary @ old[index,:,2]
        uv = bary @ before['uv'][index].reshape(3,-1)
        report['maxHeightErrorM'] = max(report['maxHeightErrorM'],float(abs(z-points[:,2]).max()))
        report['maxUVError'] = max(report['maxUVError'],float(abs(uv-after['uv'][child].reshape(uv.shape)).max()))
    require(report['outsideChangeM2']<MAX_LOST and report['maxBoundaryErrorM']<MAX_XY, report)
    require(report['maxHeightErrorM']<MAX_Z and report['maxUVError']<.00005, report)
    return report


def read_snapshot(path):
    with np.load(path,allow_pickle=False) as source:
        return dict(source)


def combine(source,changes):
    keep = np.ones(len(source['xyz']),dtype=bool)
    keep[changes['removed']] = False
    return {**source,**{key:np.concatenate((source[key][keep],changes[key])) for key in ('xyz','uv')}}


def preflight(line):
    """Exercise clipping independently using only the real archived GLBs."""
    from test_galhyeon_section import read_glb
    from test_galhyeon_span import enu_matrix
    from test_studies import scene
    source = {}
    with (line/'Galhyeon-P2-P12.glb').open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as raw:
        doc,data = read_glb(raw)
        for node in doc['nodes']:
            fields = node['extras']
            if fields['part'] not in PARTS or fields['finish']!='Pour':continue
            mat = enu_matrix(node)
            prim, = doc['meshes'][node['mesh']]['primitives']
            xyz = data(prim['attributes']['POSITION'],True) @ mat[:3,:3].T + mat[:3,3]
            source[fields['part']] = np.unique(xyz[xyz[:,2]<xyz[:,2].min()+.002,:2],axis=0)
        del data
    with scene(ASSETS) as glb:
        node = glb.nodes['Garden_Walk']
        source['xyz'] = np.concatenate([t for _,t in glb.triangles(node,0)]).astype('f')
        primitive, = glb.doc['meshes'][node['mesh']]['primitives']
        ix = glb.read(primitive['indices']).reshape(-1,3)
        source['uv'] = glb.read(primitive['attributes']['TEXCOORD_0'])[ix].copy()
        del ix
    changes = cut(source)
    return audit(source,combine(source,changes),changes)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preflight',type=Path,metavar='LINE')
    mode.add_argument('--prepare',type=Path,metavar='NEW_DIR')
    mode.add_argument('--check',type=Path,metavar='DIR')
    args = parser.parse_args()
    if args.preflight:
        result = preflight(args.preflight)
    else:
        directory = args.prepare or args.check
        before = read_snapshot(directory/'garden-original.npz')
        if args.prepare:
            changes = cut(before)
            result = audit(before,combine(before,changes),changes)
            with (directory/'garden-patch.npz').open('xb') as stream:
                np.savez_compressed(stream,**changes)
        else:
            changes = read_snapshot(directory/'garden-patch.npz')
            result = audit(before,read_snapshot(directory/'garden-saved.npz'),changes)
    print(json.dumps(result,allow_nan=False))
