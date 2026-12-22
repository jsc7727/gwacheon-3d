"""Suggested views for later, one-building-at-a-time visual comparison."""
import ast
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess

from draft_queue import ROOT, batches

STREET=ROOT/'street_render.py'
PRIOR={
    'B_11211':['homeone-doors','homeone-entry','homeone-plaza','homeone-fin'],
    'B_11671':['terrace-shops','south-roofs'],
    'B_11831':['m-storefront','m-curtain','south-roofs'],
    'B_13131':['h7-west','h7-cu','h7-solar'],
    'B_12235':['eg-front','eg-ridge']
}
# Camera positions are review suggestions. They are never written to the GIS.
EXTRA={
 'B_13072':[['soho-glass','Ground',[-44,-137,2],[-23,-148,5],19,[-.8,.5,1.3]]],
 'B_12211':[['urban-shop','Ground',[26,-7,8],[48,-19,11],22,[-.8,.5,1.3]],
            ['urban-corner','Ground',[34,12,13],[48,-19,16],23,[-.5,.8,1.31]]],
 'B_13671':[['lane12-55','B_13671',[-2,-22,6],[0,-3,8],20,[.12,-1,1.3]]],
 'B_12456':[['daon-entrance','B_12456',[-10,-20,6],[0,-2,7],22,[-.3,-.88,1.34]],
            ['daon-side','B_12456',[15,-19,7],[0,-2,7],20,[.72,-.66,1.29]]],
 'B_12551':[['creation-west','Ground',[-551,300,34],[-477,342,32],25,[-.85,-.51,1.23]],
            ['creation-door','Ground',[-495,356,1.2],[-486.6,359.6,3.1],20,[-.87,-.45,1.23]],
            ['creation-garage','Ground',[-462,294,3.7],[-455,308,4],21,[-.7,-.9,1.2]]],
 'B_13171':[['iplex-corner','B_13171',[39,-69,5],[0,-5,20.7],26,[.42,-.83,1.37]],
            ['iplex-east','B_13171',[66,-18,6],[8,-1,19.5],23,[.84,-.36,1.3]],
            ['iplex-south','B_13171',[-21,-53,1.2],[-6,-17,7],26,[-.6,-.9,1.29]]],
 'B_13454':[['gf-entry','B_13454',[14.891,32.164,4],[10.111,16.424,4.9],22,[.40,.89,1.35]],
            ['gf-north','B_13454',[13.111,43.164,8],[5.011,16.354,7],21,[.40,.89,1.35]]],
 'B_12151':[['ksign-entry','B_12151',[22.2,4.9,3.1],[15.96,.27,3.57],17,[.87,.43,1.2]],
            ['ksign-north','B_12151',[-4.8,31.2,2.05],[-5.1,21.44,3.65],24,[.33,.84,1.23]]],
 'B_12732':[['etower-nw','B_12732',[-17,54,36],[0,9,35],14,[-.43,.89,1.2]],
            ['etower-front','B_12732',[-20,33,2.37],[-10,22,3.53],22,[-.26,.84,1.22]]],
 'B_12872':[['lane176','B_12872',[-7,-19,4],[0,-3,6],19,[-.38,-.84,1.3]]],
 'B_14196':[['lane178','B_14196',[-11,-18,3],[0,-1,6],19,[-.45,-.96,1.3]]]
}

def evidence(entry):
    module=entry['source']
    spec=batches()[entry['batch']]
    name=next(source for m,source,ids in spec['sources'] if m==module and entry['id'] in ids)
    path=entry['folder']/'sources'/(name+'-review.json')
    return path,json.loads(path.read_text())[entry['id']]

def suggested(entry):
    key=entry['id']
    _,doc=evidence(entry)
    if key in PRIOR:
        shots=next(ast.literal_eval(n.value) for n in ast.parse(STREET.read_text()).body
                   if isinstance(n,ast.Assign) and any(getattr(t,'id',None)=='shots' for t in n.targets))
        views=[[name,*shots[name]] for name in PRIOR[key]]
        views.extend(doc.get('reviewQueue',{}).get('views',[]))
    else:
        views=list(doc.get('reviewQueue',{}).get('views',[]))
        for view in EXTRA.get(key,[]):
            if all(view[0]!=v[0] for v in views):
                views.append(view)
    # Preserve the actual additional street/roof views used for this
    # revision, so a future comparison can revisit its inspection angles.
    used=entry['folder']/'renders'/key/'cameras.json'
    if used.exists():
        for name,spec in json.loads(used.read_text()).items():
            if all(len(v)!=6 or name!=v[0] for v in views) and not name.startswith(key+'-'):
                views.append([name,*spec])
    cameras={}
    for i,v in enumerate(views,1):
        if len(v)==5:v=[key+'-'+str(i),*v]
        name,anchor,eye,target,lens,light=v
        valid=(re.fullmatch(r'[-_a-zA-Z0-9]+',name) and name not in cameras and anchor in ('Ground',key)
               and 0<lens<300 and all(len(p)==3 and all(map(math.isfinite,p)) for p in [eye,target,light])
               and math.dist(eye,target)>.01)
        if not valid:raise ValueError(f'Invalid camera for {key}: {name}')
        cameras[name]=[anchor,eye,target,lens,light]
    if not cameras:raise ValueError(f'No camera for {key}')
    return cameras

def render_next(entry):
    key=entry['id']
    folder=entry['folder']
    out=folder/'renders'/key
    out.mkdir(parents=True,exist_ok=True)
    executable=os.environ.get('BLENDER') or shutil.which('blender') or '/Applications/Blender.app/Contents/MacOS/Blender'
    views=suggested(entry)
    trials=folder/'camera-trials'/key
    pending={n:v for n,v in views.items() if not (out/(n+'.png')).exists()
             and not (trials/(n+'.png')).exists()}
    if not pending:
        print(out)
        return
    (out/'cameras.json').write_text(json.dumps(views,indent=2)+'\n')
    # Use one scene for the angles of this building. Retain per-shot exposure
    # and tree installation for earlier studies with named lighting presets.
    if entry['batch'] not in ('20261216-next','20261216-south','20261216-street') and len(pending)>1:
        subprocess.run([executable,'--background','--disable-autoexec',str(folder/'district.blend'),
                        '--threads','6','--python-exit-code','1','--python',str(ROOT/'render_angles.py'),
                        '--',key,str(out),'1216','10',json.dumps(pending)],check=True)
        print(out)
        return
    for name,view in pending.items():
        subprocess.run([executable,'--background','--disable-autoexec',str(folder/'district.blend'),
                        '--threads','4','--python-exit-code','1','--python',str(STREET),
                        '--',name,'1216','10',str(out),json.dumps(view)],check=True)
    print(out)
