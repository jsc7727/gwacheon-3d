"""Read-only checks for the ten 20261216-nagil/r2 street fronts, based on v28.

--preflight --revision r2 checks copies and v28 without approval.
--before OLD --assets NEW --ids B_... compares a selected, approved promotion.
B_12473 is held for a separate sign-carrier correction. No Blender operations.
"""
import argparse
import csv
import json
from pathlib import Path
import struct
import subprocess
import sys

import numpy as np
import shapely as sh

from contact_audit import Surface
from test_avenue_frontages import check_delta
from test_district_views import unchanged
from test_foothills_frontages import original_sha
from test_gail_frontages import archive, positions_match, raw_meshes, verify_copy
from test_height_links import plan
from test_local_frontages import guidance, wall_axis
from test_south import layer
from test_street_frontages import BLENDER, digest, obstacle_geometry, retained, shell
from test_studies import ROOT, compare_bodies, gis_snapshot, load, scene, verify_city
from walk import polygon

BATCH = '20261216-nagil'
BASE = BLENDER/'review-queue'/BATCH
V28, R1, R2 = BASE/'baseline', BASE/'r1', BASE/'r2'
ROOT_SHA = '5d8dd839b768855043f0d11c22aa053d1d8e38fc9c6180961bb328acf2ba17df'
R1_SHA = '63bc475c731e7303bbd8fead5c35edf0811aaef5303bd70a4ff8c482f5c27fbd'
R2_SHA = '6f5cd810afde33372f2aa667065d6dd954f7bc17b2309e5db24a29c285f496e9'
CHU, MAY, CU, PARK, WALL = 'B_13391','B_12254','B_12473','B_12096','B_5698'
GABLES = {CHU, MAY}
# Profile, exact r2 sign groups, lower bound on the count of fitted skirt points.
SITES = {
    'B_446': ('gail10_1', 'Navy', 550),
    WALL: ('gail12_house', '', 1180),
    PARK: ('street_shoprail3', 'Brass Crimson Earth Frame Yellow', 335),
    'B_12734': ('street_pilotrail3', 'Obsidian', 150),
    CHU: ('nagil_chuwonjae', '', 190),
    'B_14234': ('nagil_osuheon', '', 330),
    CU: ('nagil_mokha_shop_arch', 'Frame PearlWhite', 310),
    'B_13151': ('nagil_150_bevel', 'Frame', 290),
    MAY: ('may_two_gables', '', 230),
    'B_12057': ('lane161_white_brick', 'Alu Obsidian PearlWhite', 355),
}
KEEP = {CU+'_Sign_Frame',CU+'_Detail_Violet',PARK+'_Sign_Brass',
        PARK+'_Trim_Frame',PARK+'_Trim_Crimson',PARK+'_Trim_Brass'}
sys.path.insert(0, str(BLENDER))
from draft_queue import batches
from review_status import current


def baseline(before):
    assert digest(V28/'sha256.json') == ROOT_SHA, 'changed v28 manifest'
    hashes = load(V28/'sha256.json')
    for folder in {V28,before} - {None}:
        for file in ('map.json','Gwacheon.glb','walk.json','walk-grid.bin','stops.json',
                     'generated/terrain.json','generated/map.json','generated/meshes.json'):
            assert digest(folder/file) == hashes[file], (folder,file,'not the saved v28')
    assert digest(V28/'Gwacheon-Real.blend') == hashes['Gwacheon-Real.blend']
    return load(V28/'map.json'), hashes


def embedded_map():
    """Read only the saved 5.02 map text. No executable scene data are loaded."""
    result = []
    with subprocess.Popen(['zstd','-dqc',R2/'district.blend'],stdout=subprocess.PIPE) as proc:
        stream = proc.stdout
        assert stream.read(17) == b'BLENDER17-01v0502'
        active = False
        while header := stream.read(32):
            code,_,_,size,_ = struct.unpack('<4sIQQQ',header)
            data = stream.read(size)
            assert len(data)==size
            if code != b'DATA':
                active = code == b'TX\0\0' and data[40:160].split(b'\0',1)[0] == b'TXmap.json'
            elif active and data.startswith(b'{'):
                result.append(json.loads(data.rstrip(b'\0')))
        assert proc.wait() == 0
    info, = result
    return info


def evidence(k, row, title, doc, old):
    ref = doc['gis']
    assert all(row[f] == ref[f] for f in ('register','height','floors','groundM')), k
    assert title['id'] == row['register'] and float(title['height']) == row['height'], k
    assert int(title['floors']) == row['floors']
    road = {'412903195002':'가일로','412904860662':'과천대로6나길'}[title['street']]
    sub = int(title['sub'] or 0)
    assert row['address'] == f"{road} {int(title['main'])}" + (f'-{sub}' if sub else ''), k
    assert ref['pnu'] == '41290'+title['dong']+'1'+title['lot']+title['lotSub'], k
    for field, value in [('origin',[198450,534750]),('crs','EPSG:5186'),
                         ('centroid',row['centroid']),('areaM2',row['area']),('footprintM2',row['area'])]:
        assert ref.get(field,value) == value, (k,field)
    hashes = {}
    for key in ('sourceSHA256','sourceSha256','sha256'):
        hashes.update({Path(p).name:h for p,h in ref.get(key,{}).items()})
    if 'sources' in ref:
        hashes.update({s['url'].split('/')[-2]+'.zip':s['sha256'] for s in ref['sources']})
        hashes['register.csv'] = ref['registerExtractSHA256']
        assert ref['meshSha256']==digest(V28/'generated/meshes.json')
    for file in ('15146680.zip','15144894.zip','register.csv'):
        assert hashes[file] == original_sha(file), (k,file)
    assert doc['scope']=='visible' and doc['reviewQueue']['views']
    assert all(doc[f] for f in ('date','view','url','limits','note','roofPhoto','rearEvidence','otherViews')), k
    assert doc['obstacles'] == old['obstacles'] and len(doc['obstacles']) == int(k in (WALL,PARK)), k
    assert 'viewStart' not in doc
    assert doc['groundFit']['baseEmbedM'] == (.012 if k in ('B_446',WALL) else .022)
    if k in GABLES:
        views = doc['otherViews']
        assert any('map.naver.com' in url and date == '2026-04' for _,date,url in views), k
        assert any('map.kakao.com' in url and date == '2026-06' for _,date,url in views), k
        assert '추정' in doc['roofPhoto'] and not row.get('roofEvidence',{}).get('zones'), k


def records(previous, hashes, ids):
    assert digest(R1/'queue.json') == R1_SHA and digest(R2/'queue.json') == R2_SHA
    one, two = (load(f/'queue.json') for f in (R1,R2))
    assert digest(R1/'district.blend') == one['districtSHA256']
    for name,h in one['inputs'].items():
        path = Path(name)
        if path.parent.name=='generated':
            assert hashes['generated/'+path.name] == h, name
        elif path.suffix=='.blend':
            ref = V28/path.name if path.name=='Gwacheon.blend' else BASE.parent/'baselines'/h/path.name
            assert digest(ref) == h, name
        else:
            assert digest(R1/'sources'/path.name) == h, name
    for item in one['entries']:
        assert digest(R1/item['file']) == item['sha256'], item['id']
    assert two['inputs']['apps/blender/Gwacheon-Real.blend'] == hashes['Gwacheon-Real.blend']
    assert all(hashes['generated/'+Path(p).name]==h for p,h in two['inputs'].items()
               if Path(p).parent.name=='generated')
    spec = batches()[BATCH]
    assert set(spec['keep'])==KEEP and not spec['bankGrowth']
    assert spec['sources'][1][0]=='nagil_parkview_details'
    assert digest(BLENDER/'nagil_parkview.py') == one['inputs']['apps/blender/nagil_parkview.py']
    queue = {item['id']:item for item in current(BATCH,spec,verify=True)}
    assert list(queue)==list(SITES) and all(r['folder']==R2 for r in queue.values())
    for k in ids:
        assert k != CU, 'B_12473 r2 Elevation_Violet needs its own carrier-layer correction'
        assert queue[k]['status']=='approved', (k,'not approved for r2')
        decision = load(R2/'decisions'/(k+'.json'))
        assert decision['result']=='approved' and decision['renders'] and decision['manifestSHA256']==R2_SHA, k
    original_sha.cache_clear()
    with (ROOT/'source/register.csv').open(encoding='utf-8-sig') as f:
        titles = list(csv.DictReader(f))
    index = {r['id']:r for r in titles}
    assert len(index)==len(titles)
    saved = embedded_map()
    # As in review_buildings.py, bank vegetation belongs to the city alone.
    # This independent batch never supplies it. The actual exported map
    # must still equal v28 outside the selected buildings (check_delta).
    assert not spec['bankGrowth'] and 'bankGrowth' not in saved['publicRealm']
    saved['publicRealm']['bankGrowth'] = previous['publicRealm']['bankGrowth']
    assert {k:v for k,v in previous.items() if k!='buildings'} == {k:v for k,v in saved.items() if k!='buildings'}
    rows, docs = saved['buildings'], {}
    for module,stem,keys in spec['sources']:
        old,new = (load(f/'sources'/(stem+'-review.json')) for f in (R1,R2))
        assert new.keys()==old.keys()==set(keys)
        for k,doc in new.items():
            prev,row = previous['buildings'][k], rows[k]
            delta = {f for f in prev.keys() | row.keys() if prev.get(f)!=row.get(f)}
            assert delta == {'observed','architectureReview'}, (k,delta)
            assert queue[k]['source']==module and queue[k]['limits']==doc['limits']
            assert queue[k]['address']==row['address']
            evidence(k,prev,index[prev['register']],doc,old[k])
            arch = row['architectureReview']
            assert arch['districtStudy']=='2026-12-frontage' and arch['obstacles']==doc['obstacles']
            assert row['observed']['sign']==doc['sign'] and doc['note'] in row['observed']['note']
            docs[k]=doc
    return docs,rows


def profile(k, revision):
    # Station fractions across the original facade, not assumed uniform ridge widths.
    if k==CHU:
        return (5,4), [0.,.5,1.], [9.124,12.56,9.124], .019
    if revision==R1:
        return (14,10), [0.,.21,.42,.71,1.], [12.163,13.896,12.163,14.85,12.163], .021
    return (14,10), [0.,.293,.487,.676,1.], [10.894,12.681,11.358,14.85,12.073], .021


def slopes(k, revision, mesh, footprint, body, skin, title_h):
    edge, fractions, levels, lift = profile(k,revision)
    a,u,_,width = wall_axis(mesh,edge)
    def station(p):
        return ((p[...,:2]-a) @ u)/width
    def expected(t):
        # Both returns slightly exceed their projected front width. Continue
        # the edge slope through each return, including May's 62 cm notch.
        j = np.clip(np.searchsorted(fractions,t)-1,0,len(levels)-2)
        f,z = np.asarray(fractions),np.asarray(levels)
        return z[j]+(t-f[j])*(z[j+1]-z[j])/(f[j+1]-f[j])
    lower = np.unique(body[body[:,2]<.001,:2],axis=0)
    ground = np.array(mesh['vertices'])
    ground = ground[ground[:,2]<.001,:2]
    assert len(lower)==len(ground)==(7 if k==CHU else 8)
    assert np.linalg.norm(lower[:,None,:]-ground[None,:,:],axis=2).min(axis=0).max()<.0002, k
    top = np.unique(body[body[:,2]>.001],axis=0)
    assert np.allclose(top[:,2],expected(station(top)),rtol=0,atol=.00025), (k,'ridge profile')
    assert abs(top[:,2].max()-title_h)<.0002 and abs(body[:,2].min())<.0002
    projected = plan(skin)
    assert projected.symmetric_difference(footprint).area < .003, (k,'roof coverage')
    normals = np.cross(skin[:,1]-skin[:,0],skin[:,2]-skin[:,0])[:,2]
    assert len(skin)==(7 if k==CHU else 12) and (normals>0).all(), (k,'roof winding')
    t = station(skin)
    assert np.allclose(skin[:,:,2],np.minimum(title_h,expected(t)+lift),rtol=0,atol=.00025), k
    for fold in fractions[1:-1]:
        assert np.sum(abs(station(top)-fold)<.0001)==2, (k,fold)
        assert not ((t.min(axis=1)<fold-.0001)&(t.max(axis=1)>fold+.0001)).any(), (k,'crosses ridge')
    print(k, revision.name, 'estimated roof profile m', levels, 'projected difference m2',
          round(projected.symmetric_difference(footprint).area,6))


def archived_roofs(k, mesh, row, footprint, doc, center):
    for revision in (R1,R2):
        arrays = raw_meshes(revision,k)
        def geometry(name):
            p,idx = arrays[name]
            xyz = np.frombuffer(p,'<f4').reshape(-1,3).astype(float)
            xyz[:,:2] += center
            return xyz[np.frombuffer(idx,'<i4')]
        body = geometry(k)
        skin = geometry(k+'_Roof_Zinc').reshape(-1,3,3)
        slopes(k,revision,mesh,footprint,body,skin,row['height'])
    if k==MAY:
        data=doc['roofRevision']
        assert data['stationFractions']==profile(k,R2)[1] and data['heightsM']==profile(k,R2)[2]
    else:
        assert (doc['estimatesM']['eave'],doc['estimatesM']['ridge']) == (9.124,12.56)


def preserve(old, new, key):
    if key not in GABLES:
        retained(old,new,key)
    else:
        def layers(city):
            return {n['name'][len(key)+1:] for n in city.parts[key]
                    if n['extras']['layer'] in ('Roof','Equipment','RoofStudy','Aerial')}
        assert layers(old)=={'Roof_Roof2','Equipment_Concrete','Equipment_Frame','Equipment_Shade','Equipment_Steel'}
        assert layers(new)=={'Roof_Zinc'}
    for name in {key+'_Foundation_Stone'} | {n for n in KEEP if n.startswith(key+'_')}:
        a,b = old.nodes[name],new.nodes[name]
        assert a['extras']==b['extras'] and b['extras']['buildingId']==key
        for (mat,x),(other,y) in zip(old.triangles(a,0),new.triangles(b,0),strict=True):
            assert mat==other and np.array_equal(x,y), name


def sign_groups(k, points, doc, row, footprint):
    names = {n for n in points if n.startswith(k+'_Sign_')}
    assert names == {k+'_Sign_'+mat for mat in SITES[k][1].split()} and bool(names)==bool(doc['sign']), k
    for name in names:
        p=points[name]
        assert 0<p[:,2].min()<p[:,2].max()<row['height'], name
        assert sh.contains_xy(footprint.buffer(1.1),*p[:,:2].T).all(), name
    def band(mat,z):
        q=points[k+'_Sign_'+mat]
        assert np.count_nonzero(abs(q[:,2]-z)<.04)>8, (k,mat,z)
    if k==PARK:
        for text in ('갈현파크뷰','전자담배','과천전자담배','bhc CHICKEN'):
            assert text in doc['sign']
        for mat,height in [('Crimson',5.179),('Earth',3.652),('Frame',5.163),('Frame',5.760),
                           ('Yellow',5.918),('Yellow',5.182)]:
            band(mat,height)
        for j in range(4):
            band('Yellow',3.174-.529*j)
    if k=='B_12057':
        assert doc['sign']=='161 · d.YOFFI'
        a,b = np.array((86.224,-174.945)),np.array((95.432,-179.929))
        u = (b-a)/np.linalg.norm(b-a)
        q=points[k+'_Sign_Alu']
        for direction in (-1,1):
            hit = abs((q[:,:2]-a)@u-(9.511+.041*direction))<.01
            assert hit.sum()==len(q)//2 and np.ptp(q[hit,2])>.09, 'd.YOFFI projecting sign'
        band('PearlWhite',3.401)


def contact(k,points,row,doc,surface):
    low = np.unique(np.concatenate([v[v[:,2]<1.5] for n,v in points.items()
                    if n!=k and n.split('_')[2] in ('Detail','Trim','Glazing','Facade')]),axis=0)
    gaps = low[:,2]+row['groundM']-55-surface.heights(low[:,:2])
    hits = np.count_nonzero(abs(gaps+doc['groundFit']['baseEmbedM'])<.00035)
    assert np.isfinite(gaps).all() and gaps.min()>=-.040 and hits>=SITES[k][2], (k,hits,gaps.min())
    for ring in doc['obstacles']:
        shape = sh.Polygon(ring)
        assert shape.is_valid and sh.contains_xy(shape.buffer(.01),*low[:,:2].T).sum()>100, k
    print(k,'ground samples',hits,'sign groups',len(SITES[k][1].split()),'obstacles',len(doc['obstacles']))


def walking(assets,rows,footprints,before,archived):
    guidance(assets,rows,footprints,before)
    old = load(V28/'walk.json')
    west,south,east,north = old['bounds']
    prior = np.fromfile(V28/'walk-grid.bin',dtype='u1').reshape(north-south,east-west)
    changed = set()
    for k in footprints:
        for ring in archived[k]['architectureReview']['obstacles']:
            area = sh.set_precision(sh.Polygon(ring),.001).buffer(.94,quad_segs=4)
            x0,y0,x1,y1 = area.bounds
            j,i = np.mgrid[int(y0-south):int(y1-south)+1,int(x0-west):int(x1-west)+1]
            hit = sh.contains_xy(area,i+west+.5,j+south+.5) & (prior[j,i]!=0)
            assert hit.sum()==(17 if k==WALL else 0), k
            changed.update(zip(j[hit],i[hit]))
    if before:
        new = load(assets/'walk.json')
        assert old['starts']==new['starts'] and old['lanes']==new['lanes']
        assert load(V28/'stops.json')==load(assets/'stops.json')
        tail = old['riverWallCount']+1
        assert old['walls'][-tail:]==new['walls'][-tail:]
        now = np.fromfile(assets/'walk-grid.bin',dtype='u1').reshape(prior.shape)
        assert set(zip(*np.nonzero(now!=prior)))==changed, 'unrelated walking cost change'
    print('v28 projected closures',len(changed))


def verify(before, assets, ids):
    previous,hashes = baseline(before)
    docs,rows = records(previous,hashes,ids)
    info = load(assets/'map.json')
    if before:
        check_delta(previous,info,ids,rows)
    keys = ids or list(SITES)
    snapshot = gis_snapshot(V28/'generated')
    footprints = {k:polygon(snapshot[2][k]) for k in keys}
    with scene(assets) as glb:
        bodies = verify_city(glb,info,*snapshot)
        if before:
            with scene(V28) as old:
                prior = verify_city(old,previous,*snapshot)
                assert not compare_bodies(previous,prior,info,bodies)
                counts = unchanged(old,glb,set(keys))
                print('435 GIS bodies matched; unchanged nodes/triangles',counts)
                for k in keys:
                    preserve(old,glb,k)
        surface = Surface(glb)
        for k in keys:
            row = info['buildings'][k]
            center = np.subtract(row['centroid'],info['origin'])
            mesh,footprint = snapshot[2][k],footprints[k]
            points = archive(R2,k,center)
            shell(glb,k,row,mesh,footprint,False)
            if k in GABLES:
                archived_roofs(k,mesh,row,footprint,docs[k],center)
            if not before and k in GABLES:
                name=k+'_Foundation_Stone'
                positions_match(name,points[name],layer(glb,k,'Foundation',row['groundM']-55).reshape(-1,3))
            else:
                verify_copy(glb,k,row,points,bool(before))
            if not before:
                for name in KEEP:
                    if name.startswith(k+'_'):
                        xyz=np.concatenate([t.reshape(-1,3) for _,t in glb.triangles(glb.nodes[name],row['groundM']-55)])
                        positions_match(name,points[name],xyz)
                if k==CU:
                    assert k+'_Elevation_Violet' in points and not rows[k].get('sideEvidence')
                    print(k,'HOLD: Elevation_Violet requires separate carrier-layer review')
            else:
                extra=glb.nodes[k]['extras']
                assert extra['profile']==SITES[k][0] and extra['front_grade_estimate'] and extra['roof_approximate'], k
                assert extra['design_reference']==docs[k]['url'] and extra['observation_limits']==docs[k]['limits'], k
                assert extra.get('observed_sign','')==docs[k]['sign'], k
                grade=row['groundM']-55
                if k in GABLES:
                    body=np.concatenate([t.reshape(-1,3) for _,t in glb.triangles(glb.nodes[k],grade)])
                    slopes(k,R2,mesh,footprint,body,layer(glb,k,'Roof',grade),row['height'])
                obstacle_geometry(glb,k,row,docs[k])
                points={n['name']:np.unique(np.concatenate([t.reshape(-1,3)
                        for _,t in glb.triangles(n,grade)]),axis=0) for n in glb.parts[k]}
            sign_groups(k,points,docs[k],row,footprint)
            contact(k,points,row,docs[k],surface)
    walking(assets,info['buildings'],footprints,before,rows)
    print('Verified approved r2 subset' if before else 'Preflight only, no import or approval',*keys)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preflight',action='store_true')
    mode.add_argument('--before',type=Path)
    parser.add_argument('--revision',choices=('r2',),default='r2')
    parser.add_argument('--assets',type=Path)
    parser.add_argument('--ids',nargs='+',choices=SITES)
    args=parser.parse_args()
    if not __debug__:
        parser.error('Run without -O. Checks use assertions.')
    if args.preflight and (args.assets or args.ids):
        parser.error('Preflight always checks v28 and all 10 archived assemblies.')
    if args.before and (not args.assets or not args.ids or len(args.ids)!=len(set(args.ids))):
        parser.error('Select --assets and unique --ids for an import.')
    verify(args.before,args.assets or V28,args.ids or [])
