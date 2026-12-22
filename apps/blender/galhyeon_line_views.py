"""Render consecutive cameras against an isolated Galhyeon inspection scene."""
from pathlib import Path
import sys
import json
import runpy
import hashlib
import bpy
from mathutils import Vector

def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

file=Path(bpy.data.filepath)
folder=file.parent
src=Path(__file__).resolve().parent
args=sys.argv[sys.argv.index('--')+1:]
context=json.loads((folder/'context.json').read_text())
assert bpy.app.background and file.name=='Galhyeon-city.blend' and digest(file)==context['packedSHA256']
suns=[[.43,-.87,1.18],[-.37,.85,1.27],[-.4,-.86,1.31]]
views={
    'west-to-east':([138,-471,164],[-177,-225,7],38,0),
    'overpass':([-327,-440,204],[-186,-219,7],21,2),
    'p2-p5':([-401,-233,75],[-313,-145,6],31,2),
    'p8-p12':([-43,-171,86],[-78,-287,6],23,1),
    'j104':([-214.4,-252.4,-2.9],[-210,-203,4.7],18,0),
    'east-bank':([-11,-291,-3],[-32,-320,0],19,1),
    'p5-joint':([-252,-129,-2.9],[-276,-159,1],22,1),
    'p7-base':([-202.8,-203.6,-3.2],[-184.3,-218.7,2],19,0),
    'on-deck':([-243.28,-190.47,10.94],[-164.9,-241.55,12.13],20,0),
}
if context.get('span') in ('P2-A2','A1-A2','A1-A2-approach'):
    # Street camera horizontal positions are visual comparisons only.
    # Keep a separate view that exposes the missing bank below the upper wall.
    views.update({
        'east-approach':([50.8,-283.2,-3.51],[30,-343.14,6.16],31,1),
        'a2-bearing':([11.6,-338.4,7.26],[40.18,-349.19,9.33],21,1),
        'a2-wall':([43.32,-315.16,4.24],[40.19,-350.47,7.75],30,1),
        'a2-open-end':([90.21,-393.78,34.46],[26.75,-355.32,11.76],29,0),
        'a2-joint':([36.41,-348.36,13.91],[40.63,-347.69,12.78],21,2),
        'a2-deck':([18.41,-363.94,13.92],[30.27,-371.28,13.54],21,2),
        'j104-west':([-215.99,-161.93,-2.6],[-235.811,-176.218,1.04],20,1),
        'full-line':([-300.66,-503,218.76],[-161,-229,6],22,2),
    })
if context.get('span') in ('A1-A2','A1-A2-approach'):
    views.update({
        'a1-ground':([-393.2,-114.8,-4.23],[-387.4,-87.0,.9],18,0),
        'a1-close':([-387.2,-106.8,-3.46],[-395.2,-87.7,1.19],19,0),
        'a1-ramp':([-396.46,-102.12,3.94],[-415,-84,3.73],27,0),
        'a1-joint':([-412.72,-84.82,8.76],[-416.12,-84.31,7.77],22,2),
        'a1-open-end':([-476,-42.1,33.88],[-382.41,-91,5.32],31,1),
        'a1-p1-p2':([-435,-161,42],[-389,-90,4.81],29,0),
        'south-overview':([-473,-597,293],[-185,-217,8.2],28,0),
        'a2-blocks':([26.95,-328.61,5.29],[39.19,-351.11,7.56],53,1),
        'p6-paving':([-225.58,-176.1,-3.77],[-235.81,-176.22,-2.32],22,1),
        'p6-shoulder':([-221.02,-181.27,-2.87],[-236.32,-176.69,1.31],20,1),
        'high-district':([-381,-538,303],[-181,-223,5],23,0),
        'a1-interior':([-387.44,-94.8,9.53],[-316.22,-141.21,9.86],19,2),
    })
if context.get('span')=='A1-A2-approach':
    views.update({
        'north-bank':([-393.2,-114.8,-3.81],[-414,-82,1.16],23,0),
        'north-return':([-356.4,-50.8,-3.41],[-402,-66.5,.1],32,1),
        'north-above':([-454.31,-125.1,34.19],[-408.97,-74.49,3.12],32,0),
        'north-lanes':([-415.74,-57.02,8.7],[-399.88,-67.32,8.95],17,1),
        'south-bank':([50.8,-283.2,-2.77],[46.39,-349.21,2.75],40,1),
        'south-above':([96.3,-319.8,37.68],[38.6,-361.43,5.95],28,1),
        'south-lanes':([41.12,-375.51,14.11],[14.08,-358.37,14.28],20,2),
        'south-limit':([69.84,-421.6,12.67],[41.04,-372.16,5.36],31,0),
        'east-facing':([16.80889,-344.49216,-4.65922],[35.24032,-352.25633,5.52078],29,1),
        'east-wide':([2.6,-289.81,-3.91],[32.92,-350.19,4.9],28,1),
        'both-banks':([-399.6,-527.28,328.8],[-186.6,-213.2,5],21,0),
    })
dest=folder/'renders'
dest.mkdir(exist_ok=True)
manifest=dest/'cameras.json'
records=json.loads(manifest.read_text()) if manifest.exists() else {}
pending=[n for n in args or views if n not in records]
scene=bpy.context.scene
scene.render.use_persistent_data=True
for j,name in enumerate(pending):
    eye,target,lens,light_id=views[name]
    light=suns[light_id]
    config=['Ground',eye,target,lens,light]
    output=dest/(name+'.png')
    if output.exists():raise FileExistsError(output)
    if j==0:
        script=src/'street_render.py'
        sys.argv=[str(script),'--',name,'1350','10',str(dest),json.dumps(config)]
        state=runpy.run_path(str(script))
        cam,sun,sky=(state[k] for k in ('cam','sun','sky'))
    else:
        cam.location=Vector(eye)+bpy.data.objects['Ground'].location
        cam.rotation_euler=(Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=lens
        sun.rotation_euler=(-Vector(light)).to_track_quat('-Z','Y').to_euler()
        sky.sun_direction=Vector(light).normalized()
        scene.render.filepath=str(output)
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)
    records[name]={'view':config,'file':output.name,'sha256':digest(output),'city':context['packedSHA256']}
    manifest.write_text(json.dumps(records,indent=2)+'\n')
