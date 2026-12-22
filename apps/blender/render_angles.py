"""Render one draft from several viewpoints in sequence inside one Blender process.

Invoked on a disposable district copy by review_views. Cameras share the tree
detail setting and the original street_render lighting setup of the first frame.
No Blender file or review decision is written.
"""
import json
from pathlib import Path
import re
import runpy
import sys

import bpy
from mathutils import Vector


def render():
    key, output, width, samples, data = sys.argv[sys.argv.index('--')+1:]
    out=Path(output).resolve()
    views=json.loads(data)
    if not re.fullmatch('B_[0-9]+',key) or out.name!=key or not views:
        raise ValueError('Expected one building and a nonempty camera set')
    for name,spec in views.items():
        if not re.fullmatch('[-_a-zA-Z0-9]+',name) or spec[0] not in (key,'Ground'):
            raise ValueError(f'Unexpected view or building: {name}')
        if (out/(name+'.png')).exists():
            raise FileExistsError(name)
    scene=bpy.context.scene
    scene.render.use_persistent_data=True
    name,first=next(iter(views.items()))
    # The original setup, including its world, fog and daylight intensity, is
    # also used for the single-camera render path. Never edit a frozen recipe.
    script=Path(__file__).with_name('street_render.py')
    sys.argv=[str(script),'--',name,width,samples,str(out),json.dumps(first)]
    state=runpy.run_path(str(script))
    cam,sun,sky=(state[k] for k in ('cam','sun','sky'))
    for name,(anchor,eye,target,lens,light) in list(views.items())[1:]:
        cam.location=bpy.data.objects[anchor].location+Vector(eye)
        cam.rotation_euler=(Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=lens
        sun.rotation_euler=(-Vector(light)).to_track_quat('-Z','Y').to_euler()
        sky.sun_direction=Vector(light).normalized()
        scene.render.filepath=str(out/(name+'.png'))
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)
    for name in views:
        if not (out/(name+'.png')).is_file():
            raise RuntimeError('Missing render '+name)


if __name__=='__main__':
    render()
