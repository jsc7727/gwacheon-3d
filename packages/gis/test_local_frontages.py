"""Read-only comparison of an approved subset of the 20261216-local studies.

python -B test_local_frontages.py --preflight [--assets DIR]
python -B test_local_frontages.py --before OLD --assets NEW [--ids B_12532 ...]

Preflight checks the source archive and the current baseline only. A comparison
requires an approval tied to each changed assembly. The geometry checks do not
certify photo accuracy, business occupancy, or a walkable building interior.
"""
import argparse
import re
import sys
from pathlib import Path

import numpy as np
import shapely as sh
from contact_audit import Surface
from test_district_views import unchanged
from test_height_links import plan
from test_south import layer
from test_street_frontages import (
    BLENDER,
    digest,
    obstacle_geometry,
    retained,
    walk_checks,
)
from test_studies import (
    ROOT,
    SRC,
    compare_bodies,
    gis_snapshot,
    load,
    scene,
    verify_city,
)
from test_walk_invariants import check_wall_changes, reachable, solids
from walk import polygon

BATCH = '20261216-local'
CORNER, PILOTI = 'B_13012', 'B_12532'
SUN, CASA = 'B_13272', 'B_12191'
FLOWER, WASH = 'B_12371', 'B_14093'
GAIL38, GAIL40 = 'B_462', 'B_4037'
# Title, floors, exported profile, precise transcription in the review.
# At 38 only fragments were legible. The adjoining shop at 40 has no label.
EXPECTED = {
    CORNER: (18.3, 4, 'lane6_white_corner', ''),
    PILOTI: (17.25, 4, 'lane6_piloti', ''),
    SUN: (16.5, 4, 'sunhaus_46', 'Sunhaus · 46'),
    CASA: (18.013, 4, 'casabella_35', '35'),
    FLOWER: (17.72, 4, 'street_shoptall3', 'FROM.B.HAIR · 쉴꽃 · REST IN FLOWER · Flower'),
    WASH: (15.177, 4, 'street_shop3', 'WASHENJOY · 24'),
    GAIL38: (13.33, 3, 'street_shopband3', '부동산 · 공인중개사'),
    GAIL40: (11.95, 3, 'street_shoprail3', ''),
}
# Independent checks of lettering geometry, in metres above each plinth.
BANDS = {
    SUN: [('Frame',1.04,1.22), ('Frame',1.283,1.425), ('Stone',2.70,2.88)],
    CASA: [('Frame',1.13,1.34)],
    FLOWER: [('Graphite',3.33,3.70), ('Obsidian',3.33,3.70), ('Frame',1.3,1.59)],
    WASH: [('Obsidian',3.23,3.69), ('Frame',3.21,3.53)],
    GAIL38: [('Frame',3.32,3.84), ('Obsidian',4.05,4.41)],
}
# Sill layer, materials and minimum number of low sections, followed by
# distinctive finishes. Hidden legacy equipment is not a new facade detail.
FRONTS = {
    CORNER: ('Glazing', {'Smoked','Pane3'}, 115, [('Detail','Alu',1300), ('Detail','Bark',400)]),
    PILOTI: ('Glazing', {'Pane3'}, 45, [('Detail','Stone',144), ('Detail','Steel',610)]),
    SUN: ('Facade', {'Smoked'}, 85, [('Facade','WhiteBrick',620), ('Detail','Yellow',72)]),
    CASA: ('Facade', {'Smoked','Pane3'}, 120, [('Facade','Sand',1800), ('Detail','Graphite',900)]),
    FLOWER: ('Glazing', {'Smoked','Pane1'}, 60, [('Facade','Ivory',13000), ('Detail','Alu',2200)]),
    WASH: ('Glazing', {'Smoked','Pane1'}, 40, [('Detail','Crimson',36), ('Detail','Navy',48)]),
    GAIL38: ('Glazing', {'Pane1','Pane3'}, 75, [('Facade','Ivory',400), ('Detail','Alu',700)]),
    GAIL40: ('Glazing', {'Pane1','Pane3','Smoked'}, 71, [('Facade','WhiteBrick',2000), ('Detail','Obsidian',2100)]),
}


# From r2 on, the archived modules changed two wall runs, four inscriptions,
# the washer shop glazing and the split treatment of the two Gail-ro shops.
# Do not union their acceptable materials or signs with those of r1.
REVISED_SIGNS = {
    **{k: value[3] for k, value in EXPECTED.items()},
    FLOWER: 'FROM.B.HAIR · REST IN FLOWER · Flower',
    WASH: 'WASHENJOY · 24 · LAUNDRY',
    GAIL38: '원주민부동산 · 부동산 · 공인중개사',
    GAIL40: '카빌드 · 신차장기렌트 | 리스',
}
REVISED_BANDS = {
    SUN: BANDS[SUN],
    CASA: BANDS[CASA],
    FLOWER: [('Graphite',3.33,3.70), ('Frame',3.39,3.63), ('Frame',1.30,1.59)],
    WASH: [('Obsidian',3.23,3.69), ('Frame',3.28,3.59), ('Frame',3.16,3.28)],
    GAIL38: [('Brass',3.38,3.81), ('Crimson',4.10,4.56), ('Obsidian',4.05,4.41)],
    GAIL40: [('Frame',2.79,3.43), ('Yellow',3.04,3.33)],
}
REVISED_FRONTS = {
    CORNER: ('Glazing', {'Smoked','Pane3'}, 175, [('Detail','Alu',1500), ('Detail','Bark',400), ('Detail','PearlWhite',920)]),
    PILOTI: ('Glazing', {'Pane3'}, 45, [('Detail','Stone',144), ('Detail','Steel',1200), ('Detail','Graphite',1400)]),
    SUN: ('Facade', {'Smoked'}, 90, [('Facade','WhiteBrick',620), ('Detail','Yellow',72), ('Detail','Brass',40)]),
    CASA: ('Facade', {'Smoked','Pane3'}, 128, [('Facade','Sand',9200), ('Detail','Graphite',1080)]),
    FLOWER: ('Glazing', {'Smoked','Pane1'}, 65, [('Facade','Ivory',13000), ('Detail','Alu',2400), ('Detail','Sand',190)]),
    WASH: ('Glazing', {'Pane0','Pane1'}, 43, [('Detail','Light',90), ('Detail','Navy',58), ('Detail','Obsidian',900)]),
    GAIL38: ('Glazing', {'Pane1','Pane3'}, 80, [('Facade','Ivory',680), ('Detail','Alu',2100), ('Detail','Yellow',12)]),
    GAIL40: ('Glazing', {'Pane1','Pane3','Smoked'}, 53, [('Facade','WhiteBrick',1900), ('Detail','Obsidian',960), ('Detail','Navy',16)]),
}


# The original revision is frozen. Distinguish revisions even when the
# transcription itself is unchanged (e.g. Sunhaus and Casa Bella).
ORIGINAL_DIMENSIONS = {
    CORNER: {'upperSills':[4.816,8.542,12.268], 'louvreDepth':.485, 'transom':2.419,
             'apparentEaveM':[16.817,17.428,18.287]},
    PILOTI: {'pierProjection':.455, 'upperGlazing':[4.824,8.243],
             'terraceLines':[8.692,12.498], 'stepRise':.19},
    SUN: {'archRadius':.927, 'spring':2.119, 'awningProjection':1.148},
    CASA: {'firstFascia':3.92, 'riverhead':3.532, 'gableOpening':16.793},
    FLOWER: {'shopHead':3.26, 'awningFrontProjection':.811, 'brickPitch':.304,
             'courseHeight':.086, 'upperBayPitch':4.145},
    WASH: {'shopHead':3.12, 'signProjection':.258, 'bladeProjection':.962,
           'gableWindowTop':14.28, 'panelFlutePitch':.046},
    GAIL38: {'shopHead':3.232, 'bands':[4.472,8.634], 'upperLightSill':12.189},
    GAIL40: {'shopHead':2.438, 'brickCourses':.106, 'upperLightSills':[3.841,7.12]},
}


def revised(revision):
    assert re.fullmatch(r'r[1-9][0-9]*', revision), ('invalid revision',revision)
    return int(revision[1:]) >= 2


def revised_evidence(key, spec, mesh):
    # Compare to the exact municipal edges, including the straight split
    # inside the SW wall of No. 30. The 78-5 return faces 6ba-gil, not 6na-gil.
    dimensions=spec['estimatesM']
    if key in (CORNER,PILOTI):
        name,indices=('swEdgeLocal',[3,20]) if key==CORNER else ('rearEdgeLocal',[3,7])
        endpoints=np.asarray(mesh['vertices'])[indices,:2]
        assert np.array_equal(endpoints, dimensions.get(name)), (key,name)
        assert np.all(np.diff(endpoints,axis=0)[0]*[1,-1 if key==CORNER else 1]>0), (key,'direction')
    required={
        CORNER: {'upperReferences':[4.83,8.66,12.49], 'louvreDepth':.484, 'transom':2.419},
        PILOTI: {'upperGlazing':[4.828,8.241], 'pierProjection':.455, 'stepRise':.19},
        SUN: {'handleLength':.991, 'condenserFaceWidth':1.038, 'condenserProjection':.242},
        CASA: {'riverTransomBottom':2.512, 'upperDarkBeltBottom':13.788, 'upperDarkBeltTop':14.308},
        FLOWER: {'closedDoorTop':2.632, 'flowerSignWidth':2.527, 'flowerRollRadius':.078},
        WASH: {'bladeProjection':.962,'upperProjection':.324, 'soffitLightDiameter':.106},
        GAIL38: {'cornerWordCentreZ':3.594,'yellowBoardWidth':4.299,'southVisibleRun':9.98273},
        GAIL40: {'blueBoardWidth':4.935,'blueBoardHeight':.985,'setback':2.63},
    }
    if key==CORNER:
        expected={**required[key], 'apparentEaveM':[16.82,17.428,18.287]}
    else:
        expected={**ORIGINAL_DIMENSIONS[key], **required[key]}
        if key==PILOTI:
            expected['terraceLines']=[4.859,8.486]
        elif key==GAIL40:
            expected.update(shopHead=2.519, upperLightSills=[3.776,6.943], forwardLightSills=[4.132,7.308])
    assert all(dimensions.get(k)==v for k,v in expected.items()), (key,'r2 dimensions')
    if key==FLOWER:
        assert spec.get('upperWindowSplitFractionFromLeft')==.731, (key,'casement split')
    if key in (SUN,CASA):
        proof=spec.get('supplement',{})
        assert proof.get('id')==key and proof.get('file')=='local-proof-a.json', (key,'proof link')
        assert digest(ROOT/proof['file'])==proof['sha256'], (key,'proof digest')
        row=load(ROOT/proof['file'])['buildings'][key]
        assert row['register']==spec['gis']['register'] and row['pnu']==spec['gis']['pnu'], key
        assert any(p['screenChecked'] for p in row['additionalViews']), (key,'unverified views')


def evidence(key, row, spec, mesh, revision):
    h, floors, _, text = EXPECTED[key]
    assert (row['height'],row['floors']) == (h,floors) and row['pitched'] == (key==GAIL40), key
    assert isinstance(spec['sign'],str) and spec['scope']=='visible', key
    if revised(revision):
        text=REVISED_SIGNS[key]
        revised_evidence(key,spec,mesh)
    else:
        assert spec['estimatesM']==ORIGINAL_DIMENSIONS[key], (key,'r1 dimensions')
    assert spec['sign']==text, (key,revision,'sign',spec['sign'],text)
    assert spec['groundFit']['baseEmbedM']==(.012 if key in (SUN,CASA) else .022), key
    assert all(spec[f] for f in ('view','date','url','addressSource','note','limits','otherViews',
                                 'rearEvidence','estimatesM','groundFit')), key
    checks = spec['reviewQueue']
    assert checks['views'] and checks['check'], key
    # The source records use four schemas. Do not require a roof observation
    # merely because a roof mesh exists or a site has an aerial comparison URL.
    gis = spec.get('gis',spec.get('mapCheck',spec.get('lot',{})))
    for name in ('register','floors','height','groundM'):
        if name in gis:
            assert gis[name] == row[name], (key,name)
    if 'heightM' in gis:
        assert gis['heightM'] == h and gis['firstFootprint'] == key, key
    files = {ROOT/'source'/k:sha for k,sha in spec.get('sourceSHA256',{}).items()}
    for file in spec.get('sourceFiles',()):
        files[ROOT/file['file']] = file['sha256']
    for source in spec.get('sources',()):
        code = source['url'].split('/')[-2]
        files[ROOT/'source'/(code+'.zip')] = source['zipSha256']
    if 'sourceSha256' in gis:
        files[ROOT/'source/15144894.zip'] = gis['sourceSha256']
    assert files and all(digest(path) == sha for path,sha in files.items()), (key,'source digest')
    if 'edgeTrace' in spec:
        trace = spec['edgeTrace']
        for edge in [trace]+([trace['return']] if 'return' in trace else []):
            points = np.asarray(mesh['vertices'])[edge['vertices'],:2]
            assert np.array_equal(points[[0,-1]],edge['localXY']), (key,'street edge')
            assert abs(sh.LineString(points).length-edge['lengthM']) < .001, key
    obstacles = [sh.Polygon(r) for r in spec.get('obstacles',())]
    assert len(obstacles) == (3 if key==PILOTI else 0), key
    assert all(p.is_valid and p.area>0 for p in obstacles), key


def records(buildings, meshes, before):
    sys.path.insert(0,str(BLENDER))
    from review_status import current
    batch = load(BLENDER/'review-queue/batches.json')[BATCH]
    assert not batch['keep'] and not batch['bankGrowth'], 'unexpected local scope'
    # Verify source, district, per-building copy and recorded render hashes,
    # including the archived parent if the published city has since advanced.
    queue = {r['id']:r for r in current(BATCH,batch,verify=True)}
    assert queue.keys() == EXPECTED.keys() == FRONTS.keys()
    folder = queue[CORNER]['folder']
    assert all(row['folder']==folder for row in queue.values()), 'mixed revisions'
    assert REVISED_FRONTS.keys()==REVISED_SIGNS.keys()==EXPECTED.keys()
    assert REVISED_BANDS.keys()=={k for k,text in REVISED_SIGNS.items() if text}
    assert BANDS.keys()=={k for k,(_,_,_,text) in EXPECTED.items() if text}
    first,third=('lane6_streetfronts','local_lanes') if revised(folder.name) else ('lane6_shops','two_lanes')
    assert {k:module for module,_,ids in batch['sources'] for k in ids}=={
        CORNER:first, PILOTI:first, SUN:'lane6_houses', CASA:'lane6_houses',
        FLOWER:third, WASH:third, GAIL38:'gail_38_40', GAIL40:'gail_38_40',
    }, 'wrong source modules for this revision'
    manifest = load(folder/'queue.json')
    for name in ('map.json','terrain.json','meshes.json','gardens.json','roof-plan.json'):
        sha = manifest['inputs']['packages/gis/generated/'+name]
        assert digest(SRC/name)==sha, name
        if before and (before/'generated'/name).is_file():
            assert digest(before/'generated'/name)==sha, ('changed GIS',name)
    specs = {}
    for module,source,keys in batch['sources']:
        for path in (BLENDER/(module+'.py'), ROOT/(source+'-review.json')):
            sha = manifest['inputs'][path.relative_to(ROOT.parents[1]).as_posix()]
            assert digest(path)==digest(folder/'sources'/path.name)==sha, path.name
        docs = load(folder/'sources'/(source+'-review.json'))
        assert docs.keys()==set(keys) and not docs.keys() & specs.keys(), source
        for key,spec in docs.items():
            assert queue[key]['source']==module and queue[key]['limits']==spec['limits'], key
            evidence(key,buildings[key],spec,meshes[key],folder.name)
        specs.update(docs)
    return queue,specs


def selected(before, after, requested, queue):
    assert before.keys()==after.keys()
    for field in before.keys()-{'buildings'}:
        assert before[field]==after[field], ('unrelated map change',field)
    old,new = before['buildings'],after['buildings']
    assert old.keys()==new.keys() and len(old)==435, 'building set'
    changed = {k for k in old if old[k]!=new[k]}
    assert changed and changed<=EXPECTED.keys(), ('missing or non-local change',changed)
    if requested:
        assert changed==set(requested), ('selection mismatch',changed ^ set(requested))
    for key in changed:
        assert queue[key]['status']=='approved', (key,'not approved')
        for field in (old[key].keys() | new[key].keys())-{'observed','architectureReview'}:
            assert field in old[key] and old[key][field]==new[key][field], (key,field)
    return sorted(changed)


def provenance(glb,key,row,spec):
    extra = glb.nodes[key]['extras']
    arch,obs = row['architectureReview'],row['observed']
    assert arch['districtStudy']=='2026-12-frontage' and extra['profile']==EXPECTED[key][2], key
    for f in ('view','url','date','scope','limits','estimatesM','groundFit','rearEvidence',
              'roofPhoto','obstacles','viewStart','displayName'):
        assert arch.get(f)==spec.get(f), (key,'source scope',f)
    assert extra['design_reference']==spec['url'] and extra['observation_limits']==spec['limits'], key
    assert spec['note'] in obs['note'] and obs['addressSource']==spec['addressSource'], key
    assert all(v in obs['otherViews'] for v in spec['otherViews']), key
    assert spec['sign']==obs['sign']==extra.get('observed_sign',''), key
    estimate='gail_profile_estimate' if key in (GAIL38,GAIL40) else 'front_grade_estimate'
    assert extra[estimate] and extra['roof_approximate'], (key,'missing estimate marker')
    if key in (SUN,CASA):
        assert extra['street_walls']==(3 if key==SUN else 4), key
    if key in (FLOWER,WASH):
        assert extra['retail_front']==('south setback' if key==FLOWER else 'west'), key


def shell(glb,key,row,footprint):
    grade,h = row['groundM']-55,row['height']
    layers = {p['extras']['layer'] for p in glb.parts[key]}
    assert 'RoofStudy' not in layers and not row.get('roofEvidence',{}).get('zones'), key
    assert ('Equipment' in layers)==(key!=GAIL40), (key,'legacy equipment')
    t = np.concatenate([t for _,t in glb.triangles(glb.nodes[key],grade)])
    for name,subset in [('base',t[t[:,:,2].max(axis=1)<.001]),('cap',t[t[:,:,2].min(axis=1)>.001])]:
        assert plan(subset).symmetric_difference(footprint).area<.04, (key,name)
    foundation=layer(glb,key,'Foundation',grade)
    z=foundation[:,:,2]
    assert z.min()<0 and abs(z.max()-.015)<.001, (key,'foundation')
    top=foundation[(z>.014).sum(axis=1)==2]
    rim=sh.multilinestrings(top[top[:,:,2]>.014][:,:2].reshape(-1,2,2))
    assert rim.hausdorff_distance(footprint.boundary)<.002 and abs(rim.length-footprint.length)<.01, key
    roof=layer(glb,key,'Roof',grade)
    finish=plan(roof)
    if key==GAIL40:
        assert finish.symmetric_difference(footprint).area<.04, key
        assert np.ptp(roof[:,:,2])>1.7 and abs(roof[:,:,2].max()-h-.032)<.001, key
    else:
        assert footprint.buffer(.001).covers(finish) and finish.area>.74*footprint.area, key
        assert np.allclose(roof[:,:,2],h+.065,atol=.001,rtol=0), (key,'slab level')
    return z.min()


def signs(glb,key,row,spec,footprint,revision,mesh):
    nodes = [n for n in glb.parts[key] if n['extras']['layer']=='Sign']
    assert bool(nodes)==bool(spec['sign']), (key,'sign missing or unsupported')
    if not nodes:
        return
    grade = row['groundM']-55
    names = {n['name'] for n in nodes}
    bands=(REVISED_BANDS if revised(revision) else BANDS)[key]
    assert names == {key+'_Sign_'+mat for mat,_,_ in bands}, (key,names)
    for mat,lo,hi in bands:
        z=layer(glb,key,'Sign',grade,{mat})[:,:,2]
        hit=z[((z>=lo)&(z<=hi)).all(axis=1)]
        assert len(hit)>=4 and np.ptp(hit)>.035, (key,'missing letters',mat,lo,hi)
    for node in nodes:
        for mat,t in glb.triangles(node,grade):
            pts=t.reshape(-1,3)
            assert node['name']==key+'_Sign_'+mat and len(t)>=4, (key,'invalid sign',mat)
            assert 0<pts[:,2].min()<pts[:,2].max()<row['height'], (key,'sign height')
            assert sh.contains_xy(footprint.buffer(2.5),*pts[:,:2].T).all(), (key,'detached letters')
    if revised(revision):
        sign_positions(glb,key,grade,mesh)
    elif key==FLOWER:
        # Two adjacent captions share a material and band. Check both shop bays.
        trace=np.asarray(spec['edgeTrace']['localXY'])
        axis=trace[1]-trace[0]
        t=layer(glb,key,'Sign',grade,{'Graphite'})
        x=(t[:,:,:2]-trace[0]) @ (axis/np.linalg.norm(axis))
        assert np.sum(x.max(axis=1)<7.4)>4 and np.sum(x.min(axis=1)>9.3)>4, 'missing shop caption'


def sign_positions(glb,key,grade,mesh):
    """Separate boards at equal heights and both faces of the washer blade."""
    def hit(edge,mat,l,r,b,t,d,e):
        a,u,n,_=wall_axis(mesh,edge)
        pts=layer(glb,key,'Sign',grade,{mat})
        x=(pts[:,:,:2]-a)@u
        out=(pts[:,:,:2]-a)@n
        z=pts[:,:,2]
        matches=((x>=l)&(x<=r)&(out>=d)&(out<=e)&(z>=b)&(z<=t)).all(axis=1)
        assert matches.sum()>=4 and np.ptp(z[matches])>.035,(key,mat,edge,'missing sign',l,r,b,t)
    if key==FLOWER:
        hit((16,15),'Graphite',2.34,7.49,3.33,3.70,.19,.29)
        hit((16,15),'Frame',8.89,11.42,3.39,3.63,.17,.25)
        hit((16,15),'Frame',7.89,12.15,1.30,1.59,.09,.17)
    elif key==WASH:
        w=wall_axis(mesh,(21,4))[3]
        for x in (w-.327,w-.181):
            for b,t in ((3.28,3.59),(3.16,3.28)):
                hit((21,4),'Frame',x-.052,x+.052,b,t,.35,.98)
    elif key==GAIL38:
        length=wall_axis(mesh,(3,5))[3]
        hit((5,25),'Brass',0,2.55,3.38,3.81,.35,.45)
        hit((3,5),'Crimson',length-4.33,length-.02,4.1,4.56,.24,.34)
        hit((25,23),'Obsidian',.8,5.29,4.05,4.41,.30,.39)
    elif key==GAIL40:
        hit((5,7),'Frame',.21,2.67,2.79,3.43,.36,.48)
        hit((5,7),'Yellow',2.7,5.15,3.04,3.33,.36,.46)
    elif key==SUN:
        for x in (.89,5.068):
            hit((20,16),'Stone',x+1.6,x+2.6,2.70,2.88,1.12,1.22)


def wall_axis(mesh, pair):
    a,b=np.asarray(mesh['vertices'])[list(pair),:2]
    length=np.linalg.norm(b-a)
    u=(b-a)/length
    return a,u,np.array([u[1],-u[0]]),length


def revised_geometry(glb,key,row,mesh,revision):
    """Verify exported corner coordinates in local wall frames, not image pixels.

    Anchor each new opening on the original GIS edge. Checking the exact
    material, depth, station and elevation prevents a similar window on an
    opposite wall or the old generic face from satisfying these checks.
    """
    grade=row['groundM']-55
    cache={}

    def vertex(edge,group,material,x,d,z):
        if (group,material) not in cache:
            cache[group,material]=layer(glb,key,group,grade,{material}).reshape(-1,3)
        a,u,n,_=wall_axis(mesh,edge)
        target=np.array([*(a+x*u+d*n),z])
        delta=np.abs(cache[group,material]-target).max(axis=1).min()
        assert delta<.003, (key,edge,group,material,'missing wall vertex',x,d,z,delta)

    def panes(edge,mat,l,r,count,bottom):
        for j in range(count):
            vertex(edge,'Glazing',mat,l+(r-l)*j/count+.028,.141,bottom+.034)

    if key==CORNER:
        sw,west,bevel=(3,20),(7,3),(10,7)
        for edge,runs in (
            (sw,[(1.118,5.722,4),(6.99,wall_axis(mesh,sw)[3]-.885,4)]),
            (west,[(.73,5.674,3),(6.61,wall_axis(mesh,west)[3]-.798,4)]),
        ):
            for l,r,count in runs:
                for j in range(count):
                    vertex(edge,'Glazing','Pane1',l+(r-l)*j/count,.152,2.419)
        width=wall_axis(mesh,bevel)[3]
        for z in (4.83,8.66,12.49):
            panes(sw,'Pane1',.078,3.434,2,z+.725)
            panes(sw,'Pane0',5.71,8.776,2,z+.317)
            for i in range(6):
                # Fin tips and full six-way subdivision persist in r3.
                x=.282+i*(width-.564)/5
                vertex(bevel,'Detail','PearlWhite',x-.107,.484,z+2.62)
        panes(sw,'Pane1',5.774,8.764,1,12.49+3.917)
        if int(revision[1:])>=3:
            leaves=layer(glb,key,'Detail',grade,{'Leaf1','Leaf2','Leaf3'})
            for z in (8.66,12.49):
                assert np.count_nonzero((leaves[:,:,2].min(1)>z)&(leaves[:,:,2].max(1)<z+4.1))>1200, (key,z,'upper planting')
    elif key==PILOTI:
        # 3→7 is the SE wall towards 6ba-gil. The NW entrance glass is
        # a separate acceptance criterion in the sill test.
        rear=(3,7)
        for l,r in ((1.281,4.324),(5.428,8.069)):
            panes(rear,'Teal',l,r,3,1.006)
        for l,z in ((.243,5.765),(2.798,5.636),(5.428,4.564),(6.776,5.279)):
            panes(rear,'Pane0',l,l+1,1,z)
        for z in (8.251,12.134):
            panes(rear,'Pane1',3.541,4.591,1,z+.269)
            panes(rear,'Smoked',6.812,7.435,1,z+1.086)
    elif key==SUN:
        door,parking=(21,20),(5,21)
        mid=wall_axis(mesh,door)[3]/2
        vertex(door,'Detail','Brass',mid-.424-.029,.304,1.128-.436-.017)
        for i in range(4):
            x=4.454+i*(wall_axis(mesh,parking)[3]-.125-4.454)/4
            vertex(parking,'Facade','Smoked',x+.031,.131,3.627-.08)
        vertex(parking,'Detail','Concrete',3.642,.264,3.771)
    elif key==CASA:
        river=(9,4)
        for z in (4.426,7.763):
            for x in (3.771,6.192):
                vertex(river,'Glazing','Smoked',x,.141,z+.381+.023)
        vertex(river,'Detail','Obsidian',1.169,.243,13.788)
        vertex(river,'Detail','Graphite',1.178,.236,14.308)
        vertex(river,'Detail','Obsidian',4.233,.212,16.216)
        vertex(river,'Detail','Obsidian',.255,.214,3.581)
    elif key==FLOWER:
        for x in (.224,1.123):
            vertex((16,15),'Facade','Frame',x,.121,2.632)
        for z in (4.631,8.776,12.921):
            vertex((16,15),'Glazing','Smoked',6.956+(9.299-6.956)*.731+.036,.095,z+.041)
        for z in (5.542,9.687,13.832):
            vertex((17,11),'Glazing','Pane0',.554,.086,z+.037)
    elif key==WASH:
        wall=(21,4)
        width=wall_axis(mesh,wall)[3]
        pitch=(width-.337-3.257)/5
        for i in range(5):
            vertex(wall,'Glazing','Pane0' if i else 'Pane1',3.257+pitch*i,.109,3.067)
            vertex(wall,'Detail','Light',3.257+(i+.5)*pitch+.053,.179,3.041)
        for z in (4.174,7.663):
            for a,b,ratio,y in ((2.421,5.471,.723,z),(6.666,9.116,.714,z+.01)):
                vertex(wall,'Glazing','Smoked',a+(b-a)*ratio+.036,.095,y+.041)
        vertex(wall,'Glazing','Smoked',6.494+.036,.324+.095,11.12+.041)
    elif key==GAIL38:
        south=(3,5)
        start=wall_axis(mesh,south)[3]-9.98273
        vertex(south,'Detail','Yellow',start+9.98273-4.325,.234,4.662)
        for z in (5.764,9.656):
            for x in (1.483,6.473):
                vertex(south,'Glazing','Pane0',start+x+.03,.137,z+.039)
        vertex((25,23),'Glazing','Pane0',4.442,.137,12.228)
    elif key==GAIL40:
        for z in (4.132,7.308):
            vertex((11,10),'Glazing','Pane3',1.288,.117,z+.045)
        for z in (3.776,6.943):
            for i in range(4):
                vertex((5,7),'Glazing','Pane0' if i%3 else 'Pane3',.28+i*(5.359-.251)/4,.117,z+.045)
        vertex((5,7),'Detail','Navy',.211,.361,3.594)
        vertex((5,7),'Facade','Obsidian',5.025,.142,2.488)


def contact(glb,key,row,spec,surface,revision):
    group,mats,minimum,finishes=(REVISED_FRONTS if revised(revision) else FRONTS)[key]
    grade=row['groundM']-55
    for kind,mat,count in finishes:
        assert len(layer(glb,key,kind,grade,{mat}))>=count, (key,'missing detail',kind,mat)
    fit=spec['groundFit']
    # Short segments at the base of tall panes only. Do not measure small
    # upstairs windows, guide rails or the threshold caps as walking surfaces.
    t=layer(glb,key,group,0,mats)
    t=t[np.ptp(t[:,:,2],axis=1)>1.]
    pairs=np.stack((t,np.roll(t,-1,axis=1)),axis=2).reshape(-1,2,3)
    length=np.linalg.norm(pairs[:,1,:2]-pairs[:,0,:2],axis=1)
    foot=pairs[(length>.01)&(length<=fit['sampleMaxSpacingM']+.001)
               &(pairs[:,:,2].max(axis=1)<grade+.22)]
    assert len(foot)>=minimum, (key,'missing sill sections',len(foot),minimum)
    xyz=np.linspace(foot[:,0],foot[:,1],9)
    ground=surface.heights(xyz[:,:,:2].reshape(-1,2)).reshape(xyz.shape[:2])
    assert np.isfinite(ground).all(), (key,'no exported ground')
    if key in (SUN,CASA):
        ground=np.minimum(ground,grade)  # xiella.Wall uses clipped paving heights.
    gap=xyz[:,:,2]-ground
    assert gap.min()>-.05 and gap.max()<.005, (key,'sill gap',gap.min(),gap.max())
    assert np.max(np.abs(gap[[0,-1]]+fit['baseEmbedM']))<.004, (key,'sill inset')
    print(f'{key}: {len(foot)} sill sections, {gap.min()*1000:.1f} to {gap.max()*1000:.1f} mm')


def guidance(assets,buildings,footprints,before):
    walk_checks(assets,buildings,footprints,before)
    walk=load(assets/'walk.json')
    west,south,east,north=walk['bounds']
    grid=np.fromfile(assets/'walk-grid.bin',dtype='u1').reshape(north-south,east-west)
    x,y=walk['starts']['B_13192'][:2]
    connected=reachable(grid,(int(y-south),int(x-west)))
    assert np.array_equal(connected,grid!=0), 'disconnected cells in route graph'
    if before:
        old=solids(load(before/'walk.json'))
        walls=solids(walk)
        obstacles=[sh.Polygon(r) for k in footprints
                   for r in buildings[k]['architectureReview'].get('obstacles',())]
        # The path raster alone cannot detect a missing sub-cell barrier.
        # Only the selected footprint additions may alter collision loops.
        check_wall_changes(old, walls, obstacles)
    print('435 unique destinations and all starts in the four-connected walking component')


def verify(before,assets,requested):
    info=load(assets/'map.json')
    buildings=info['buildings']
    source=gis_snapshot(SRC)
    queue,specs=records(buildings,source[2],before)
    previous=load(before/'map.json') if before else None
    ids=selected(previous,info,requested,queue) if before else (requested or list(EXPECTED))
    footprints={k:polygon(source[2][k]) for k in ids}
    revision=queue[CORNER]['folder'].name
    with scene(assets) as new:
        bodies=verify_city(new,info,*source)
        bottom={k:shell(new,k,buildings[k],footprints[k]) for k in ids}
        if before:
            with scene(before) as old:
                prior=verify_city(old,previous,*source)
                assert not compare_bodies(previous,prior,info,bodies)
                nodes,triangles=unchanged(old,new,set(ids))
                print(f'435 GIS bodies preserved, {nodes} unchanged nodes ({triangles} triangles)')
                for k in ids:
                    level=shell(old,k,previous['buildings'][k],footprints[k])
                    assert abs(level-bottom[k])<.002, (k,'plinth bottom changed')
                    retained(old,new,k)
            surface=Surface(new)
            for k in ids:
                row,spec=buildings[k],specs[k]
                provenance(new,k,row,spec)
                mesh=source[2][k]
                signs(new,k,row,spec,footprints[k],revision,mesh)
                contact(new,k,row,spec,surface,revision)
                if revised(revision):
                    revised_geometry(new,k,row,mesh,revision)
                obstacle_geometry(new,k,row,spec)
    guidance(assets,buildings,footprints,before)
    if before:
        print('Verified approved local map changes',revision,', '.join(ids))
    else:
        print(f'Preflight only: {revision}, {len(queue)} archived studies. No import or approval verified.')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preflight',action='store_true',help='check archive and current map only')
    mode.add_argument('--before',type=Path,help='assets snapshot immediately before the selected imports')
    parser.add_argument('--assets',type=Path,default=ROOT.parent/'assets')
    parser.add_argument('--ids',nargs='+',choices=EXPECTED,help='require these and only these changes')
    args=parser.parse_args()
    if not __debug__:
        parser.error('Run without -O; checks use assertions.')
    if args.ids and len(set(args.ids))!=len(args.ids):
        parser.error('Duplicate building ID')
    verify(args.before,args.assets,args.ids)
