"""Check the exported school, library and shop studies against the GIS source.

uv run --locked test_studies.py [--before path/to/previous/assets]
The optional folder holds Gwacheon.glb and map.json from an earlier export.
For a changed GIS source also keep that version's generated/ in the folder.
These checks test placement and geometry. They cannot certify visual evidence.
"""
import argparse
import csv
from collections import defaultdict
from contextlib import contextmanager
import json
import mmap
from pathlib import Path
import struct

import numpy as np
import shapely as sh

ROOT = Path(__file__).resolve().parent
SRC = ROOT/'generated'
LIBRARY = 'B_3171'
SCHOOLS = {'B_12454', 'B_11411', 'B_11751'}
SHOPS = {'B_13673', 'B_3114'}
TARGETS = SCHOOLS | SHOPS | {LIBRARY}
HEIGHT_LINKS = frozenset({'B_1952', 'B_494', 'B_13831'})


def load(path):
    return json.loads(path.read_text())


class Scene:
    """The source GLB uses independent Y-up nodes and uncompressed accessors."""
    def __init__(self, buf):
        self.buf = buf
        magic, version, length, size, kind = struct.unpack_from('<4sIII4s', buf)
        assert (magic, version, length, kind) == (b'glTF', 2, len(buf), b'JSON')
        self.doc = json.loads(buf[20:20+size])
        self.start = 28+size
        assert buf[self.start-4:self.start] == b'BIN\x00'
        self.nodes = {n['name']: n for n in self.doc['nodes']}
        assert len(self.nodes) == len(self.doc['nodes'])
        self.parts = defaultdict(list)
        for n in self.nodes.values():
            assert not {'matrix', 'rotation', 'scale', 'children'}.intersection(n)
            key = n.get('extras', {}).get('buildingId')
            if key:
                assert n['name'].startswith(key+'_'+n['extras']['layer']+'_')
                self.parts[key].append(n)

    def read(self, idx):
        acc = self.doc['accessors'][idx]
        view = self.doc['bufferViews'][acc['bufferView']]
        assert 'byteStride' not in view and not acc.get('sparse')
        dim = {'VEC3': 3, 'VEC2': 2, 'SCALAR': 1}[acc['type']]
        dtype = {5126: '<f4', 5123: '<u2', 5125: '<u4'}[acc['componentType']]
        pos = self.start+view.get('byteOffset', 0)+acc.get('byteOffset', 0)
        return np.frombuffer(self.buf, dtype, acc['count']*dim, pos).copy().reshape(-1, dim)

    def triangles(self, node, ground):
        for p in self.doc['meshes'][node['mesh']]['primitives']:
            assert p.get('mode', 4) == 4
            xyz = self.read(p['attributes']['POSITION']).astype(float)
            xyz += node.get('translation', [0., 0., 0.])
            xyz = xyz[:, [0, 2, 1]]
            xyz[:, 1] *= -1
            xyz[:, 2] -= ground
            assert np.isfinite(xyz).all(), node['name']
            ix = self.read(p['indices']).reshape(-1, 3)
            assert len(ix) and ix.max() < len(xyz), node['name']
            yield self.doc['materials'][p['material']]['name'], xyz[ix]


@contextmanager
def scene(directory):
    with (directory/'Gwacheon.glb').open('rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as buf:
        yield Scene(buf)


def grade(mesh, terrain):
    """Reconstruct the plinth height from the common 10 m terrain triangles."""
    v = np.asarray(mesh['vertices'])
    edges = [face[:2] for face in mesh['faces'] if len(face) == 4]
    if edges:
        xy = np.linspace(*v[edges, :2].transpose(1, 0, 2), 31).reshape(-1, 2)
    else:
        xy = v[:, :2].mean(axis=0, keepdims=True)
    u = (xy-terrain['origin'])/terrain['step']
    idx = np.floor(u).astype(int)
    x, y = idx.T
    a, b = (u-idx).T
    g = terrain['grid']
    assert x.min() >= 0 and x.max()+1 < g.shape[1] and y.min() >= 0 and y.max()+1 < g.shape[0]
    z = ((1-np.maximum(a,b))*g[y,x] + np.minimum(a,b)*g[y+1,x+1] +
         np.maximum(a-b,0)*g[y,x+1] + np.maximum(b-a,0)*g[y+1,x])
    return z.max()


def verify_city(glb, info, source, terrain, meshes):
    """All 435 body nodes must still describe the source location and shell."""
    buildings = info['buildings']
    ids = set(buildings)
    assert len(ids) == 435 and ids == set(source['buildings'])
    assert ids == {name for name in glb.nodes if name.startswith('B_') and name[2:].isdigit()}
    assert set(glb.parts) == {k for k,b in buildings.items() if b['height']}
    assert info['terrain'] == terrain['meta']
    assert all(info[k] == source[k] for k in ('crs', 'origin', 'bounds'))
    datum = terrain['meta']['datumM']
    assert datum == 55 and info['origin'] == [198450, 534750]
    result = {}
    for key, row in source['buildings'].items():
        obj, b, mesh = glb.nodes[key], buildings[key], meshes[key]
        extras = obj['extras']
        assert all(b[k] == v for k,v in row.items()), (key,'source metadata')
        for field in ('height','floors','area','name','unit','address','register'):
            assert extras.get(field) == row.get(field), (key,field)
        g = b['groundM']-datum
        assert abs(g-grade(mesh, terrain)) < .001, (key,'GIS grade')
        assert extras['estimated_grade_m'] == b['groundM'], (key,'GLB grade')
        x,y = np.subtract(row['centroid'], source['origin'])
        pos = obj['translation']
        assert np.allclose(pos,[x,g,-y], atol=.001, rtol=0), (key,'origin')
        tri = np.concatenate([t for _,t in glb.triangles(obj,g)])
        z = tri[:,:,2]
        assert abs(z.min()) < .001 and abs(z.max()-(row['height'] or 0)) < .001, (key,'mass')
        # Include pitched and stepped surfaces, excluding the ground-facing
        # bottom plane. Vertical walls have zero projected area.
        roof = tri[z.min(axis=1)>.001] if row['height'] else tri
        courts = b.get('architectureReview',{}).get('courts')
        if courts:
            # Include only the two actual bottom decks below the openings.
            decks = np.concatenate([t for p in glb.parts[key] if p['extras']['layer']=='CourtBase'
                                   for _,t in glb.triangles(p,g)])
            assert (decks[:,:,2]<0).all()
            bases = sh.union_all(sh.polygons(decks[:,:,:2]))
            holes = sh.union_all([sh.Polygon(np.asarray(r)+[x,y]) for r in courts])
            assert bases.symmetric_difference(holes).area<.01,key
            roof = np.concatenate((roof,decks))
        u,v = (roof[:,1:,:2]-roof[:,:1,:2]).transpose(1,0,2)
        areas = np.abs(u[:,0]*v[:,1]-v[:,0]*u[:,1])*.5
        area = float(areas.sum())
        assert abs(area-row['area']) < .2, (key,area,row['area'])
        if key in TARGETS or courts:
            # Equal area alone can hide a displaced, deformed or mirrored wing.
            verts = np.asarray(mesh['vertices'])
            top = [f for f in mesh['faces'] if len(f)==3 and verts[f,2].min()>0]
            footprint = sh.union_all(sh.polygons(verts[top,:2]))
            shape = sh.union_all(sh.polygons(roof[areas>1e-7,:,:2]))
            assert shape.symmetric_difference(footprint).area < .04, (key,'roof outline')
        result[key] = (*pos,b['groundM'],float(z.max()),area)
    return result


def check_library(layers, groups, extras, spec, mesh):
    estimates = spec['estimatesM']
    h = estimates['mainRoof']
    assert extras['main_roof_estimate_m'] == h and extras['design_reference'] == spec['url']
    assert 'Equipment' not in layers and {'Detail','Roof','Sign'} <= layers
    assert np.allclose(groups['Roof','Roof0'][:,:,2],h+.02,atol=.001)
    # Convert actual triangles back to coordinates along the 55.54 m wall.
    a,b = np.asarray(mesh['vertices'])[[9,8],:2]
    u = (b-a)/np.linalg.norm(b-a)
    def local(layer, mat):
        xyz = groups[layer,mat].reshape(-1,3).copy()
        xyz[:,:2] = (xyz[:,:2]-a) @ np.array([u,[-u[1],u[0]]]).T
        return xyz
    # The horizontal and vertical lettering are distinct. Check the return
    # on the lift shaft as well as the stair treads outside the main plate.
    sign = local('Sign','Frame')
    assert np.ptp(sign[sign[:,0]<-5,2]) > 7 and np.ptp(sign[sign[:,1]<0,0]) > 13
    steps = local('Detail','PearlWhite')
    steps = steps[(steps[:,0]<-3)&(steps[:,1]>3.9)&(steps[:,1]<8.7)]
    assert len(np.unique(steps[:,2].round(3))) >= 120, 'library stair flights'
    # Separate the broad circular skylight from the smaller raised dome.
    skylight = local('Detail','Wave')
    assert abs(np.ptp(skylight[:,0])-estimates['circularSkylightDiameter']) < .1
    assert skylight[:,2].min() > h
    dome = local('Detail','Frame')
    dome = dome[dome[:,2]>23.53]
    radius = estimates['observatoryDiameter']/2
    distances = np.linalg.norm(dome-[25.52,7.22,23.54],axis=1)
    assert len(dome)>100 and np.allclose(distances,radius,atol=.002), 'observatory dome'
    assert abs(dome[:,2].max()-23.54-radius)<.002


def verify_features(glb, info, meshes):
    schools = load(ROOT/'campus-review.json')
    shops = load(ROOT/'shop-review.json')
    library = load(ROOT/'library-review.json')
    street = load(ROOT/'street-review.json')
    total = 0
    for key in sorted(TARGETS):
        b = info['buildings'][key]
        extras = glb.nodes[key]['extras']
        spec = (schools | shops | library)[key]
        groups = {}
        for part in glb.parts[key]:
            layer = part['extras']['layer']
            for mat,tri in glb.triangles(part,b['groundM']-info['terrain']['datumM']):
                assert (layer,mat) not in groups, (key,layer,mat)
                groups[layer,mat] = tri
                total += len(tri)
        layers = {layer for layer,mat in groups}
        assert {'Facade','Foundation'} <= layers, key
        assert ('Sign' in layers) == bool(spec.get('sign')), key
        assert b.get('observed',{}).get('sign') == extras.get('observed_sign') == spec.get('sign'), key
        for (layer,mat),tri in groups.items():
            if layer=='Sign':
                assert tri[:,:,2].min()>0 and tri[:,:,2].max()<b['height'], (key,'sign above roof')
        if key==LIBRARY:
            assert not street[key]['apply'] and not extras.get('street_walls'), key
            check_library(layers,groups,extras,spec,meshes[key])
            continue
        assert 'Trim' in layers, key
        if key in SCHOOLS:
            assert 'Elevation' in layers and b['sideEvidence']['url']==spec['url']==extras['extra_view'], key
            assert b['sideEvidence']['scope']==spec['scope']==extras['extra_scope']=='visible'
            assert extras['extra_walls']>0
        else:
            assert street[key]['apply'] and extras['street_walls']>0
            for field in ('naver','kakao'):
                assert street[key][field]==extras['street_'+field], key
        if key=='B_12454':
            fins = groups['Elevation','Green']
            tall = fins[np.ptp(fins[:,:,2],axis=1)>b['height']*.85]
            # Count independent full-height fin spans along the south wall.
            centers = np.sort(tall[:,:,0].mean(axis=1))
            assert centers.size and (np.diff(centers)>.55).sum()+1==19, 'green fins'
        elif key=='B_11411':
            assert {('Facade','Clay'),('Facade','WhiteBrick'),('Elevation','Yellow'),
                    ('Elevation','Green'),('Facade','Pane3')} <= groups.keys(), key
        elif key=='B_11751':
            assert {('Facade','Violet'),('Facade','Lime'),('Facade','Ochre'),
                    ('Sign','Frame'),('Sign','Yellow'),('Sign','Lime')} <= groups.keys(), key
            assert groups['Sign','Frame'][:,:,2].min()>16
        elif key=='B_13673':
            glass = np.concatenate([groups['Trim',m] for m in ('Wave','Pane2')])
            assert len(glass)>=8*57*12 and np.ptp(glass[:,:,2])>11, 'AEHO glass blocks'
            assert {'Brick','WhiteBrick','Earth'} <= {m for l,m in groups if l=='Facade'}
        elif key=='B_3114':
            assert groups['Sign','PearlWhite'][:,:,2].min()>8
            assert groups['Sign','Crimson'][:,:,2].max()<3
            assert np.ptp(groups['Trim','Crimson'][:,:,2])>1.5
    print('Checked',len(TARGETS),'studies and',total,'detail triangles')


def verify_revisions(glb,info,meshes):
    """Inspect geometry independently of the roof zone metadata."""
    origins=np.array(info['origin'])
    grade=info['terrain']['datumM']
    logs=load(ROOT/'street-review.json')
    homes={k for k,v in logs.items() if (v.get('frontage') or {}).get('type')=='houseStudy'}
    assert len(homes)==10
    selected=homes|TARGETS|{'B_11551','B_11552','B_12091','B_11711','B_12092','B_11272','B_12412','B_11853'}
    assert len(selected)==24
    for key in sorted(selected):
        b=info['buildings'][key]
        ground=b['groundM']-grade
        node=glb.nodes[key]
        tri=np.concatenate([t for _,t in glb.triangles(node,ground)])
        x,y=np.subtract(b['centroid'],origins)
        z=tri[:,:,2]
        upper=tri[z.min(axis=1)>.001]
        projected=sh.polygons(upper[:,:,:2])
        nonzero=sh.area(projected)>1e-7
        surface=sh.union_all(projected[nonzero])
        vertices=np.asarray(meshes[key]['vertices'])
        upper_orig=[f for f in meshes[key]['faces'] if len(f)==3 and vertices[f,2].min()>0]
        original=sh.union_all(sh.polygons(vertices[upper_orig,:2]))
        assert original.symmetric_difference(surface).area<.06, (key,'perimeter')
        if key in homes:
            meta=node['extras']
            assert meta['street_walls']>0 and meta['street_observation']==logs[key]['noteText']
            assert meta['street_kakao']==logs[key]['kakao'] and meta['street_naver']==logs[key]['naver']
            continue
        if key not in ('B_11551','B_11552','B_12091'):continue
        floor=.4 if key=='B_12091' else 9.2
        low=sh.union_all(projected[nonzero & (np.abs(upper[:,:,2]-floor).max(axis=1)<.002)])
        high=sh.union_all(projected[nonzero & (np.abs(upper[:,:,2]-b['height']).max(axis=1)<.002)])
        assert high.intersection(low).area<.01 and high.union(low).symmetric_difference(surface).area<.01
        if key=='B_12091':
            court=sh.Polygon([(x+i,y+j) for i,j in ((-23,-2),(-17,-24),(2,-28),(8,4))])
            assert low.symmetric_difference(court).area<.01
            for part in glb.parts[key]:
                if part['extras']['layer']!='Roof':continue
                for _,t in glb.triangles(part,ground):
                    assert sh.union_all(sh.polygons(t[:,:,:2])).intersection(court).area<.01
        else:
            assert 500<low.area<1900 and high.area>3000,key
            for part in glb.parts[key]:
                if part['extras']['layer'] not in ('Facade','Trim','Glazing','Elevation'):continue
                for _,t in glb.triangles(part,ground):
                    # Test the low wing away from its join to the main tower.
                    xy=t[:,:,:2].mean(axis=1)
                    keep=t[:,:,2].max(axis=1)>floor+2
                    if keep.any():
                        assert not sh.contains_xy(low.buffer(-.5),*xy[keep].T).any(),(key,'high facade on terrace')
        print(key,'projected upper and lower levels',round(high.area,2),round(low.area,2),'m2')
    print('Verified',len(selected),'revised outlines and',len(homes),'residential/secondary elevations')


def gis_snapshot(directory):
    source = load(directory/'map.json')
    terrain = load(directory/'terrain.json')
    terrain['grid'] = np.asarray(terrain['grid'])
    del terrain['layers']
    meshes = {m['name']:m for m in load(directory/'meshes.json') if m['name'] in source['buildings']}
    return source, terrain, meshes


def compare_bodies(before, previous, info, current):
    """Both versions have already passed verify_city against their own GIS and terrain."""
    old, new = before['buildings'], info['buildings']
    assert old.keys() == new.keys() == previous.keys() == current.keys()
    changed = {k for k in new if old[k]['height'] != new[k]['height']}
    if changed:
        # A baseline can predate either or both complete title reviews.
        # Never admit a partial batch, a swapped primary key or an extra ID.
        permits = {'B_14272': '1000000000000007928926', 'B_14332': '1000000000000006860059'}
        candidates = {}
        if changed & HEIGHT_LINKS:
            review = load(ROOT/'height-review.json')
            assert review['applied'] is True and set(review['candidates']) == HEIGHT_LINKS
            candidates.update(review['candidates'])
        if changed & permits.keys():
            review = load(ROOT/'permit-review.json')
            assert review['applied'] is True and review['links'].keys() == permits.keys()
            candidates.update(review['links'])
        assert changed == candidates.keys(), ('unexpected height changes', changed ^ candidates.keys())
        with (ROOT/'source/register.csv').open(encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
        titles = {r['id']: r for r in rows}
        assert len(rows) == len(titles), 'duplicate register PK'
    for key, row in current.items():
        prior = previous[key]
        a, b = old[key], new[key]
        for field in ('centroid', 'area', 'address', 'unit', 'bdType'):
            assert a[field] == b[field], (key, 'changed GIS field', field)
        assert abs(row[-1]-prior[-1]) < .02, (key, 'area changed')
        if key not in changed:
            assert all(a[f] == b[f] for f in ('height','floors','register')), (key, 'title changed')
            assert np.allclose(row[:-1], prior[:-1], atol=.001, rtol=0), (key, 'moved since previous export')
            continue
        candidate = candidates[key]
        gis, title = candidate['gis'], candidate['register']
        assert a['height'] is None and a['register'] is None and abs(prior[4]) < .001, key
        assert b['centroid'] == gis['centroid'] and b['area'] == gis['footprintAreaM2'], key
        assert b['address'] == gis['address'], key
        # Preserve long primary keys as strings, including the 22-digit title.
        raw = titles[title['id']]
        if key in permits:
            # A footprint recorded before completion still reports one storey.
            city = candidate['city']['record']
            assert title['id'] == permits[key] and raw['unit'] == title['unit'], key
            assert a['floors'] == b['mapFloors'] == gis['mapFloors'] == 1, key
            assert type(b['floors']) is int and b['floors'] > b['mapFloors'], key
            assert b['approvalDate'] == city['approvedOn'], key
            assert city['permitDate'] <= city['startDate'] <= gis['noticeDate'] <= gis['updated'] < city['approvedOn'], key
            assert (raw['street'],int(raw['main']),int(raw['sub'])) == (gis['roadCode'],gis['main'],gis['sub']), key
            assert gis['buildingNo'].startswith(title['pnu']) and title['pnu'][11:] == raw['lot']+raw['lotSub'], key
        else:
            assert a['floors'] == (gis['aboveGroundRaw'] or None) and b['unit'] == gis['unit'], key
        assert b['register'] == title['id'] == raw['id'], key
        assert b['height'] == title['heightM'] == float(raw['height']) > 0, key
        assert b['floors'] == title['floors'] == int(raw['floors']) > 0, key
        assert abs(row[4]-b['height']) < .001, (key, 'new GLB height')
        # X and -Z are the horizontal axes in glTF. The grade now comes
        # from the highest perimeter sample, not the old flat plan's mean.
        assert np.allclose(row[0:3:2], prior[0:3:2], atol=.001, rtol=0), (key, 'moved in plan')
    return changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before',type=Path,help='Prior assets directory with map.json and Gwacheon.glb')
    parser.add_argument('--assets',type=Path,default=ROOT.parent/'assets')
    args = parser.parse_args()
    source,terrain,meshes = gis_snapshot(SRC)
    info = load(args.assets/'map.json')
    with scene(args.assets) as glb:
        current = verify_city(glb,info,source,terrain,meshes)
        print('Verified',len(current),'IDs, grades, positions, heights and projected areas')
        verify_features(glb,info,meshes)
        verify_revisions(glb,info,meshes)
    if args.before:
        saved = args.before/'generated'
        baseline = gis_snapshot(saved) if saved.is_dir() else (source,terrain,meshes)
        before = load(args.before/'map.json')
        with scene(args.before) as old:
            prev = verify_city(old,before,*baseline)
        changed = compare_bodies(before,prev,info,current)
        print('Compared',len(prev)-len(changed),'unchanged bodies and',len(changed),'verified title links')


if __name__=='__main__':
    main()
