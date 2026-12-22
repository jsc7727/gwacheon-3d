"""Sample visible ground before ground.conform anchors the rigid buildings."""
from functools import lru_cache
import json
from pathlib import Path

import numpy as np


@lru_cache(maxsize=1)
def _surfaces():
    """Store triangle bounds once for all storefronts in this Blender run."""
    root = Path(__file__).resolve().parents[2]/'packages/gis/generated'
    terrain = json.loads((root/'terrain.json').read_text())
    gardens = json.loads((root/'gardens.json').read_text())
    layers = terrain['layers']
    # Z already includes each decal's offset. Do not apply the offset to
    # the terrain grid again, or use the walker/capsule clearance as paving.
    names = {'Ground','Roads','RoadWidths','Forest','Park','Water'}
    patches = [mesh for name,mesh in layers.items() if name in names or
               name.startswith(('Road_','Width_','Garden_','River_','Highway_'))]
    for mat,mesh in gardens['layers'].items():
        patches.append(gardens['gardenSurface'] if mat=='Aqua' else mesh)
    tris = np.concatenate([np.asarray(v,dtype=np.float32)[f] for v,f in patches if len(f)])
    xy = tris[:,:,:2]
    return (np.asarray(terrain['grid']),terrain['origin'],terrain['step'],
            tris,xy.min(axis=1),xy.max(axis=1))


class Pavement:
    """Pavement(obj)(east, north) returns local Z relative to the GIS plinth.

    Pass district coordinates including obj.location.xy, before ground.conform.
    The floor remains fixed. Positive offsets are clipped to zero by default.
    """
    def __init__(self,obj,margin=8.):
        from mathutils.bvhtree import BVHTree
        grid,origin,step,tris,low,high = _surfaces()
        v = np.asarray([tuple(p.co+obj.location) for p in obj.data.vertices])
        edges = {tuple(sorted(e)) for f in obj.data.polygons if abs(f.normal.z)<.02
                 for e in f.edge_keys if all(v[i,2]<.01 for i in e)}
        assert edges, (obj.name,'missing grade boundary')
        # Reproduce the exact 31 perimeter samples from ground.conform.
        a,b = v[list(edges),:2].transpose(1,0,2)
        points = np.linspace(a,b,31).reshape(-1,2)
        u,w = ((points-origin)/step).T
        i = u.astype(int).clip(0,grid.shape[1]-2)
        j = w.astype(int).clip(0,grid.shape[0]-2)
        x,y = np.clip(u-i,0,1),np.clip(w-j,0,1)
        z = ((1-np.maximum(x,y))*grid[j,i]+np.minimum(x,y)*grid[j+1,i+1]+
             np.maximum(x-y,0)*grid[j,i+1]+np.maximum(y-x,0)*grid[j+1,i])
        self.base = float(z.max())
        keep = ((low<=points.max(axis=0)+margin)&(high>=points.min(axis=0)-margin)).all(axis=1)
        local = tris[keep].reshape(-1,3)
        self.top = float(local[:,2].max())+1
        self.tree = BVHTree.FromPolygons(local.tolist(),np.arange(len(local)).reshape(-1,3).tolist(),
                                         all_triangles=True)

    def __call__(self,east,north,*,clip=True):
        point = self.tree.ray_cast((east,north,self.top),(0,0,-1))[0]
        if point is None:
            raise ValueError(f'No ground triangle at {east:.3f}, {north:.3f}')
        z = float(point.z)-self.base
        return min(z,0.) if clip else z
