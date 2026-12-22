"""Read-only checks for a partial 20261216-neighbourhood map import.

Run with python -B test_neighbourhood_frontages.py --preflight [--assets DIR]
or --before OLD --assets NEW [--ids B_13173 ...]. OLD and NEW each contain
map.json, Gwacheon.glb, walk.json, stops.json and walk-grid.bin. If present,
OLD/generated/{map,terrain,meshes}.json must match the archived GIS inputs.
Without --ids, compare precisely the changed, approved building records.
These tests compare exports and never record or grant visual approval.
"""
import argparse
from pathlib import Path
import sys

import numpy as np
import shapely as sh

from contact_audit import Surface
from test_district_views import unchanged
from test_height_links import plan
from test_south import layer
from test_street_frontages import BLENDER, digest, obstacle_geometry, retained, shell, walk_checks
from test_studies import ROOT, SRC, compare_bodies, gis_snapshot, load, scene, verify_city
from walk import polygon

BATCH = '20261216-neighbourhood'
CAFE = 'B_13291'
# Title height, floors, GLB profile, authorised lettering. Some fronts keep
# their original profile and set a separate grade or wall-run attribute.
EXPECTED = {
    'B_13173': (18.19, 4, 'lane6r_3', ''),
    'B_13851': (16.85, 4, 'lane6r_23', ''),
    'B_10191': (10.35, 3, 'gail_northwest_brick', 'ITEMSHOP'),
    'B_3844': (9.71, 3, 'gail_west_stone', '14'),
    'B_11931': (13.72, 3, 'chanumul_intree', 'INTREE · 24-6'),
    'B_7564': (12.48, 3, 'chanumul_showroom', 'DUNN-EDWARDS PAINTS'),
    CAFE: (16.01, 4, 'street_shoppink3', 'CAFE DONGNAE · TAKE OUT · coffee'),
    'B_13511': (17.29, 4, 'street_shop3', ''),
    'B_14131': (17.68, 4, 'street_shoprail3', ''),
    'B_13052': (15.97, 4, 'street_shoptall3', 'MAXCIO Wear House'),
    'B_13172': (18.19, 4, 'street_shop3', ''),
    'B_11937': (16., 4, 'street_shop3', 'emart24 · 과천사랑부동산 · 175'),
}
# Letter geometry, independently of the recorded text. MAXCIO needs two
# different lines, and the showroom has two superposed colours.
SIGNS = {
    'B_10191': [('Frame', 2.92, 3.41)],
    'B_3844': [('Frame', 1.17, 1.36)],
    'B_11931': [('Obsidian', 1.76, 2.03), ('Frame', 1.35, 1.53)],
    'B_7564': [('Frame', 3.02, 3.54), ('Ochre', 3.02, 3.54)],
    CAFE: [('PearlWhite', 3.23, 3.71), ('Frame', 2.44, 2.79), ('Ivory', 2.54, 2.86)],
    'B_13052': [('Obsidian', 3.03, 3.18), ('Obsidian', 3.20, 3.42)],
    'B_11937': [('Obsidian', 2.86, 3.29), ('Obsidian', 3.47, 3.89), ('Frame', 1.36, 1.54)],
}
# Per-front material checks and the layer/material of the grade-following
# skirt. The Fontes glazing starts upstairs, so its ground strip is opaque.
FINISH = {
    'B_13173': ('Facade', 'Building', 500, 'Facade', 'Pane3'),
    'B_13851': ('Trim', 'PearlWhite', 100, 'Facade', 'Graphite'),
    'B_10191': ('Detail', 'Ivory', 8000, 'Glazing', 'Pane3'),
    'B_3844': ('Detail', 'Bark', 120, 'Glazing', 'Pane3'),
    'B_11931': ('Facade', 'Stone', 6000, 'Facade', 'Smoked'),
    'B_7564': ('Facade', 'Brick', 600, 'Facade', 'Pane3'),
    CAFE: ('Facade', 'Sand', 600, 'Glazing', 'Smoked'),
    'B_13511': ('Facade', 'Concrete', 600, 'Glazing', 'Smoked'),
    'B_14131': ('Glazing', 'Teal', 16, 'Glazing', 'Smoked'),
    'B_13052': ('Facade', 'Concrete', 300, 'Glazing', 'Smoked'),
    'B_13172': ('Facade', 'Stone', 5000, 'Glazing', 'Pane1'),
    'B_11937': ('Facade', 'Concrete', 5000, 'Glazing', 'Pane1'),
}


def records(buildings, before):
    sys.path.insert(0, str(BLENDER))
    from review_status import current
    batch = load(BLENDER/'review-queue/batches.json')[BATCH]
    assert not batch['keep'] and not batch['bankGrowth'], 'changed batch scope'
    queue = {row['id']: row for row in current(BATCH, batch)}
    assert queue.keys() == EXPECTED.keys() == FINISH.keys()
    folder = queue[CAFE]['folder']
    inputs = load(folder/'queue.json')['inputs']
    for name in ('map.json', 'meshes.json', 'terrain.json'):
        expected = inputs['packages/gis/generated/'+name]
        assert digest(SRC/name) == expected, ('changed GIS input', name)
        if before and (before/'generated').exists():
            assert digest(before/'generated'/name) == expected, ('prior GIS input', name)
    specs = {}
    for module, source, keys in batch['sources']:
        for path in (BLENDER/(module+'.py'), ROOT/(source+'-review.json')):
            sha = inputs[path.relative_to(ROOT.parents[1]).as_posix()]
            assert digest(folder/'sources'/path.name) == digest(path) == sha, path.name
        docs = load(folder/'sources'/(source+'-review.json'))
        assert docs.keys() == set(keys) and not docs.keys() & specs.keys(), source
        assert all(queue[k]['source'] == module for k in keys), source
        specs.update(docs)
    for key, (height, floors, _, sign) in EXPECTED.items():
        spec, b = specs[key], buildings[key]
        assert (b['height'], b['floors']) == (height, floors), key
        assert not b.get('roofEvidence', {}).get('zones'), key
        assert spec['scope'] == 'visible' and spec['sign'] == sign, key
        assert all(spec[f] for f in ('note','view','date','url','limits','groundFit','estimatesM','otherViews')), key
        obstacles = [sh.Polygon(r) for r in spec.get('obstacles', ())]
        assert len(obstacles) == (1 if key in ('B_10191','B_3844') else 0), key
        assert all(p.is_valid and p.area > 0 for p in obstacles), key
    return queue, specs


def selected(before, after, requested, queue):
    assert before.keys() == after.keys()
    for field in before.keys()-{'buildings'}:
        assert before[field] == after[field], ('unrelated map change', field)
    a, b = before['buildings'], after['buildings']
    assert a.keys() == b.keys() and len(a) == 435, 'district ID set'
    changed = {k for k in a if a[k] != b[k]}
    assert changed, 'no imported buildings'
    assert changed <= EXPECTED.keys(), ('unrelated changes', changed-EXPECTED.keys())
    if requested:
        assert changed == set(requested), ('selection mismatch', changed ^ set(requested))
    for key in changed:
        entry = queue[key]
        assert entry['status'] == 'approved', (key,'not approved')
        folder = entry['folder']
        decision = load(folder/'decisions'/f'{key}.json')
        for image, sha in decision['renders'].items():
            path = (folder/image).resolve()
            assert path.is_relative_to((folder/'renders'/key).resolve()), (key, 'render path')
            assert digest(path) == sha, (key, 'render changed', image)
        for field in (a[key].keys() | b[key].keys())-{'architectureReview','observed'}:
            assert field in a[key] and a[key][field] == b[key][field], (key, field)
    return sorted(changed)


def provenance(glb, key, row, spec):
    arch, obs, extra = row['architectureReview'], row['observed'], glb.nodes[key]['extras']
    assert arch['districtStudy'] == '2026-12-frontage' and extra['profile'] == EXPECTED[key][2], key
    for field in ('scope','url','date','view','limits','groundFit','estimatesM','obstacles',
                  'rearEvidence','roofPhoto','displayName','viewStart'):
        assert arch.get(field) == spec.get(field), (key,field)
    assert extra['design_reference'] == spec['url'] and extra['observation_limits'] == spec['limits'], key
    assert extra['roof_approximate'] and extra.get('displayName') == arch.get('displayName'), key
    assert spec['note'] in obs['note'] and all(v in obs['otherViews'] for v in spec['otherViews']), key
    assert obs['sign'] == spec['sign'] == extra.get('observed_sign',''), key
    if key in ('B_13172','B_11937'):
        assert extra['street_front_grade_estimated'], key
        assert extra['frontage_wall_runs'] == (1 if key=='B_13172' else 2), key
    elif key in ('B_10191','B_3844',CAFE,'B_13511','B_14131','B_13052'):
        assert extra['front_grade_estimate'], key
    if key in ('B_14131','B_13052'):
        assert extra['lane7d_front'] == 'south', key


def signs(glb, key, row, footprint):
    names = {n['name'] for n in glb.parts[key] if n['extras']['layer']=='Sign'}
    bands = SIGNS.get(key, ())
    expected = {key+'_Sign_'+mat for mat,_,_ in bands}
    assert names == expected, (key,'missing or unexpected lettering',names ^ expected)
    if not names:
        return
    grade = row['groundM']-55
    for mat, lo, hi in bands:
        tris = layer(glb,key,'Sign',grade,{mat})
        z = tris[:,:,2]
        band = tris[((z >= lo) & (z <= hi)).all(axis=1)]
        assert len(band) >= 4, (key,'missing sign band',mat,lo,hi)
        assert np.ptp(band[:,:,2]) > .035, (key,'zero-height letters',mat)
    points = layer(glb,key,'Sign',grade).reshape(-1,3)
    assert 0 < points[:,2].min() < points[:,2].max() < row['height'], key
    assert sh.contains_xy(footprint.buffer(2.5), *points[:,:2].T).all(), (key,'detached sign')


def contact(glb, key, row, spec, surface):
    name, material, minimum, foot_layer, foot_mat = FINISH[key]
    grade = row['groundM']-55
    finish = layer(glb,key,name,grade,{material})
    assert len(finish) >= minimum, (key,material,'sparse finish',len(finish))
    fit = spec['groundFit']
    t = layer(glb,key,foot_layer,0,{foot_mat})
    edges = np.stack((t,np.roll(t,-1,axis=1)),axis=2).reshape(-1,2,3)
    length = np.linalg.norm(edges[:,0,:2]-edges[:,1,:2],axis=1)
    foot = edges[(length > .01) & (length <= fit['sampleMaxSpacingM']+.001)
                 & (edges[:,:,2].max(axis=1) < grade+.035)]
    assert len(foot) >= 4, (key,'missing terrain strips')
    xyz = np.linspace(foot[:,0],foot[:,1],9)
    ground = surface.heights(xyz[:,:,:2].reshape(-1,2)).reshape(xyz.shape[:2])
    if fit['baseEmbedM'] in (.012,.019):
        ground = np.minimum(ground,grade)
    gap = xyz[:,:,2]-ground
    assert np.isfinite(gap).all() and gap.max() < .01, (key,'floating edge',gap.max())
    assert np.max(np.abs(gap[[0,-1]]+fit['baseEmbedM'])) < .004, (key,'base inset')
    # Two short chords of the opaque wall at 6ra-gil 23 cross an 88 mm
    # Ground / Garden_Plaza step. Do not extend that exception to other sills.
    deep = xyz[gap < -.05]
    if len(deep):
        assert key == 'B_13851' and gap.min() > -.105, (key,'buried edge',gap.min())
        assert np.linalg.norm(deep[:,:2]-[118.416,-211.588],axis=1).max() < .15, key
    print(f'{key}: {len(foot)} lower edges, gap {gap.min()*1000:.1f} to {gap.max()*1000:.1f} mm')


def cafe_roof(old, new, row, mesh, footprint):
    # Only the cafe replaces an existing flat roof. Independent constraints
    # come from the archived section dimensions and the municipal frontage.
    a,b = np.asarray(mesh['vertices'])[[19,18],:2]
    along = (b-a)/np.linalg.norm(b-a)
    normal = np.array([-along[1],along[0]])
    ridge, back, eave, deck, peak = 3.74, 7.13, 14.27, 11.13, 16.01
    grade = row['groundM']-55
    names = {p['name'] for p in new.parts[CAFE] if p['extras']['layer']=='Roof'}
    assert names == {CAFE+'_Roof_Roof2', CAFE+'_Roof_Paving'}, names
    body = np.concatenate([t for _,t in new.triangles(new.nodes[CAFE],grade)])
    cap = body[body[:,:,2].min(axis=1) > .001]
    tiles = layer(new,CAFE,'Roof',grade)
    for tris, lift in ((cap,0), (tiles,.019)):
        assert plan(tris).symmetric_difference(footprint).area < .04, 'cafe roof outline'
        station = (tris[:,:,:2]-a) @ normal
        z = tris[:,:,2]-lift
        expected = np.interp(station, [0,ridge,back], [eave,peak,deck])
        assert np.allclose(z, expected, rtol=0, atol=.001), 'cafe roof section'
        top = np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])[:,2]
        # Vertical gable triangles can have three upper vertices.
        projected = station[np.abs(top)>.001]
        assert len(projected) and top.min() > -.001, 'cafe roof winding'
        for fold in (ridge,back):
            assert np.any(np.abs(projected-fold)<.001), ('missing roof fold',fold)
            assert not ((projected.min(axis=1)<fold-.002) &
                        (projected.max(axis=1)>fold+.002)).any(), ('roof spans fold',fold)
    terrace = layer(new,CAFE,'Roof',grade,{'Paving'})
    assert np.allclose(terrace[:,:,2],deck+.019,atol=.001,rtol=0), 'cafe terrace level'
    clip = sh.Polygon([a+s*along+t*normal for s,t in
                       ((-100,back),(100,back),(100,100),(-100,100))])
    assert plan(terrace).symmetric_difference(footprint.intersection(clip)).area < .01, 'terrace extent'
    # The sloped roof light is separate from the terrace and sign layers.
    pane = layer(new,CAFE,'Detail',grade,{'Pane3'}).reshape(-1,3)
    local = (pane[:,:2]-a) @ np.column_stack((along,normal))
    select = (local[:,0]>.06)&(local[:,0]<.85)&(local[:,1]>1.57)&(local[:,1]<2.63)
    assert select.any() and np.ptp(local[select,1]) > 1.04, 'missing cafe roof light'
    # Legacy generic Equipment is hidden. Preserve it independently, without
    # using it to derive the new roof level or claiming a surveyed location.
    for glb in (old,new):
        assert not any(n['extras']['layer']=='RoofStudy' for n in glb.parts[CAFE])
    def equipment(glb):
        return {n['name'] for n in glb.parts[CAFE] if n['extras']['layer']=='Equipment'}
    assert equipment(old) == equipment(new), 'cafe equipment changed'
    for name in equipment(old):
        for (ma,u),(mb,v) in zip(old.triangles(old.nodes[name],0),
                                 new.triangles(new.nodes[name],0),strict=True):
            assert ma == mb and u.shape == v.shape and np.allclose(u,v,atol=.0001,rtol=0), name


def verify(before, assets, requested):
    info = load(assets/'map.json')
    buildings = info['buildings']
    queue, specs = records(buildings, before)
    previous = load(before/'map.json') if before else None
    ids = selected(previous, info, requested, queue) if before else (requested or list(EXPECTED))
    source = gis_snapshot(SRC)
    meshes = source[2]
    footprints = {k: polygon(meshes[k]) for k in ids}
    with scene(assets) as new:
        bodies = verify_city(new, info, *source)
        bottom = {k:shell(new,k,buildings[k],meshes[k],footprints[k],False) for k in ids}
        if before:
            with scene(before) as old:
                prior = verify_city(old, previous, *source)
                assert not compare_bodies(previous,prior,info,bodies)
                nodes, triangles = unchanged(old,new,set(ids))
                print(f'435 bodies verified, {nodes} unchanged nodes ({triangles} triangles)')
                for key in ids:
                    base = shell(old,key,previous['buildings'][key],meshes[key],footprints[key],False)
                    assert abs(base-bottom[key]) < .002, (key,'foundation moved')
                    if key == CAFE:
                        cafe_roof(old,new,buildings[key],meshes[key],footprints[key])
                    else:
                        retained(old,new,key)
            surface = Surface(new)
            for key in ids:
                row, spec = buildings[key], specs[key]
                provenance(new,key,row,spec)
                signs(new,key,row,footprints[key])
                contact(new,key,row,spec,surface)
                obstacle_geometry(new,key,row,spec)
    walk_checks(assets,buildings,footprints,before)
    if before:
        print('Verified approved neighbourhood map changes:', ', '.join(ids))
    else:
        print(f'Preflight only: {len(specs)} archived studies, 435 original bodies. No import verified.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preflight', action='store_true', help='check sources and the current map')
    mode.add_argument('--before', type=Path, help='asset directory immediately before this import')
    parser.add_argument('--assets', type=Path, default=ROOT.parent/'assets', help='candidate map export')
    parser.add_argument('--ids', nargs='+', choices=EXPECTED, help='require exactly these changed IDs')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run without -O. Checks require assertions.')
    if args.ids and len(args.ids) != len(set(args.ids)):
        parser.error('Repeated building ID')
    verify(args.before,args.assets,args.ids)
