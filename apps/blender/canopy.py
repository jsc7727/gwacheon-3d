"""Trim procedural woodland after sampling, before ground.conform."""
from collections import Counter

import numpy as np


def _inside_cover(xy, cover):
    """Strict interior of the triangle union, including shared diagonals."""
    points = np.asarray(cover['vertices'], dtype=float)[:, :2]
    triangles = np.asarray(cover['faces'], dtype=int)
    edges = np.stack((triangles, np.roll(triangles, -1, axis=1)), axis=2)
    usage = Counter(tuple(sorted(pair)) for face in edges for pair in face)
    inside = np.zeros(len(xy), dtype=bool)
    outline = np.zeros_like(inside)
    x, y = xy.T
    for face in edges:
        a, b = points[face[:, 0]], points[face[:, 1]]
        dx, dy = (b-a).T
        side = dx[:, None]*(y-a[:, 1:2]) - dy[:, None]*(x-a[:, 0:1])
        hit = (side >= 0).all(axis=0) | (side <= 0).all(axis=0)
        inside |= hit
        for i, pair in enumerate(face):
            if usage[tuple(sorted(pair))] == 1:
                outline |= hit & (side[i] == 0)
    return inside & ~outline


def exclude_cover(batches, street):
    """Remove only crowns whose axes fall inside the mapped expressway cover.

    daylight.crown emits 12 vertices and 20 triangles, starting at the lower
    apex on the tree axis. Filtering whole crowns after the last RNG draw
    preserves every retained vertex and the original material and face order.
    """
    cover, = [m for m in street['overlays'] if m['name'] == 'Highway_Cover']
    replacements = {}
    total = removed = 0
    for key, (verts, faces) in batches.items():
        if key[:2] != ('', 'Canopy'):
            continue
        n, remainder = divmod(len(verts), 12)
        if remainder or len(faces) != 20*n:
            raise ValueError(f'Unexpected crown topology in {key}')
        total += n
        xyz = np.asarray(verts, dtype=float).reshape(n, 12, 3)
        if not (xyz[:, 0, 2] < xyz[:, 1:, 2].min(axis=1)).all():
            raise ValueError(f'Expected lower apex first in {key}')
        indices = np.asarray(faces, dtype=int).reshape(n, 20, 3)
        local = indices - 12*np.arange(n)[:, None, None]
        if ((local < 0) | (local >= 12)).any():
            raise ValueError(f'Triangles cross crown boundaries in {key}')

        keep = ~_inside_cover(xyz[:, 0, :2], cover)
        retained = np.flatnonzero(keep)
        removed += n-len(retained)
        points = [p for i in retained for p in verts[12*i:12*i+12]]
        cells = local[keep] + 12*np.arange(len(retained))[:, None, None]
        replacements[key] = points, list(map(tuple, cells.reshape(-1, 3).tolist()))

    if (total, removed) != (5400, 193):
        raise ValueError(f'Expected 193/5400 cover exclusions, got {removed}/{total}. Recheck planting_audit.py.')
    batches.update(replacements)
    return removed


def exclude_waterways(batches,plan):
    """Keep the deterministically seeded forest outside reconstructed banks."""
    removed=0
    for key,(verts,faces) in batches.items():
        if key[:2]!=('', 'Canopy'):continue
        xyz=np.asarray(verts).reshape(-1,12,3)
        xy=xyz[:,0,:2]
        keep=np.ones(len(xy),dtype=bool)
        for river in ('galhyeon','jebiul'):
            row=plan[river]
            points=np.asarray(row['guide'])
            for a,b in zip(points,points[1:]):
                delta=b-a
                t=np.clip(((xy-a)@delta)/(delta@delta),0,1)
                distance=np.linalg.norm(xy-a-t[:,None]*delta,axis=1)
                keep &= distance>row['bankRadius']+1.
        n=len(keep)
        triangles=np.asarray(faces).reshape(n,20,3)-12*np.arange(n)[:,None,None]
        assert triangles.min()>=0 and triangles.max()<12
        removed+=int((~keep).sum())
        faces[:]=list(map(tuple,(triangles[keep]+12*np.arange(keep.sum())[:,None,None]).reshape(-1,3).tolist()))
        verts[:]=xyz[keep].reshape(-1,3).tolist()
    return removed
