"""Build a separate, editable daylight scene on top of the GIS master."""
from collections import defaultdict
from pathlib import Path
import json
from math import cos, sin, pi, hypot
from random import Random

import bpy
import numpy as np

root = Path(__file__).resolve().parent
import sys
sys.path.insert(0, str(root))
real='--real' in sys.argv
draft=None
if '--drafts' in sys.argv:
    from draft_queue import Draft
    at=sys.argv.index('--drafts')
    assert real and len(sys.argv)==at+3
    draft=Draft(*sys.argv[at+1:])
if real:
    import fieldwork,ground,surfaces,planting,roof_parts,elevations,revisions,house_studies,kotiti_court,dtech
    import grandrev,lecento,business_street,gwacheon_gate
    if draft:
        fieldwork.SIGN_FONT=draft.font
        import bank_growth
    import pentaone,penta_view,bellarte,xiella,research_offices,idaegam,nagil
    import schur310,gail_hall,magil25,gail35,signals,river_parts
    import urbanhub,megazone,prism,jw,roof_levels
    import canopy,smartk,sangsang,curved_house,bori,house_roofs,coverings,verified_storefronts
sys.path.insert(0,str(root/'../../packages/gis'))
from fixture_review import omitted
from street_facade import elevation,street_score
from architecture import entrance, rooftop, block, pitched_roof, flowing_fins, campus_wall, casing

src = root / '../../packages/gis/generated'
scene = bpy.context.scene
observations=json.loads((src.parent/'street-review.json').read_text())
meta = json.loads(bpy.data.texts['map.json'].as_string())
street = json.loads((src/'street.json').read_text())
assert meta == json.loads((src/'map.json').read_text()), 'Base map and overlays have different source revisions'
rng = Random(41290)
linked = set(json.loads((src.parent/'height-review.json').read_text())['candidates'])
assert linked=={'B_1952','B_494','B_13831'}

colors = dict(Rose='ba9b92', Building='e4e3dd', Ground='deddd5', Solar='364f6f', Plaza='bfc1bd', Lawn='adbe86', Walk='c4bdb2', Footprint='a8b3b9', Forest='68834b',
              Park='97b868', Water='6fb5c5', Road='626974', Width='737b84',
              Curb='d4cdc1', Paving='c5baa7', Stripe='ecb54d', Dash='eeeade', Cross='fbfaf2',
              Roof0='bec4c4', Roof1='99b1a9', Roof2='afa79a', Frame='f4f3ec',
              Steel='435362', Concrete='999e9f', Clay='996a57', Sand='cfbba2',
              Pane0='577991', Pane1='7296aa', Pane2='95b6c8', Pane3='436379',
              Pearl='234653', Shade='253c4a', Wave='afcfd4',
              Cover='889ba5', Zinc='59626c', Stone='454847', Alu='c3cbd0', Blue='405b74',
              Brick='a86957', Ivory='d9c6aa', Ochre='c7824a', Green='409778',
              Yellow='e0b345', Teal='488488', Graphite='4a535d', PearlWhite='edece5',
              Bark='71563e', Leaf0='426941', Leaf1='588044', Leaf2='779644',
              Leaf3='90ac54', Leaf4='37634d', Lamp='4d5961', Light='fff3d4')
if real:
    colors.update(DesianRose='b6968e',Riverbed='746956',Riprap='898371',GoLight='16ed8d',StopLight='ff321c',
                  Water='436667',Violet='5d3aaf',Lime='98bf47',Aqua='288bbd',Navy='1c3986',Blind='8b9eaa',Smoked='405564',Earth='5f5040',Brass='dcb774',Crimson='b61940',Obsidian='1a1d26',DarkBrick='433f3e',WhiteBrick='e3dfd7')
    detail=json.loads((src.parent/'observed-details.json').read_text())
    roofs=json.loads((src/'roof-plan.json').read_text())
    for key,plan in roofs['sites'].items():
        meta['buildings'][key]['roofEvidence']={
            'note':plan['note'],'status':'observed','zones':len(plan['zones']),
            'parts':sorted({zone['kind'] for zone in plan['zones']})}
    for key,note in roofs['held'].items():
        meta['buildings'][key]['roofEvidence']={'status':'held','note':note}
    sides=json.loads((src.parent/'elevation-review.json').read_text())
    for key,side in sides.items():
        meta['buildings'][key]['sideEvidence']=side
        data=detail.setdefault(key,{'note':''})
        if side.get('sign'):
            data['sign']=' · '.join(filter(None,[data.get('sign'),side['sign']]))
        scope='관찰' if side['scope']=='visible' else '유사 동 참고'
        data['note']=(data['note']+' '+side['view']+' '+scope+' · '+side['note']).strip()
        data.setdefault('otherViews',[]).append([side['view']+' '+scope,side['date'],side['url']])
        if side.get('addressSource'):data['addressSource']=side['addressSource']
    studies=revisions.records(src.parent)
    revisions.describe(studies,meta,detail)
    roof_houses=json.loads((src.parent/'house-roofs.json').read_text())
    covers=json.loads((src.parent/'roof-coverings.json').read_text())
    assert set(roof_houses)==house_roofs.KEYS
    documents={}
    recent={}
    for module,source in ((pentaone,'pentaone'),(penta_view,'penta-view'),
                          (bellarte,'bellarte'),(xiella,'xiella'),
                          (research_offices,'research-offices'),(idaegam,'idaegam'),(nagil,'nagil')):
        evidence=json.loads((src.parent/(source+'-review.json')).read_text())
        assert not recent.keys() & evidence.keys()
        recent.update({key:module.build for key in evidence})
        documents.update(evidence)
    assert len(recent)==21
    frontage={}
    if draft:
        for key,builder,evidence in draft.modules():
            assert key not in documents, key
            frontage[key]=builder
            documents[key]=evidence
    earlier=set()
    for study in ('bori-review','smartk-review','sangsang-review',
                  'urbanhub-review','megazone-review','prism-review','jw-review',
                  'schur310-review','gail-hall-review','magil25-review','gail35-review',
                  'grandrev-review','lecento-review','gwacheon-gate-review','business-street-review'):
        paper=json.loads((src.parent/(study+'.json')).read_text())
        assert not paper.keys() & documents.keys()
        if study in ('grandrev-review','lecento-review','gwacheon-gate-review','business-street-review'):
            earlier.update(paper)
        documents.update(paper)
    for key,doc in documents.items():
        info=meta['buildings'][key]
        rec=detail.setdefault(key,{'note':''})
        rec['note']=(rec['note']+' '+doc['note']).strip()
        rec['sign']=doc['sign']
        rec['addressSource']=doc.get('addressSource',doc['url'])
        rec.setdefault('otherViews',[]).extend(doc['otherViews'])
        info['architectureReview']={k:doc[k] for k in ('view','scope','url','date','limits')}
        if key in frontage:info['architectureReview']['districtStudy']='2026-12-frontage'
        if key in recent:info['architectureReview']['districtStudy']='2026-12-office'
        if key in earlier:info['architectureReview']['districtStudy']='2026-12-district'
        for field in ('rearEvidence','roofPhoto','groundFit','estimatesM','obstacles','viewStart','fieldUnit','planUnit','planFloors','unitConflict','displayName'):
            if field in doc:info['architectureReview'][field]=doc[field]
        aliases={'B_14091':'힐스테이트 과천 디센트로 2차','B_14092':'힐스테이트 과천 디센트로 1차',
                 'B_12832':'금강공업 과천 사옥'}
        if key in aliases:info['architectureReview']['displayName']=aliases[key]
        if key in ('B_14091','B_14092'):
            info['architectureReview']['roofPhoto']='현대엔지니어링 준공 사진에서 중정과 상부 옥탑을 대조했다. 현행 위성영상의 공사 시점과 다르다.'
        # An official map unit, sales-plan number and legible field number
        # can be different; preserve all three with their own provenance.
        if key in {'B_'+str(i) for i in range(11954,11961)}:
            assert doc['unitConflict'] and doc['planUnit']!=info['unit'],key
        if key in gail35.BASE:
            info['roofReview']={'type':'geometry','note':'항공 지붕과 과거 사진 참고. 현행 거리 입면은 식별 보류.','limits':doc['limits']}
        if key=='B_12292':
            info['architectureReview']['courts']=urbanhub.COURTS
        if key=='B_11853':
            info['architectureReview']['drawingLevelsM']=doc['drawingLevelsM']
    for key,doc in {**roof_houses,**covers}.items():
        meta['buildings'][key]['roofReview']={
            'note':doc['note'],'limits':doc.get('limits','마감재 이음부 간격과 정확한 색상은 추정이다.'),
            'type':'geometry' if key in roof_houses else 'covering'}
    shops_checked=json.loads((src.parent/'verified-storefronts.json').read_text())
    for key,data in shops_checked.items():
        assert key not in detail
        detail[key]=data
    for key,data in detail.items():
        meta['buildings'][key]['observed']=data
materials = {}
for name,hexcolor in colors.items():
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = [((int(hexcolor[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4)] + [1]
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = m.diffuse_color
    m.roughness = .26 if name.startswith(('Pane','Pearl','Wave')) else .85
    bsdf.inputs['Roughness'].default_value = m.roughness
    materials[name] = m

# Each architectural component is parented to the original GIS building.
batches = defaultdict(lambda: ([],[]))
omit_fixture=False
def add(group, mat, vertices, faces=None, owner=''):
    # Consume the same RNG sequence even for trees and lamps on the old road.
    if omit_fixture and group in ('Trees','Lamps'):return
    points, cells = batches[owner,group,mat]
    first = len(points)
    points.extend(vertices)
    if faces is None:
        cells.append(tuple(range(first,len(points))))
    else:
        cells.extend(tuple(first+i for i in f) for f in faces)

for layer in street['overlays']:
    group, label = layer['name'].split('_',1)
    if real and label in linked:continue
    if real and label in ('B_13192','B_6359','B_12307','B_12091'): continue
    surface=layer['material']
    if real and group=='Roof' and label in roofs['sites']:
        surface=roofs['sites'][label]['finish']
    add(group, surface,layer['vertices'],layer['faces'],label if group=='Roof' else '')

def facade(key, b):
    h=b['height']
    if not h:
        return
    obj=bpy.data.objects[key]
    title=b['name']
    profile=(b['reference'] or {}).get('profile','')
    gabia=profile=='gabia'
    pearl=profile=='pearl'
    is_dtech=profile=='dtech'
    apt=b['bdType']=='02001'
    school=profile in ('school','brick','wide')
    office=not apt and not school and (h>24 or profile in ('glass','fins','wave','teal','retail','panelGlass'))
    count=b['floors'] or max(u['floors'] for u in b['units'])
    def component(group):
        return lambda mat,vertices,faces=None:add(group,mat,vertices,faces,key)
    skin=component('Facade')
    trims=component('Trim')
    if real and key in detail:
        if key in ('B_13192','B_12873','B_12307','B_12971'):planting.beds(key,component,obj.location)
        obj['observation']=detail[key]['note']
        if 'sign' in detail[key]:obj['observed_sign']=detail[key]['sign']
        if 'roof' in detail[key]:fieldwork.roof_detail(key,component,obj.location,h)
    if real and key in roofs['sites']:
        plan=roofs['sites'][key]
        if key in roof_levels.AT and (key not in roof_levels.PENDING or key in frontage):
            for zone in plan['zones']:
                level=roof_levels.AT[key](zone['x'],zone['y'])
                roof_parts.assemble(component('RoofStudy'),obj.location,level,[zone])
            b['roofEvidence']['levelsM']=list(roof_levels.LEVELS[key])
        elif key in dtech.SEAM_POINTS:
            for zone in plan['zones']:
                low=dtech.is_low(key,zone['x'],zone['y'])
                roof_parts.assemble(component('RoofStudy'),obj.location,dtech.LOW if low else h,[zone])
            b['roofEvidence'].update(podiumEstimateM=dtech.LOW,splitLine=dtech.SEAM_POINTS[key])
        elif key=='B_12307':
            for zone in plan['zones']:
                level=elevations.rfhic.LOW if zone['x']<elevations.rfhic.SPLIT else h
                roof_parts.assemble(component('RoofStudy'),obj.location,level,[zone])
            b['roofEvidence']['westPodiumEstimateM']=elevations.rfhic.LOW
        else:
            roof_parts.assemble(component('RoofStudy'),obj.location,h,plan['zones'])
        obj['roof_evidence']=plan['note']
        obj['roof_approximate']=True
        obj['roof_zone_count']=len(plan['zones'])
        obj['roof_naver']=b['maps']['naver']
        obj['roof_kakao']=b['maps']['kakao']
    elif real and key in ('B_13192','B_11211'):
        pass
    elif key in street['panels']:
        for site in street['panels'][key]:
            if real and key=='B_12873' and site[1]>obj.location.y+20: continue
            rooftop(component('Aerial'),site,h)
    elif not b['pitched']:
        for site in street['roof_sites'].get(key,[]):
            if site[-1]=='service':
                rooftop(component('Equipment'),site,h)
    obj['reference']=b['reference']['url'] if b['reference'] else 'GIS only'
    obj['profile']=profile or 'unverified'
    obj['roof_basis']=' / '.join(t['roofDetail'] for t in b['titles'])
    wallmat={'dark':'Graphite','brick':'Brick','whiteBrick':'PearlWhite',
             'beigeBrick':'Ivory','greyBrick':'Concrete','tealBase':'Frame',
             'amber':'PearlWhite','grid':'Frame','panel':'Building','band':'Frame'}.get(profile)
    if wallmat:
        obj.data.materials[0]=materials[wallmat]
    elif not office and not apt and not school:
        obj.data.materials[0]=materials['Concrete' if b['bdType'].startswith('17') else 'Building']
    walls=[f for f in obj.data.polygons if len(f.vertices)==4 and abs(f.normal.z)<.01]
    if not walls: return
    # Choose a long façade facing the street side of the viewer for the illustrative entry.
    observed=observations.get(key)
    # Bespoke fronts are applied after the legacy pass. Preserve its RNG
    # sequence for the rest of the district, also in the flat preview.
    if observed and (not observed['apply'] or observed['frontage']['type']=='custom'):
        observed=None
    if observed:
        azimuth=observed['bearing']
        entry=max(walls,key=lambda f:f.area*max(0,street_score(*[obj.data.vertices[i].co for i in f.vertices[:2]],f.normal,azimuth)[0])**3)
        obj['street_observation']=observed['noteText']
        obj['street_walls']=0
        obj['profile']='street_'+observed['frontage']['pattern']
        obj['street_status']=observed['status']
        obj['street_naver']=observed['naver']
        obj['street_kakao']=observed['kakao']
        obj['street_bearing']=azimuth
        obj['street_sources']=' / '.join(str(observed.get(k,'')) for k in ('n','k'))
    else:
        entry=max(walls,key=lambda f:f.area*(1.2-.7*f.normal.y))
    if real and key=='B_6359':
        fieldwork.garden_terrace(obj,component,h)
        return
    if real and key=='B_13192':
        fieldwork.inno(obj,component,h)
        return
    if real and profile in ('greyBrick','whiteBrick'):
        obj.data.materials[0]=materials['DarkBrick' if profile=='greyBrick' else 'WhiteBrick']
    # Read wall frames first; cutting the roof changes Blender polygon indices.
    frames=[(obj.matrix_world@obj.data.vertices[f.vertices[0]].co,
             obj.matrix_world@obj.data.vertices[f.vertices[1]].co,
             f.index==entry.index,f.normal.copy()) for f in walls]
    if real and key=='B_12091':kotiti_court.build(obj,component,h)
    if real and key=='B_12307':elevations.rfhic.lower_wing(obj,component)
    if real and key in house_roofs.KEYS:
        h=house_roofs.build(obj,h,component)
        obj['roof_note']=roof_houses[key]['note']
    elif b['pitched'] and not (real and key in ('B_445','B_3550')):
        h=pitched_roof(obj,h,component('Roof'))
    side=sides.get(key) if real else None
    if side:
        obj['extra_view']=side['url']
        obj['extra_scope']=side['scope']
        obj['extra_walls']=0
    storey=h/count
    for a,v,is_entry,normal in frames:
        width=hypot(v.x-a.x,v.y-a.y)
        if width<1.25:
            continue
        dx,dy=(v.x-a.x)/width,(v.y-a.y)/width
        def point(x,z,out):
            return (a.x+dx*x+dy*out,a.y+dy*x-dx*out,z)
        def panel(mat,l,r,lo,hi,out=.045):
            if r<=l or hi<=lo: return
            skin(mat,[point(l,lo,out),point(r,lo,out),point(r,hi,out),point(l,hi,out)])
        def wall(x,y,z):
            return point(width*.5+x,z,-y)
        if real and key in detail:
            fieldwork.street_details(key,component,wall,width,h,is_entry,normal,(a+v)/2-obj.location)
        # Consume the same RNG sequence as the base model even on a replaced
        # wall, so unrelated buildings retain their previous materials.
        score=street_score(a,v,normal,azimuth)[0] if observed else 0
        replace=observed and (score>.74 or (is_entry and score>.3))
        mid=(a+v)/2-obj.location
        extra=side and elevations.applies(side['style'],normal,width,mid)
        own=real and observed and observed['frontage']['type']=='houseStudy'
        if own:replace=house_studies.applies(key,normal,width,mid)
        store=real and key in shops_checked
        if store:replace=verified_storefronts.applies(key,normal,width,mid)
        if extra or replace:
            existing={k:(len(pts),len(faces)) for k,(pts,faces) in batches.items() if k[0]==key}
        try:
            if gabia:
                campus_wall(skin,trims,wall,width,h,(a.x+v.x)/2-obj.location.x,(a.y+v.y)/2-obj.location.y,normal)
                continue
            if is_entry and width>=5.6 and h>3:
                entrance(component('Entry'),wall,width,storey,office)
            if width>2 and not b['pitched']:
                # Return faces at the parapet and the base give correct grazing shadows.
                block(trims,'Frame',wall,-width/2,width/2,-.17,.15,h-.22,h+.10)
                panel('Concrete',0,width,.04,.28,.16)
            if school:
                bays=max(1,round(width/3.5))
                for floor in range(count):
                    z=floor*storey
                    for j in range(bays):
                        x=j*width/bays
                        x1=(j+1)*width/bays
                        color=('Green','Yellow','Brick','Frame')[(j+floor)%4]
                        panel('Frame' if profile=='wide' else color,x+.14,x1-.14,z+.61,z+storey-.36,.058)
                        panel('Pane1',x+.29,x1-.29,z+.78,z+storey-.53,.09)
                        panel('Steel',(x+x1)/2-.04,(x+x1)/2+.04,z+.78,z+storey-.53,.12)
                continue
            if office:
                if profile=='wave' and width>=3:
                    flowing_fins(trims,wall,width,storey,h,1.08,abs(a.x)/25)
                panel('Pearl' if pearl else 'Steel',0,width,0,h-.25,.035)
                bays=max(1,round(width/(1.65 if gabia else 2.2)))
                w=width/bays
                tone=rng.choice([0,1,1,2])
                stripes=[rng.choice([0,0,0,0,1,-1]) for _ in range(bays)]
                for floor in range(count):
                    z=floor*storey
                    bottom=z+storey*(.06 if floor==0 else .15)
                    top=z+storey*.92
                    for j in range(bays):
                        # Bands of reflected daylight and darker, irregular interior blinds.
                        tint=0 if floor<count*.35 else (1 if floor<count*.78 else 2)
                        if rng.random()<.21: tint=tone
                        if pearl: tint=3 if floor<count*.65 else 0
                        glass='Pane'+str(max(0,min(3,tint+stripes[j])))
                        if profile=='teal' or (profile=='tealBase' and floor<4):
                            glass='Teal' if (j+floor)%4 else 'Pane0'
                        if profile in ('columns','tealBase','podium') and floor<3 and j%2==0:
                            panel('Frame',j*w,j*w+.38,z,z+storey,.24)
                        if profile=='panelGlass':
                            panel('Alu',j*w,j*w+.18,z,z+storey,.19)
                        panel(glass,j*w+.055,(j+1)*w-.055,bottom,top,.075)
                        if pearl:
                            t=(.5+.5*sin(j*.37+floor*.53))
                            panel('Wave',j*w+.18,j*w+.32,bottom,bottom+(top-bottom)*(.16+.83*t),.105)
                    panel('Frame' if is_dtech or gabia else 'Concrete',0,width,z+storey*.93,z+storey-.02,.12)
                    if width>4 and (is_dtech or gabia or floor%3==0):
                        block(trims,'Frame' if not pearl else 'Steel',wall,-width/2,width/2,-.29,-.03,
                              z+storey-.19,z+storey-.04)
                    if floor==0:
                        panel('Shade',0,width,0,.29,.15)
                for j in range(bays+1):
                    x=min(width-.08,max(.08,j*w))
                    if profile=='fins' or (is_dtech and j%2==0):
                        # White fins have a projecting return face to catch side light.
                        low=storey if gabia else .3
                        panel('Frame',x-.125,x+.125,low,h-.15,.65)
                        for sign in (-1,1):
                            xx=x+sign*.125
                            pts=[point(xx,low,.075),point(xx,low,.65),point(xx,h-.15,.65),point(xx,h-.15,.075)]
                            trims('Frame',pts if sign>0 else pts[::-1])
                    elif not pearl and j%4==0:
                        panel('Concrete',x-.075,x+.075,storey,h-.22,.13)
            else:
                if width<2 or (apt and width<3.1):
                    continue
                bays=max(1,round(width/(3.35 if apt else 3.05)))
                if profile=='beigeBrick' and 8.5<width<11:
                    bays=3
                w=width/bays
                if apt and width>8:
                    panel('Concrete',0,.55,0,h-.2)
                    panel('Concrete',width-.55,width,0,h-.2)
                for j in range(bays):
                    l,r=j*w+w*.14,(j+1)*w-w*.14
                    if profile=='amber' and j%5==1:
                        panel('Ochre',l-.2,r+.2,0,h-.3,.035)
                    elif profile=='greyBrick' and j%2==0:
                        for m in range(int(h/.21)):
                            x=r+.04+.12*(m%2)
                            panel('Alu',x,x+.13,m*.21,m*.21+.095,.125)
                    elif apt and j%5==2:
                        panel('Concrete',l-.18,r+.18,0,h-.35,.035)
                    for floor in range(count):
                        z=floor*storey
                        if profile=='band':
                            panel('Graphite',j*w,(j+1)*w,z+.02,z+.46,.083)
                        if profile=='dark':
                            panel('Frame',j*w,j*w+.23,z,z+storey,.08)
                            panel('Frame',j*w,(j+1)*w,z,z+.18,.08)
                        if profile=='whiteBrick':
                            panel('Steel',j*w,(j+1)*w,z+.7,z+storey-.5,.06)
                        low,high=z+storey*(.21 if apt else .26),z+storey*.84
                        if profile in ('greyBrick','beigeBrick','whiteBrick'):
                            for row in range(1,int(storey/.14)):
                                base=z+.14*row
                                panel('Ivory' if profile!='beigeBrick' else 'Sand',j*w,(j+1)*w,base,base+.012,.018)
                        if profile=='beigeBrick' and j!=bays//2 and floor in (1,2):
                            low=z+storey*.49
                        if not apt and b['bdType'].startswith('17') and j%2==1: continue
                        panel(rng.choice(['Pane0','Pane1','Pane2','Pane1','Pane3']),l,r,low,high,.09)
                        if not apt:
                            casing(trims,point,l,r,low,high,profile)
                        if apt and w>2.5:
                            panel('Frame',(l+r)/2-.055,(l+r)/2+.055,low,high,.135)
                        if apt and w>2.6 and j%3==0:
                            # Projecting concrete sill, recessed spandrel, and two metal rails.
                            add('Trim','Frame',[point(l-.1,low,.04),point(l-.1,low,.41),
                                point(r+.1,low,.41),point(r+.1,low,.04)],owner=key)
                            panel('Concrete',l-.1,r+.1,low-.11,low,.41)
                            panel('Steel',l-.12,r+.12,low+.33,low+.39,.38)
                            panel('Steel',l-.12,r+.12,low+.69,low+.74,.38)
                    if count>2:
                        panel('Steel' if apt else 'Concrete',l,r,.12,min(storey*.45,.9),.15)
        finally:
            if extra or replace:
                for k,(pts,faces) in list(batches.items()):
                    if k[0]!=key: continue
                    nv,nf=existing.get(k,(0,0))
                    del pts[nv:]
                    del faces[nf:]
                if extra:
                    elevations.Bay(key,component,wall,width,h,count,normal,mid).render(side)
                    obj['extra_walls']+=1
                elif store:
                    assert verified_storefronts.facade(key,component,wall,width,h,count,normal,mid)
                elif own:
                    assert house_studies.facade(key,component,wall,width,h,count,normal,mid)
                elif real and key=='B_12096':
                    fieldwork.park_view(skin,trims,wall,width,h)
                else:
                    elevation(observed,skin,trims,wall,width,count,h,is_entry,real)
                if replace:obj['street_walls']+=1
    if side:
        assert obj['extra_walls']>0,key
        if side.get('sign'):
            assert any(k[0]==key and k[1]=='Sign' and len(v[1])>0 for k,v in batches.items()), key
    if observed and obj['street_walls']==0:
        raise ValueError(f'No eligible street front: {key}')

for key,building in meta['buildings'].items():
    if key in linked:
        # The three previously flat sites have their own measured-height
        # assemblies. Hold the original random sequence for all neighbours.
        if not real:
            state=rng.getstate()
            facade(key,building)
            rng.setstate(state)
        continue
    # New permit links should not perturb procedural trees or neighbours.
    if key in ('B_14332','B_14272'):
        state=rng.getstate()
        facade(key,building)
        rng.setstate(state)
    else:
        facade(key,building)

def stem(group,mat,x,y,z,h,r):
    sides=5
    pts=[(x+rad*cos(i*2*pi/sides), y+rad*sin(i*2*pi/sides), base)
         for base,rad in [(z,r),(z+h,r*.7)] for i in range(sides)]
    add(group,mat,pts,[(i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides)])

def crown(group,x,y,z,r,tall,color):
    phase=rng.random()*pi
    points=[(x,y,z-tall)]
    for i in range(10):
        ang=phase+i*pi/5
        radius=r*rng.uniform(.79,1.09)
        points.append((x+cos(ang)*radius,y+sin(ang)*radius,z+tall*((i%2-.5)*.94+rng.uniform(-.13,.13))))
    points.append((x+.12*r,y-.09*r,z+tall))
    cells=[]
    for i in range(0,10,2):
        a,b,c,d=[1+(i+j)%10 for j in range(4)]
        cells.extend([(0,c,a),(a,c,b),(b,c,d),(b,d,11)])
    add(group,'Light' if group=='Lamps' else 'Leaf'+str(color),points,cells)

for t in street['trees']:
    omit_fixture=omitted('trees',t)
    x,y=t['xy']
    h=rng.uniform(5.4,8.7)
    stem('Trees','Bark',x,y,-.1,h*.7,.17)
    if real:
        for j in range(8):
            a=2.39996*j+x
            radius=h*(.17 if j<6 else .065)
            crown('Trees',x+radius*cos(a),y+radius*sin(a),h*(.58+.048*j),
                  h*rng.uniform(.138,.187),h*rng.uniform(.16,.22),rng.choice([0,1,1,2,3,4]))
        continue
    crown('Trees',x,y,h*.68,h*.313,h*.39,rng.choice([0,1,1,2,3,4]))
    crown('Trees',x+.17*h,y-.12*h,h*.69,h*.19,h*.25,rng.choice([1,2,3]))
for t in street['lamps']:
    omit_fixture=omitted('lamps',t)
    x,y=t['xy']
    stem('Lamps','Lamp',x,y,-.1,8.3,.115)
    crown('Lamps',x,y,8.21,.43,.2,0)

omit_fixture=False
# A continuous vegetation texture made of interlocking crowns, clipped to wooded lots.
# These are a visual surface, not surveyed individual tree locations.
def inside(x,y,ring):
    state=False
    for (ax,ay),(bx,by) in zip(ring,ring[1:]):
        if (ay>y)!=(by>y) and x<(bx-ax)*(y-ay)/(by-ay)+ax:
            state=not state
    return state
for patch in street['canopy']:
    rings=json.loads(patch)['coordinates']
    xs,ys=zip(*rings[0])
    for ix in range(int(min(xs)),int(max(xs)),9):
        for iy in range(int(min(ys)),int(max(ys)),9):
            x,y=ix+rng.uniform(-3.5,3.5),iy+rng.uniform(-3.5,3.5)
            if inside(x,y,rings[0]) and not any(inside(x,y,r) for r in rings[1:]):
                radius=rng.uniform(4.8,8.1)
                crown('Canopy',x,y,radius*.75,radius,radius*rng.uniform(.66,1.23),rng.choice([0,0,1,1,2,3,4]))

if real:
    fieldwork.glazing(batches,add)
    revisions.apply(studies,meta,observations,batches,add)
    def parts(layer):
        return lambda mat,verts,faces=None:add(layer,mat,verts,faces,key)
    for key in dtech.SEAM_POINTS:
        obj=bpy.data.objects[key]
        dtech.build(obj,parts,meta['buildings'][key]['height'],batches)
    for key,build in (('B_3550',bori.build),('B_445',curved_house.build),
                      ('B_11272',smartk.build),('B_11853',sangsang.build),
                      ('B_12292',urbanhub.build),('B_12412',megazone.build),
                      ('B_11711',jw.build),(prism.ONE,prism.build),(prism.TWO,prism.build),
                      ('B_1952',schur310.build),('B_494',gail_hall.build),('B_13831',magil25.build),
                      ('B_431',gail35.build),('B_432',gail35.build),
                      *((f'B_{i}',grandrev.build) for i in (*range(11954,11961),13031)),
                      *((f'B_{i}',lecento.build) for i in range(11691,11697)),
                      *((f'B_{i}',business_street.build) for i in (12811,12832,13591)),
                      ('B_14091',gwacheon_gate.build),('B_14092',gwacheon_gate.build),*recent.items(),*frontage.items()):
        obj=bpy.data.objects[key]
        b=meta['buildings'][key]
        build(obj,parts,b['height'],batches)
        if key in linked|{'B_14332','B_14272'}:
            record=observations[key]
            assert record['apply'] and obj.get('street_walls',0)>0,key
            obj['reference']=documents[key]['url']
            obj['observation']=detail[key]['note']
            obj['roof_basis']=' / '.join(t['roofDetail'] for t in b['titles'])
            obj['street_sources']=record['n']+' / '+record['k']
            obj['street_observation']=record['noteText']
            for field in ('naver','kakao','bearing','status'):
                obj['street_'+field]=record[field]
        if key=='B_445':
            r=observations[key]
            for prop,field in (('observation','noteText'),('kakao','kakao'),('naver','naver'),
                               ('status','status'),('bearing','bearing')):
                obj['street_'+prop]=r[field]
            obj['roof_note']=r['noteText']
        else:
            obj['design_reference']=documents[key]['url']
            obj['observation_limits']=documents[key]['limits']
            obj['observed_sign']=documents[key]['sign']
            provenance=b['architectureReview']
            for name in ('fieldUnit','planUnit','planFloors','unitConflict','displayName'):
                if provenance.get(name):obj[name]=provenance[name]
        obj['roof_approximate']=True
    for key,record in covers.items():
        coverings.apply(bpy.data.objects[key],parts,batches,record)
    removed=canopy.exclude_cover(batches,street)
    print('Removed procedural crowns over cover',removed)
    terrain=json.loads((src/'terrain.json').read_text())
    trimmed=canopy.exclude_waterways(batches,json.loads((src.parent/'waterways.json').read_text()))
    print('Stream buffer crown exclusions',trimmed)
    ground.conform(terrain,meta,batches,add)
    # Site-specific aggregate instead of pavement seams on the riverbed.
    batches['','River','Riverbed']=batches.pop(('', 'River','Stone'))
    batches['','River','Riprap']=batches.pop(('', 'River','Curb'))
    signals.build(terrain['signals'],add)
    details=river_parts.build(terrain['riverside'],add)
    print('Riverside',details)
    meta['publicRealm']=dict(riverside=details,riverCrownExclusions=trimmed,
        signals=len(terrain['signals']),observedJunctions=len(street['traffic']['centers']),
        markedCrossings=len(street['crossings']),estimatedCrossings=len(street['traffic']['crossings']))
    if draft and draft.spec['bankGrowth']:
        meta['publicRealm']['bankGrowth']=bank_growth.build(terrain,add)
    import courtyard
    garden=json.loads((src/'gardens.json').read_text())
    courtyard.install(garden,add)
    meta['publicRealm']['gardens']=garden['summary']
    bpy.data.texts['map.json'].clear()
    bpy.data.texts['map.json'].write(json.dumps(meta,ensure_ascii=False))
for (owner,group,mat),(verts,faces) in batches.items():
    if not faces: continue
    label=(owner+'_' if owner else '')+group+'_'+mat
    data=bpy.data.meshes.new(label)
    data.from_pydata(verts,[],faces)
    data.update()
    data.materials.append(materials[mat])
    col=bpy.data.collections.get('Day_'+group) or bpy.data.collections.new('Day_'+group)
    if not col.users:
        scene.collection.children.link(col)
    o=bpy.data.objects.new(label,data)
    o['layer']='Riverside' if group=='BankGrowth' else group
    col.objects.link(o)
    # Vectorized dominant-axis projection for FBX tangent generation.
    uv=data.uv_layers.new()
    normals=np.empty(len(faces)*3,dtype=np.float32)
    data.polygons.foreach_get('normal',normals)
    skip=np.repeat(np.abs(normals.reshape((-1,3))).argmax(axis=1),[len(f) for f in faces])
    indices=np.empty(len(data.loops),dtype=np.int32)
    data.loops.foreach_get('vertex_index',indices)
    co=np.array(verts,dtype=np.float32)[indices]
    uv.data.foreach_set('uv',(co[np.arange(3)!=skip[:,None]]/10).ravel())
    if mat.startswith('Leaf'):
        data.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    if group in ('Entry','Equipment'):
        o.hide_render=True
        o.hide_set(True)
    if owner:
        parent=bpy.data.objects[owner]
        o['buildingId']=owner
        o.parent=parent
        o.location=(-parent.location.x,-parent.location.y,0)
    else:
        print(label,len(faces))

stats={k:sum(not omitted(k,t) for t in street[k]) for k in ('trees','lamps')}
stats['crossings']=len(street['crossings'])+len(street['traffic']['crossings'])
stats['signals']=len(street['traffic']['sites'])
style=dict(counts=stats,colors=colors)
if real:
    style['surfaces']=surfaces.apply(materials,scene)
    river_parts.fit_uv(scene)
    style['environment']='turning_area_1k.hdr'
    style['terrain']=meta['terrain']
bpy.data.texts.new('daylight.json').write(json.dumps(style))
if draft:
    draft.write(meta)
else:
    dest=root/'generated'/('Gwacheon-Real.blend' if real else 'Gwacheon-Day.blend')
    dest.parent.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
