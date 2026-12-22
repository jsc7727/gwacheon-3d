"""Extend only Ground in a copy after checking the previous surface.

blender -b Gwacheon-Real.blend --python-exit-code 1 --python ground_margin.py
"""
import json
from pathlib import Path
import sys
import bpy
import numpy as np

root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from surfaces import project

model=json.loads((root/'../../packages/gis/generated/terrain.json').read_text())
target=bpy.data.objects['Ground']
mesh=target.data
assert target.location.length<.0001 and not target.parent
style=json.loads(bpy.data.texts['daylight.json'].as_string())
assert style['terrain']==model['meta']
points,faces=model['layers']['Ground']
old_points=np.empty((len(mesh.vertices),3),dtype='f')
mesh.vertices.foreach_get('co',old_points.ravel())
projected=np.asarray(points,dtype='f')
assert set(map(tuple,old_points))<=set(map(tuple,projected))
old_faces=np.empty((len(mesh.polygons),3),dtype='i')
mesh.polygons.foreach_get('vertices',old_faces.ravel())
def triangles(coords,idx):
    return {tuple(sorted(map(tuple,t))) for t in coords[idx]}
assert triangles(old_points,old_faces)<=triangles(projected,np.asarray(faces))
print('Matched every original terrain triangle.',len(old_faces),'to',len(faces))
mesh.clear_geometry()
mesh.from_pydata(points,[],faces)
mesh.update()
project(mesh,style['surfaces']['Ground']['tileM'],target.location)
dest=root/'generated/Reviewed-Ground.blend'
assert Path(bpy.data.filepath).resolve()!=dest
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,copy=True)
