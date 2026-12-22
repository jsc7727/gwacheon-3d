"""Check the exported 21 facade studies against the source GIS and register.

uv run --locked test_facade_round.py [--before /tmp/gc11/before]
An optional baseline includes generated/, Gwacheon.glb and map.json.
The tests verify provenance and physical consistency, not visual fidelity.
"""
import argparse
import csv
import io
from pathlib import Path
import zipfile

import numpy as np
import shapefile
import shapely as sh

from test_district_views import GROUPS as EARLIER_GROUPS, unchanged
from test_height_links import plan
from test_studies import ROOT, SRC, compare_bodies, gis_snapshot, load, scene, verify_city


PERMITS = {'B_14272': ('1000000000000007928926',4,18.032,'20261027'),
           'B_14332': ('1000000000000006860059',3,11.1,'20251226')}
GROUPS = {
    'pentaone': range(12392,12398),
    'penta-view': range(12398,12402),
    'bellarte': range(11452,11457),
    'research-offices': (12971,14011),
    'xiella': (14351,),
    'idaegam': (3074,),
    'nagil': (14272,14332),
}
PROFILES = {'B_12971':'huons','B_14011':'platform','B_14272':'nagil163','B_14332':'nagil135'}
EPS = .002


def reviews():
    result = {}
    for group,numbers in GROUPS.items():
        rows = load(ROOT/(group+'-review.json'))
        assert rows.keys()=={f'B_{n}' for n in numbers}, (group,'review IDs')
        for key,spec in rows.items():
            assert key not in result and spec['scope'] in ('visible','complex'), key
            assert all(spec[k] for k in ('date','view','note','limits','otherViews')), key
            assert spec['url'].startswith('https://') and isinstance(spec['sign'],str), key
            for title,date,url in spec['otherViews']:
                assert title and date and url.startswith('https://'), (key,'review links')
            result[key] = (group,spec)
    assert len(result)==21
    return result


def permits(info):
    """Read the map's DBF and primary register CSV independently of the GLB."""
    review = load(ROOT/'permit-review.json')
    assert review['applied'] and review['links'].keys()==PERMITS.keys()
    with (ROOT/'source/register.csv').open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    with zipfile.ZipFile(ROOT/'source/15146680.zip') as archive:
        name, = (n for n in archive.namelist() if n.upper().endswith('TL_SPBD_BULD.DBF'))
        dbf = io.BytesIO(archive.read(name))
    found = set()
    with shapefile.Reader(dbf=dbf,encoding='cp949',encodingErrors='replace') as reader:
        for item in reader.iterRecords():
            key = f'B_{item.BUL_MAN_NO}'
            if key not in PERMITS:
                continue
            assert key not in found
            found.add(key)
            link = review['links'][key]
            gis,title,city = link['gis'],link['register'],link['city']['record']
            b = info['buildings'][key]
            pk,floors,height,date = PERMITS[key]
            road = (item.SIG_CD+item.RN_CD,item.BULD_MNNM,item.BULD_SLNO)
            assert road==(gis['roadCode'],gis['main'],gis['sub']), key
            pnu = f'{item.SIG_CD}{item.EMD_CD}{item.LI_CD}{int(item.MNTN_YN)+1}{item.LNBR_MNNM:04d}{item.LNBR_SLNO:04d}'
            assert pnu==title['pnu'] and gis['buildingNo']==item.BD_MGT_SN, key
            assert gis['address']==b['address'] and gis['centroid']==b['centroid'], key
            assert gis['footprintAreaM2']==b['area'] and gis['insideParcelPct']==100, key
            assert item.GRO_FLO_CO==b['mapFloors']==gis['mapFloors']==1, key
            assert item.NTFC_DE==gis['noticeDate'] and item.OPERT_DE[:8]==gis['updated'], key
            assert city['permitDate']<=city['startDate']<=gis['noticeDate']<=gis['updated']<date, key
            assert city['work']=='신축' and city['approvedOn']==b['approvalDate']==date, key
            for doc,code,month in [('permit','A',city['permitDate'][:6]),('approval','C',date[:6])]:
                evidence = link['city']['evidence'][doc]
                assert (evidence['archGubun'],evidence['ARCH_PMS_DAY'])==(code,month), key
                assert len(bytes.fromhex(evidence['sha256']))==32 and evidence['row']>1, key
            raw, = (r for r in rows if r['id']==pk)
            assert (raw['street'],int(raw['main']),int(raw['sub']))==road, key
            assert raw['dong']+raw['lot']+raw['lotSub']==pnu[5:10]+pnu[11:], key
            assert pk==b['register']==title['id'] and raw['unit']==title['unit'], key
            assert int(raw['floors'])==floors==b['floors']==title['floors'], key
            assert float(raw['height'])==height==b['height']==title['heightM'], key
            assert float(raw['area'])==title['lotAreaM2']==city['lotAreaM2'], key
            assert city['buildingAreaM2']==title['buildingAreaM2'], key
    assert found==PERMITS.keys()


def evidence(key,group,spec,b,extras):
    doc,obs = b['architectureReview'],b['observed']
    assert doc['districtStudy']=='2026-12-office', key
    for field in ('view','scope','date','url','limits','planFloors','planUnit','estimatesM','displayName'):
        if field in spec:
            assert doc[field]==spec[field], (key,field)
    assert spec['note'] in obs['note'] and all(v in obs['otherViews'] for v in spec['otherViews']), key
    assert spec['sign']==obs['sign']==extras['observed_sign'], (key,'lettering evidence')
    assert extras['design_reference']==spec['url'] and extras['observation_limits']==spec['limits'], key
    assert extras['profile']==PROFILES.get(key,group.replace('-','_')), (key,extras['profile'])
    if key in PERMITS:
        for prop in ('mapFloors','approvalDate'):
            if prop in extras:
                assert extras[prop]==b[prop], (key,prop)
    if group=='pentaone':
        assert extras['planUnit']==spec['planUnit']==b['unit'], key
        assert extras['planFloors']==spec['planFloors']==b['floors']==15, key
        assert extras['reviewed_front'], key
    if group=='penta-view':
        assert b['unit']==f"SK VIEW {int(key[2:])-12398+101}동" and b['height']==56.6, key
        assert spec['scope']==('visible' if key in ('B_12398','B_12401') else 'complex'), key
        assert spec['sign']==('SK VIEW' if key=='B_12398' else ''), key
    if group=='bellarte':
        stacks = spec['stackFloors']
        assert extras['residential_stacks']==len(stacks), key
        assert extras['residential_units']==sum(last-first+1 for first,last in stacks), key
        assert max(last for _,last in stacks)==b['floors'], key
        pitch = spec['estimatesM']['storeyPitch']
        levels = sorted({round(b['height']-(b['floors']-last)*pitch,3) for _,last in stacks})
        assert levels[:-1]==spec['estimatesM'].get('lowerRoofs',[]), key
        if len(levels)>1:
            assert np.allclose(extras['stack_roof_levels_m'],levels,atol=EPS,rtol=0), key


def levels(key,spec,h):
    values = spec.get('estimatesM',{})
    if key in PERMITS:
        return [h-.234,h]
    if key=='B_3074':
        # The portico's raised lip is bare and the centre has a recessed cap.
        return [values['wing'],h-.145,h]
    if key=='B_14351':
        return [values['fourthFloorGarden'],h]
    return [*values.get('lowerRoofs',[]),h]


def surfaces(glb,key,mesh,ground,heights):
    """Check actual floor plates at each level, including the original footprint."""
    v = np.asarray(mesh['vertices'])
    bottom = [f for f in mesh['faces'] if len(f)==3 and v[f,2].max()<EPS]
    outline = plan(v[bottom])
    body = np.concatenate([t for _,t in glb.triangles(glb.nodes[key],ground)])
    z = body[:,:,2]
    assert plan(body[z.max(axis=1)<EPS]).symmetric_difference(outline).area<.04, (key,'ground plan')
    upper = body[z.min(axis=1)>EPS]
    assert plan(upper).symmetric_difference(outline).area<.04, (key,'upper projection')
    shelves = {}
    for h in heights:
        strips = upper[np.abs(upper[:,:,2]-h).max(axis=1)<EPS]
        assert len(strips), (key,'missing bearing roof',h)
        shelves[h] = plan(strips)
    assert sh.union_all(list(shelves.values())).symmetric_difference(outline).area<.04, (key,'roof levels')
    return outline,shelves


def check_roofs(key,parts,shelves):
    faces = parts['Roof'].copy()
    if key in PERMITS:
        # Corner mitres cap the outer metal trim at the register height.
        # They do not cover the recessed waterproofing plane.
        high = max(shelves)
        flashing = faces.pop('Alu')
        assert np.abs(flashing[:,:,2]-high).max()<EPS, key
        edge = sh.union_all(list(shelves.values())).boundary
        assert sh.contains_xy(edge.buffer(.36),flashing[:,:,0],flashing[:,:,1]).all(), key
    finish = np.concatenate(list(faces.values()))
    covered = np.zeros(len(finish),dtype=bool)
    for h,slab in shelves.items():
        if (key=='B_3074' or key in PERMITS) and h==max(shelves):
            continue
        offset = finish[:,:,2]-h
        mask = (offset.min(axis=1)>0)&(offset.max(axis=1)<.07)
        assert mask.any(), (key,'missing finish',h)
        surface = plan(finish[mask])
        assert surface.difference(slab.buffer(.002)).area<.04, (key,'detached roof',h)
        if len(shelves)>1:
            assert slab.symmetric_difference(surface).area<.04, (key,'unfinished tier',h)
        else:
            # Standard roof overlays are inset from the outer wall.
            assert surface.area>.75*slab.area, (key,'short roof',h)
        covered |= mask
    assert covered.all(), (key,'wrong roof level')
    for material,tris in parts.get('RoofStudy',{}).items():
        # Require each entire equipment triangle to rest above one shelf.
        fits = np.zeros(len(tris),dtype=bool)
        for h,slab in shelves.items():
            support = slab.buffer(.005)
            sh.prepare(support)
            z = tris[:,:,2]
            fits |= ((z.min(axis=1)>=h-EPS)&(z.max(axis=1)<h+4.1)&
                     sh.contains_xy(support,tris[:,:,0],tris[:,:,1]).all(axis=1))
        assert fits.all(), (key,material,'unsupported roof equipment',int((~fits).sum()))


def check_parts(glb,key,group,spec,b,mesh):
    ground = b['groundM']-55
    heights = levels(key,spec,b['height'])
    outline,shelves = surfaces(glb,key,mesh,ground,heights)
    parts = {}
    for node in glb.parts[key]:
        layer = node['extras']['layer']
        for mat,tris in glb.triangles(node,ground):
            bucket = parts.setdefault(layer,{})
            assert mat not in bucket, (key,layer,mat)
            bucket[mat] = tris
    assert {'Foundation','Facade','Trim','Roof'}<=parts.keys(), (key,parts.keys())
    assert not {'Entry','Equipment'}&parts.keys(), (key,'generic hardware')
    if group in ('bellarte','pentaone','penta-view','xiella','idaegam','nagil'):
        assert 'Detail' in parts, (key,'missing details')
    if group in ('research-offices','penta-view','idaegam','nagil'):
        assert 'Glazing' in parts, (key,'missing glazing')
    assert ('RoofStudy' in parts)==(b.get('roofEvidence',{}).get('status')=='observed'), key
    check_roofs(key,parts,shelves)
    # The full plinth must stay on the original edges, including concavities.
    skirt = np.concatenate(list(parts['Foundation'].values()))
    edges = np.stack([skirt,np.roll(skirt,-1,axis=1)],axis=2).reshape(-1,2,3)
    rim = sh.union_all(sh.linestrings(edges[edges[:,:,2].min(axis=1)>0,:,:2]))
    assert abs(rim.length-outline.length)<.04 and skirt[:,:,2].min()<0, key
    assert sh.hausdorff_distance(rim,outline.boundary)<.004, (key,'foundation')
    assert ('Sign' in parts)==bool(spec['sign']), (key,'sign presence')
    if spec['sign']:
        signs = np.concatenate(list(parts['Sign'].values())).reshape(-1,3)
        z = signs[:,2]
        assert 0<z.min()<z.max()<b['height'], (key,'sign height')
        assert sh.contains_xy(outline.buffer(4),*signs[:,:2].T).all(), (key,'detached sign')
        if key=='B_14351':
            assert {'Frame','Blue','Brass','Green','Yellow','Obsidian'}<=parts['Sign'].keys()
            assert z.min()<3 and z.max()>14, key
        if key in ('B_12396','B_12398','B_12971','B_14011'):
            assert z.min()>b['height']-5, (key,'high sign')
        if key in ('B_12392','B_3074'):
            assert z.max()<5, (key,'low sign')
    return heights,sum(len(t) for mats in parts.values() for t in mats.values())


def compare_sources(previous,current):
    source,terrain,meshes = previous
    updated,field,shapes = current
    assert np.array_equal(terrain['grid'],field['grid']), 'terrain grid changed'
    assert (terrain['origin'],terrain['step'])==(field['origin'],field['step'])
    assert source.keys()==updated.keys() and meshes.keys()==shapes.keys()
    assert all(updated[k]==v for k,v in source.items() if k!='buildings')
    for a,b in ((source['buildings'],updated['buildings']),(meshes,shapes)):
        changed = {k for k in a if a[k]!=b[k]}
        assert changed==PERMITS.keys(), ('unexpected GIS changes',changed^PERMITS.keys())
    for key in PERMITS:
        old,new = meshes[key],shapes[key]
        xy = sorted(tuple(v[:2]) for v in old['vertices'])
        assert all(v[2]==0 for v in old['vertices']), key
        for h in (0,PERMITS[key][2]):
            assert xy==sorted(tuple(v[:2]) for v in new['vertices'] if v[2]==h), (key,h)
        assert len(new['vertices'])==2*len(xy), key


def compare_assets(before,info,records,current,glb,results):
    previous = gis_snapshot(before/'generated')
    compare_sources(previous,current)
    prior = load(before/'map.json')
    # v11 also labels the earlier 19 reviews for report filtering. Permit
    # only that label on those records. Their GLB nodes remain in unchanged().
    for numbers in EARLIER_GROUPS.values():
        for n in numbers:
            prior['buildings'][f'B_{n}']['architectureReview']['districtStudy']='2026-12-district'
    changed = {k for k,b in prior['buildings'].items() if b!=info['buildings'][k]}
    assert changed==records.keys(), ('unexpected review changes',changed^records.keys())
    with scene(before) as old:
        prior_results = verify_city(old,prior,*previous)
        assert compare_bodies(prior,prior_results,info,results)==PERMITS.keys()
        count,tris = unchanged(old,glb,records)
        for key in PERMITS:
            assert not old.parts.get(key) and glb.parts[key], key
            # A promoted building now samples the perimeter, not the footprint
            # mean. Compare the plans after subtracting each version's grade.
            def body(g,meta):
                grade = meta['buildings'][key]['groundM']-55
                return np.concatenate([t for _,t in g.triangles(g.nodes[key],grade)])
            original,new = body(old,prior),body(glb,info)
            assert np.abs(original[:,:,2]).max()<EPS, key
            base = new[new[:,:,2].max(axis=1)<EPS]
            assert plan(base).symmetric_difference(plan(original)).area<.04, (key,'moved from map footprint')
    print('Unchanged outside 21 studies:',count,'nodes,',tris,'triangles')


def verify(assets,before=None):
    records = reviews()
    info = load(assets/'map.json')
    current = gis_snapshot(SRC)
    permits(info)
    with scene(assets) as glb:
        results = verify_city(glb,info,*current)
        print('Verified',len(results),'city bodies, two approved titles and their original map floors')
        if before:
            compare_assets(before,info,records,current,glb,results)
        units = signs = total = 0
        for key,(group,spec) in records.items():
            b,extras = info['buildings'][key],glb.nodes[key]['extras']
            evidence(key,group,spec,b,extras)
            heights,count = check_parts(glb,key,group,spec,b,current[2][key])
            if group=='bellarte':
                units += extras['residential_units']
            signs += bool(spec['sign'])
            total += count
            print(key,extras['profile'],heights,count,'detail triangles')
        assert units==504, ('Bellarte units',units)
        print('Verified',len(records),'facades,',signs,'signed buildings,',total,'detail triangles')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before',type=Path,help='Original v10 assets and generated/ GIS snapshot')
    parser.add_argument('--assets',type=Path,default=ROOT.parent/'assets')
    args = parser.parse_args()
    verify(args.assets,args.before)
