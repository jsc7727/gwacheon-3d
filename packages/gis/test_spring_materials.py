"""Read-only B_8805 mesh/material check. Does not run Blender or issue a decision.

uv run --locked python -B test_spring_materials.py [--candidate PATH]
An isolated file is checked against the pinned trial. If there is an adjacent
queue.json we also verify that candidate's own archived recipe and evidence.
"""
import argparse
import ast
from dataclasses import dataclass
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import struct

import numpy as np

GIS = Path(__file__).resolve().parent
BLENDER = GIS.parents[1] / 'apps/blender'
ROOT = BLENDER / 'review-queue/20261216-gail'
OLD = ROOT / 'r3'
TRIAL = ROOT / 'refinements/trial-cafe-01'
ID = 'B_8805'
DEFAULT = TRIAL / 'copies' / (ID+'.blend')
PIN = 'ba1d5a0ddb3d47f54928c6fc5b1bd7ba45307939d3f24c47d4414f64a0096637'
DETAIL = ID + '_Detail_'
TRANSFERS = {'Clay': ('Bark', 60, 240), 'Steel': ('Cover', 12, 57), 'Zinc': ('Graphite', 17, 59)}
# Source wall in district east/north metres. A building copy is centred on
# the municipal centroid and its vertical coordinates are plinth-relative.
ORIGIN = np.array([36.548, 443.529])
AXIS = np.array([23.251, 434.177]) - ORIGIN
WIDTH = np.linalg.norm(AXIS)
AXIS /= WIDTH
BASIS = np.column_stack((AXIS, [AXIS[1], -AXIS[0]]))
CENTRE = np.array([35.764, 433.094])
TOL = .00008


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def baseline():
    require(sha(TRIAL/'trial.json') == PIN, 'trial provenance')
    trial = read(TRIAL/'trial.json')
    require(trial['baseline']=='r3' and trial['status']=='trial-only' and trial['approved'] is False
            and trial['ids']==[ID], 'wrong trial')
    path = OLD/'decisions'/f'{ID}.json'
    require(sha(path)==trial['priorDecisionSHA256'], 'prior decision changed')
    decision = read(path)
    require(decision['id']==ID and decision['result']=='approved', 'prior identity')
    require(sha(OLD/'queue.json')==decision['manifestSHA256']==trial['priorManifest'], 'r3 manifest')
    require(sha(OLD/f'{ID}.blend')==decision['sha256'], 'r3 individual')
    require(read(OLD/'queue.json')['districtSHA256']==decision['districtSHA256'], 'r3 city reference')
    require(sha(DEFAULT.parent/'queue.json')==trial['manifest'], 'trial manifest')
    for relative, expected in trial['inputs'].items():
        require(sha(TRIAL.parent/relative)==expected, 'trial source changed '+relative)
    return decision


def provenance(file):
    directory = file.parent
    manifest = read(directory/'queue.json')
    require(manifest['batch']==ROOT.name, 'wrong batch')
    row, = [r for r in manifest['entries'] if r['id']==ID]
    require(row['file']==file.name and sha(file)==row['sha256'], 'candidate hash or filename')
    (module,review,_), = [s for s in manifest['recipe']['sources'] if ID in s[2]]
    require(row['source']==module and re.fullmatch('[a-zA-Z0-9_]+', module)
            and re.fullmatch('[a-zA-Z0-9_-]+', review), 'invalid source key')
    py, refs = module+'.py', review+'-review.json'
    for name in (py, refs):
        hashes = [h for path,h in manifest['inputs'].items() if Path(path).name==name]
        require(hashes == [sha(directory/'sources'/name)], 'recipe SHA-256 '+name)
    document = read(directory/'sources'/refs)[ID]
    require(document['limits']==row['limits'], 'manifest limitations')
    return (directory/'sources'/py).read_text(), document


def evidence(source, candidate, old_doc, new_doc):
    # The reference source is archived, read only as syntax and never run.
    expected = source.replace("'Steel' if j%2 else 'Zinc'", "'Cover' if j%2 else 'Graphite'")
    expected = expected.replace("else 'Clay',vs,", "else 'Bark',vs,")
    require(ast.dump(ast.parse(expected))==ast.dump(ast.parse(candidate)), 'unexpected recipe edit')
    for field in ('url','addressSource','date','view','scope','sign','otherViews','photos','lot',
                  'rearEvidence','groundFit','estimatesM','obstacles','obstacleKinds','additionalStreetViews'):
        require(old_doc[field]==new_doc[field], 'changed source or geometry record '+field)
    require(new_doc['obstacleKinds']==['door','door'] and len(new_doc['obstacles'])==2, 'door count')
    require(new_doc['lot']['register']=='11081100188600' and new_doc['lot']['unit']=='A동',
            'wrong registered unit')


def ptr(data, offset):
    return struct.unpack_from('<Q', data, offset)[0]


def decode(file):
    spec = spec_from_file_location('review_arrays', BLENDER/'studies/real/lanes-review/rebuild.py')
    helper = module_from_spec(spec)
    spec.loader.exec_module(helper)
    arrays = helper.mesh_arrays({'individualFile':file, 'id':ID})
    # mesh_arrays validated this 5.02 stream. Read the additional Mesh and
    # Object fields from that same immutable backing store, not a second file.
    raw = next(iter(arrays.values()))[0].obj
    require(raw[:17]==b'BLENDER17-01v0502', 'expected pinned Blender 5.02 block layout')
    data, objects, meshes, materials = {}, {}, {}, {}
    view = memoryview(raw)
    index = 17
    current = None
    while index+32<=len(raw):
        code, _, addr, size, _ = struct.unpack_from('<4sIQQQ',raw,index)
        start = index+32
        index = start+size
        require(index<=len(raw), 'truncated block')
        buf = view[start:index]
        if code==b'DATA':
            data[addr] = buf
            if current is not None:
                current.append(buf)
            continue
        current = None
        if code[:2] not in (b'OB',b'ME',b'MA') or code[2:]!=b'\0\0':
            continue
        name = raw[start+42:start+160].split(b'\0',1)[0].decode()
        if code[:2]==b'MA':
            materials[addr] = name
        elif code[:2]==b'OB':
            objects[ptr(buf,560)] = (name,buf)
        else:
            current = []
            meshes[name] = (addr,buf,current)
    require(meshes.keys()==arrays.keys() and len(objects)==len(meshes), 'mesh/object inventory')
    result = {}
    for full, (vertices, indices) in arrays.items():
        name = re.sub(r'\.\d{3}$','',full)
        require(name not in result and (name==ID or name.startswith(ID+'_')), 'duplicate '+name)
        addr, me, blocks = meshes[full]
        label, ob = objects[addr]
        require(len(me)==1960 and len(ob)==1296 and re.sub(r'\.\d{3}$','',label)==name, 'object '+name)
        # One actual data-linked material, without object-level overrides.
        slot = data[ptr(me,424)]
        require(len(slot)==8 and data[ptr(ob,720)]==bytes(8) and data[ptr(ob,728)]==bytes(1),
                'material override '+name)
        material = materials[ptr(slot,0)]
        require(material==('Building' if name==ID else name.rsplit('_',1)[1]), 'wrong material '+name)
        nv, ne, nf, nc = struct.unpack_from('<4I', me, 432)
        def channel(key, stride):
            records = [blocks[j+1] for j,v in enumerate(blocks[:-1])
                       if v==key and len(blocks[j+1])==stride]
            require(len(records)==1, (name,key))
            return records[0]
        points = np.frombuffer(vertices,'<f4').reshape(nv,3)
        ids = np.frombuffer(indices,'<i4').reshape(nc)
        offsets = np.frombuffer(data[ptr(me,448)],'<i4').reshape(nf+1)
        edges = np.frombuffer(channel(b'.edge_verts\0',ne*8),'<i4').reshape(ne,2)
        ce = np.frombuffer(channel(b'.corner_edge\0',nc*4),'<i4')
        uv = np.frombuffer(channel(b'UVMap\0',nc*8),'<f4').reshape(nc,2)
        require(np.isfinite(points).all() and np.isfinite(uv).all(), 'non-finite '+name)
        require(offsets[0]==0 and offsets[-1]==nc and np.all(np.diff(offsets)>=3), 'face loops '+name)
        require(ids.min()>=0 and ids.max()<nv and ce.min()>=0 and ce.max()<ne, 'index '+name)
        adjacent = np.roll(ids,-1)
        adjacent[offsets[1:]-1] = ids[offsets[:-1]]
        require(np.array_equal(np.sort(edges[ce],axis=1), np.sort(np.c_[ids,adjacent],axis=1)),
                'edge topology '+name)
        require(len(np.unique(ids))==nv and len(np.unique(ce))==ne
                and len(np.unique(np.sort(edges,axis=1),axis=0))==ne, 'loose or duplicate topology '+name)
        result[name] = Mesh(points, ids, offsets, edges, uv, bytes(ob[744:928]))
    return result


@dataclass
class Mesh:
    points: np.ndarray
    ids: np.ndarray
    offsets: np.ndarray
    edges: np.ndarray
    uv: np.ndarray
    transform: bytes

    def segment(self, keep, include_uv=True):
        # Filter whole faces and densely renumber only the retained vertices.
        # Winding, corner order, connected vertex identities and edges matter.
        sizes = np.diff(self.offsets)
        corners = np.repeat(keep,sizes)
        verts, remap = np.unique(self.ids[corners],return_inverse=True)
        return (self.transform,self.points[verts].tobytes(),remap.tobytes(),sizes[keep].tobytes(),
                self.uv[corners].tobytes() if include_uv else None)

    def full(self):
        return (self.transform,self.points.tobytes(),self.ids.tobytes(),self.offsets.tobytes(),
                np.sort(self.edges,axis=1)[np.lexsort(np.sort(self.edges,axis=1).T)].tobytes(),
                self.uv.tobytes())

    def wall(self):
        return (self.points[:,:2]+CENTRE-ORIGIN) @ BASIS


def whole_faces(mesh, marked):
    """Material boundaries cannot split a polygon or a shared vertex."""
    corners = marked[mesh.ids]
    first = mesh.offsets[:-1]
    faces = np.logical_and.reduceat(corners,first)
    require(np.array_equal(faces,np.logical_or.reduceat(corners,first)), 'split face')
    return faces


def door_mask(mesh, planks, doc):
    hit = np.zeros(len(mesh.points),bool)
    basis = np.linalg.inv(np.array([[.646,.763],[-.763,.646]]))
    for ring,(hinge,side) in zip(doc['obstacles'], ((5.121,1),(7.603,-1)), strict=True):
        def on_leaf(xy):
            return ((xy-[hinge,.218])*[side,1.]) @ basis
        obstacle = on_leaf((np.asarray(ring)-ORIGIN) @ BASIS)
        goal = [[0,-.021],[1.009,-.021],[1.009,.118],[0,.118]]
        require(np.allclose(obstacle,goal,rtol=0,atol=TOL), 'obstacle position')
        x,d = on_leaf(mesh.wall()).T
        for j in planks:
            u = x-j*.144
            marker = ((abs(u)<TOL)|(abs(u-.139)<TOL)) & ((abs(d)<TOL)|(abs(d-.06)<TOL))
            require(marker.sum()==8 and not (hit & marker).any(), ('door vertices',hinge,j))
            z = mesh.points[marker,2]
            require((abs(z-2.421)<TOL).sum()==4 and (z<0).sum()==4, 'door height')
            faces = whole_faces(mesh,marker)
            require(faces.sum()==6 and (np.diff(mesh.offsets)[faces]==4).all(), 'board topology')
            hit |= marker
    return whole_faces(mesh,hit)


def tile_mask(mesh):
    x,d = mesh.wall().T
    z = mesh.points[:,2]
    return whole_faces(mesh,(abs(d-.143)<TOL) & (x>=9.338-TOL) & (x<=WIDTH-.034+TOL)
                       & (z<=2.397+TOL))


def totals(meshes):
    return tuple(sum(len(getattr(m,key)) for m in meshes.values()) for key in ('points','edges','ids'))


def check_bark_uv(mesh):
    # Clay has a 1 m brick texture using surfaces.project. Bark has no map,
    # so daylight.py retains its initial dominant-axis projection at 10 m.
    require(np.all(np.diff(mesh.offsets)==4), 'non-quad door faces')
    corners = mesh.points[mesh.ids].reshape(-1,4,3)
    normals = np.cross(corners[:,1]-corners[:,0], corners[:,2]-corners[:,0])
    skip = np.repeat(abs(normals).argmax(axis=1), 4)
    district = corners.reshape(-1,3)+np.array([*CENTRE,0], dtype='<f4')
    expected = district[np.arange(3)!=skip[:,None]].reshape(-1,2)/10
    require(np.array_equal(expected,mesh.uv), 'unexpected door UVs')


def verify_change(old, new, doc):
    # Compare each face as an ordered index loop under a dense relabelling
    # of its material subset. This would reject e.g. swapped winding, even
    # though a multiset of XYZ coordinates would be unchanged.
    require(len(old)==31 and new.keys()==old.keys()|{DETAIL+'Cover',DETAIL+'Bark'}, 'mesh names')
    changed = {DETAIL+k for k in ('Clay','Steel','Zinc','Graphite')}
    other = old.keys()-changed
    for name in other:
        require(old[name].full()==new[name].full(), 'unexpected change '+name)
    require(totals(old)==totals(new), 'vertices/edges/corners changed')
    require(sum(len(m.offsets)-1 for m in old.values())==sum(len(m.offsets)-1 for m in new.values()),
            'face count changed')
    door_mask(new[DETAIL+'Earth'], (0,4), doc)
    check_bark_uv(new[DETAIL+'Bark'])
    transfers = []
    for donor,(recipient,count,nc) in TRANSFERS.items():
        src,dst = DETAIL+donor,DETAIL+recipient
        a,b = old[src],new[dst]
        classify = (lambda m:door_mask(m,(1,2,3,5,6),doc)) if donor=='Clay' else tile_mask
        left,right = classify(a),classify(b)
        require(left.sum()==right.sum()==count and np.diff(a.offsets)[left].sum()==nc, donor+' totals')
        require(a.segment(left,False)==b.segment(right,False), donor+' reassigned geometry')
        require(a.segment(~left)==new[src].segment(np.ones(len(new[src].offsets)-1,bool)),
                donor+' retained geometry or UV')
        if dst in old:
            require(b.segment(~right)==old[dst].segment(np.ones(len(old[dst].offsets)-1,bool)),
                    recipient+' preexisting faces or UV')
        else:
            require(right.all(), recipient+' contains extra geometry')
        uv_changed = a.segment(left)!=b.segment(right)
        require(uv_changed==(donor=='Clay'), 'unexpected UV change '+donor)
        transfers.append(dict(before=donor,after=recipient,faces=count,corners=nc,uvChanged=uv_changed))
    return dict(unchangedMeshes=len(other),vertices=totals(new)[0],edges=totals(new)[1],
                corners=totals(new)[2],faces=sum(len(m.offsets)-1 for m in new.values()),
                transfers=transfers,obstacles=len(doc['obstacles']))


def verify(candidate=DEFAULT):
    candidate = Path(candidate).resolve(strict=True)
    require(candidate.is_file() and candidate.suffix=='.blend', 'expected a .blend file')
    decision = baseline()
    base = OLD/(ID+'.blend')
    old_py, old_doc = provenance(base)
    trial_py, trial_doc = provenance(DEFAULT)
    evidence(old_py,trial_py,old_doc,trial_doc)
    old, trial = decode(base), decode(DEFAULT)
    result = verify_change(old,trial,trial_doc)
    queue = candidate.with_name('queue.json').is_file()
    if candidate != DEFAULT:
        if queue:
            py, doc = provenance(candidate)
            evidence(old_py,py,old_doc,doc)
        current = decode(candidate)
        require(current.keys()==trial.keys(),'candidate mesh set')
        for name in current:
            require(current[name].full()==trial[name].full(), 'candidate differs from tested copy '+name)
    return dict(id=ID,referenceSHA256=decision['sha256'],trialSHA256=sha(DEFAULT),
                candidate=str(candidate),candidateSHA256=sha(candidate),
                candidateProvenance='queue-and-sources' if queue else 'standalone geometry only',
                **result)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--candidate', type=Path, default=DEFAULT)
    print(json.dumps(verify(cli.parse_args().candidate), indent=2, ensure_ascii=False))
