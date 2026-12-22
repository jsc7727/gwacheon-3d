"""Apply a reviewed set of building assemblies to a copy of the editable city.

blender -b Gwacheon-Real.blend --python-exit-code 1 --python review_buildings.py -- B_... B_...
Use --new-heights to admit the three specifically linked register records.
Add --base when applying them to the flat GIS master before running realism.
Never overwrite the scene being edited. The candidate is produced by pnpm realism.
"""
import bpy
from pathlib import Path
import json
import sys
from collections import defaultdict

root=Path(__file__).resolve().parent
source=root/'generated/Gwacheon-Real.blend'
dest=root/'generated/Reviewed.blend'
scene=bpy.context.scene
assert Path(bpy.data.filepath).resolve() not in (source,dest)
args=sys.argv[sys.argv.index('--')+1:]
batch=None
if '--queue' in args:
    sys.path.insert(0,str(root))
    from review_status import approved_source
    pos=args.index('--queue')
    batch=args[pos+1]
    del args[pos:pos+2]
    if any(a.startswith('--') and a!='--bank-growth' for a in args):
        raise ValueError('Queued frontages are transferred separately from terrain and landscaping')
    selected_ids=set(args)-{'--bank-growth'}
    if selected_ids:
        source=approved_source(batch,selected_ids)
    elif '--bank-growth' in args:
        from review_status import current, batches, read
        spec=batches()[batch]
        assert spec['bankGrowth']
        candidate=next(current(batch,spec,True))['folder']
        decision=read(candidate/'bank-review.json')
        assert decision['districtSHA256']==read(candidate/'queue.json')['districtSHA256']
        assert decision['status']=='approved' and decision['note'].strip()
        from draft_queue import sha
        for view in ('galhyeon-august','jebiul-august','galhyeon-bridge'):
            assert sha(candidate/'renders'/'banks'/(view+'.png'))==decision['renders'][view]
        source=candidate/'district.blend'
    else:raise ValueError('Select approved building IDs or --bank-growth')
    if selected_ids and '--bank-growth' in args:
        raise ValueError('Transfer bank vegetation separately from building work')
    dest=root/'generated'/('Reviewed-'+batch+('-banks' if not selected_ids else '')+'.blend')
    if dest.exists() or Path(bpy.data.filepath).resolve()==source:
        raise ValueError('Move the earlier reviewed copy or use a different input file')
selected=set(args)
landscape=set()
plant_banks='--bank-growth' in selected
if plant_banks:selected.remove('--bank-growth')
gardens='--gardens' in selected
if gardens:selected.remove('--gardens')
infra='--infrastructure' in selected
if infra:
    selected.remove('--infrastructure')
    landscape.update({'Ground','Roads','Water','Forest','Park'})
palette='--residential' in selected
if palette:
    selected.remove('--residential')
    assert any(k.startswith('B_1169') for k in selected)
permits='--permits' in selected
if permits:selected.remove('--permits')
migrate='--new-heights' in selected
base='--base' in selected
if base:
    assert migrate or infra or permits
    selected.remove('--base')
    source=root/'generated/Gwacheon.blend'
    dest=root/'generated/Reviewed-Base.blend'
    assert Path(bpy.data.filepath).resolve() not in (source,dest)
links={}
if permits:
    assert not migrate and not infra
    review=json.loads((root/'../../packages/gis/permit-review.json').read_text())
    links=review['links']
    assert review['applied'] and set(links)=={'B_14332','B_14272'} and set(links)<=selected
    if base:assert selected==set(links)
    gis=json.loads((root/'../../packages/gis/generated/map.json').read_text())['buildings']
if migrate:
    selected.remove('--new-heights')
    review=json.loads((root/'../../packages/gis/height-review.json').read_text())
    links=review['candidates']
    assert review['applied'] and selected==set(review['candidates'])=={'B_1952','B_494','B_13831'}
    gis=json.loads((root/'../../packages/gis/generated/map.json').read_text())['buildings']
if '--road-cover' in selected:
    selected.remove('--road-cover')
    landscape={f'Canopy_Leaf{i}' for i in range(5)}|{'Road_Dash','Road_Stripe','Width_Dash','Width_Stripe'}
if '--court-ground' in selected:
    selected.remove('--court-ground')
    assert 'B_12292' in selected
    landscape.update({'Ground','RoadWidths','Width_Curb','Width_Stripe',
                      'Garden_Plaza','Garden_Lawn','Garden_Walk'})
old=bpy.data.texts['map.json']
meta=json.loads(old.as_string())
buildings=meta['buildings']
assert (plant_banks or gardens or selected or (base and infra)) and selected<=buildings.keys()
masters={k:bpy.data.objects[k] for k in selected}
mats={m.name:m for m in bpy.data.materials}
remove=[o for o in scene.objects if o.get('buildingId') in selected]
with bpy.data.libraries.load(str(source),link=False) as (lib,loaded):
    if plant_banks:
        assert not base and not infra
        landscape.update(n for n in lib.objects if n.startswith('BankGrowth_'))
        assert landscape and all(o.name in landscape for o in scene.objects if o.name.startswith('BankGrowth_'))
    if gardens:
        assert not base and not infra and not selected
        landscape.update(n for n in lib.objects if n.startswith(('GardenGround_','GardenParts_','Grove_')))
        assert landscape and all(o.name in landscape for o in scene.objects if o.get('layer') in ('GardenGround','GardenParts','Grove'))
    if infra and not base:
        landscape.update(n for n in lib.objects if n.startswith(('Road_','Width_','Garden_','River_','Signals_','Riverside_','Canopy_','Trees_','Lamps_')))
    names=[name for name in lib.objects if name in landscape or '_'.join(name.split('_')[:2]) in selected]
    loaded.objects=names[:]
    loaded.texts=['map.json','daylight.json'] if (infra or palette) and not base else ['map.json']
proposed=json.loads(loaded.texts[0].as_string())
if batch:
    # Each independent draft is based on the same city snapshot. Another
    # batch may already have been merged. Never copy its old metadata back.
    assert all(name in selected or name in landscape or o.get('buildingId') in selected for name,o in zip(names,loaded.objects))
    for data in (meta,proposed):
        assert 'publicRealm' in data
    incoming_realm=dict(proposed['publicRealm'])
    current_realm=dict(meta['publicRealm'])
    for realm in (incoming_realm,current_realm):
        realm.pop('bankGrowth',None)
    assert incoming_realm==current_realm
    if not plant_banks:proposed['publicRealm']=meta['publicRealm']
if plant_banks:
    meta['publicRealm']['bankGrowth']=proposed['publicRealm']['bankGrowth']
if gardens:
    meta['publicRealm']['gardens']=proposed['publicRealm']['gardens']
if palette:
    assert not infra and not base
    current_style=bpy.data.texts['daylight.json']
    old_palette=json.loads(current_style.as_string())
    new_palette=json.loads(loaded.texts[1].as_string())
    for group in ('colors','surfaces'):
        assert set(new_palette[group])-set(old_palette[group])=={'DesianRose'}
        old_palette[group]['DesianRose']=new_palette[group]['DesianRose']
    current_style.clear()
    current_style.write(json.dumps(old_palette))
    bpy.data.texts.remove(loaded.texts[1])
if infra:
    assert proposed['roadRepair']['addedParts']>0
    meta['roadRepair']=proposed['roadRepair']
    if not base:
        meta['publicRealm']=proposed['publicRealm']
        style=bpy.data.texts['daylight.json']
        style.clear()
        style.write(loaded.texts[1].as_string())
        bpy.data.texts.remove(loaded.texts[1])
        # Water is no longer a filled cyan parcel. Retain this material's
        # identity so it still responds to the existing layer visibility.
        tint='436667'
        water=mats['Water']
        water.diffuse_color=[((int(tint[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4)]+[1.]
        water.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=water.diffuse_color
assert {k:v for k,v in proposed.items() if k!='buildings'}=={k:v for k,v in meta.items() if k!='buildings'}
assert proposed['buildings'].keys()==buildings.keys()
for key,b in proposed['buildings'].items():
    if permits and not base and b.get('architectureReview',{}).get('districtStudy')=='2026-12-district':
        buildings[key]['architectureReview']['districtStudy']='2026-12-district'
    if key in links:
        old_b=buildings[key]
        expected=links[key]['register']
        if permits:
            assert old_b['floors']==b['mapFloors']==1
            assert b['approvalDate']==links[key]['city']['record']['approvedOn']
        assert old_b['height'] is None and old_b['register'] is None
        assert all(old_b[field]==b[field] for field in ('area','name','unit','address','centroid','bdType','maps'))
        assert all(b[field]==v for field,v in gis[key].items())
        assert b['height']==float(expected['heightM']) and b['register']==expected['id']
        assert b['floors']==int(expected['floors'])
        buildings[key]=b
        continue
    for field in ('height','area','floors','register','centroid','address','name')+(() if base else ('groundM',)):
        assert b[field]==buildings[key][field],(key,field,b[field],buildings[key][field])
    if key not in selected:
        if not batch:assert buildings[key]==b,key
    else:buildings[key]=b
old.clear()
old.write(json.dumps(meta,ensure_ascii=False))
bpy.data.texts.remove(loaded.texts[0])
incoming=dict(zip(names,loaded.objects))
assert all(incoming.values())
for key,ob in masters.items():
    new=incoming[key]
    if key in links:
        assert max(abs(v.co.z) for v in ob.data.vertices)<.001
        assert (new.location.xy-ob.location.xy).length<.001 and new.get('register')==buildings[key]['register']
        assert len(ob.users_collection)==1 and ob.users_collection[0].name=='Footprint'
        assert abs(new.location.z-(0 if base else buildings[key]['groundM']-meta['terrain']['datumM']))<.001
        bpy.data.collections['Footprint'].objects.unlink(ob)
        bpy.data.collections['Building'].objects.link(ob)
        ob.location.z=new.location.z
    assert (new.location-ob.location).length<.001
    assert max(abs(max(v.co.z for v in new.data.vertices)-buildings[key]['height']),abs(min(v.co.z for v in new.data.vertices)))<.001,key
    ob.data=new.data
    # Keep custom properties that only exist on the editable copy.
    for field in new.keys():ob[field]=new[field]
bpy.data.batch_remove(ids=remove)
groups=defaultdict(set)
for name,src in incoming.items():
    for index,mat in enumerate(src.data.materials):
        material_name=mat.name.split('.')[0]
        if infra and material_name in ('GoLight','StopLight','Riverbed','Riprap'):
            assert mat.name==material_name,mat.name
            mats[material_name]=mat
        if palette and material_name=='DesianRose':
            assert mat.name=='DesianRose'
            mats[material_name]=mat
        assert material_name in mats,(name,material_name)
        src.data.materials[index]=mats[material_name]
    if name in landscape:
        # New layers may not exist in the editable scene yet.
        if bpy.data.objects.get(name)==src:
            assert (plant_banks and name.startswith('BankGrowth_') and src.get('layer')=='Riverside') or (infra and src.get('layer') in ('Road','Width','River','Signals','Riverside')) or (
                gardens and src.get('layer') in ('GardenGround','GardenParts','Grove'))
            label='Day_'+src['layer']
            col=bpy.data.collections.get(label)
            if col is None:
                col=bpy.data.collections.new(label)
                scene.collection.children.link(col)
            col.objects.link(src)
            landscape.remove(name)
            continue
        current=bpy.data.objects[name]
        assert current.get('layer')==src.get('layer') and current.location==src.location,name
        current.data=src.data
        continue
    if name in masters:continue
    key=src['buildingId']
    assert src.parent==incoming[key]
    src.parent=masters[key]
    src.name=name
    src.data.name=name
    group=src['layer']
    col=bpy.data.collections.get('Day_'+group)
    if col is None:
        col=bpy.data.collections.new('Day_'+group)
        scene.collection.children.link(col)
    col.objects.link(src)
    if group in ('Equipment','Entry'):src.hide_set(True)
    groups[key].add(group)
for key,layers in groups.items():
    assert {'Foundation','Facade'}<=layers,key
    b=buildings[key]
    assert ('Sign' in layers)==bool(b.get('observed',{}).get('sign')),key
    assert ('RoofStudy' in layers)==(b.get('roofEvidence',{}).get('status')=='observed'),key
    assert ('Elevation' in layers)==bool(b.get('sideEvidence')),key
if base:
    assert not groups and set(incoming)==selected|landscape
else:
    assert set(groups)==selected
bpy.data.batch_remove(ids=[incoming[k] for k in (selected|landscape)])
bpy.context.view_layer.update()
assert all(bpy.data.objects[name].name==name for name in names)
print('Kept other city objects. Revised',len(selected),'assemblies with',len(names)-len(selected),'parts.')
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,copy=True)
