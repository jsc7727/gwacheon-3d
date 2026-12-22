"""Dry run with the municipal ring and local surface. No Blender, no rendered text."""
import ast
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
import shapely as sh


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
B = ROOT / 'apps/blender'
G = ROOT / 'packages/gis'
R1 = HERE.parents[1] / 'r1'
sys.path.insert(0, str(B))
sys.path.insert(0, str(G))
sys.path.insert(0, str(HERE))

from architecture import block
from frontage_grade import _surfaces
from contact_audit import Surface
import innosphere_front as base
import innosphere_details as study


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def surface(base_z):
    # Limit the triangle test to this site's apron.
    _, _, _, triangles, low, high = _surfaces()
    triangles = triangles[((low < [770, 280]) & (high > [668, 205])).all(axis=1)]
    polygons = sh.polygons(triangles[:, :, :2])
    mask = sh.area(polygons) > 1e-8
    tin = Surface.__new__(Surface)
    tin.tri = triangles[mask].astype(float)
    tin.index = sh.STRtree(polygons[mask])

    def grade(e, n, clip=True):
        z = float(tin.heights(np.array([[e, n]]))[0]) - base_z
        assert np.isfinite(z)
        return min(z, 0) if clip else z
    return grade


class Vec(np.ndarray):
    def __new__(cls, xyz):
        return np.asarray(xyz, dtype=float).view(cls)

    x = property(lambda v: v[0])
    y = property(lambda v: v[1])
    length = property(lambda v: np.linalg.norm(v))

    def normalized(self):
        return self / self.length


class Body(dict):
    name = base.KEY

    def __init__(self, mesh):
        super().__init__(floors=15)
        self.location = Vec([0, 0, 0])
        self.data = SimpleNamespace(from_pydata=self.load, update=lambda: None, clear_geometry=lambda: None)
        self.load(mesh['vertices'], [], mesh['faces'])

    def load(self, verts, _, faces):
        self.data.vertices = [SimpleNamespace(co=Vec(v)) for v in verts]
        self.data.polygons = faces


def simulate(builder, mesh, grade):
    obj = Body(mesh)
    batches = defaultdict(lambda: ([], []))
    words = []
    def component(layer):
        def submit(mat, points, faces=None):
            verts, cells = batches[obj.name, layer, mat]
            offset = len(verts)
            verts.extend(points)
            for face in (faces if faces is not None else [range(len(points))]):
                cells.append(tuple(offset + i for i in face))
        return submit

    def lettering(submit, frame, *args):
        words.append(args)
    sys.modules['fieldwork'] = SimpleNamespace(lettering=lettering)
    tree = ast.parse((B / 'fieldwork.py').read_text())
    tree.body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'inno']
    assert len(tree.body) == 1
    namespace = {'Vector': Vec, 'lettering': lettering, 'block': block}
    exec(compile(tree, 'fieldwork.py', 'exec'), namespace)
    namespace['inno'](obj, component, base.H)
    before = [v.co.tolist() for v in obj.data.vertices], obj.data.polygons
    base.Pavement = lambda obj: grade
    builder(obj, component, base.H, batches)
    assert before == ([v.co.tolist() for v in obj.data.vertices], obj.data.polygons)
    return batches, words


def compare(old, new, words):
    assert old.keys() == new.keys() or old.keys() < new.keys()
    faces = []
    for key, (pts, cells) in new.items():
        assert key[0] == base.KEY
        v = np.asarray(pts)
        assert np.isfinite(v).all()
        if key[1] == 'Trim':
            def lower(part):
                vs, fs = part
                return [[vs[i] for i in f] for f in fs if min(vs[i][2] for i in f) < 2*study.STOREY]
            assert lower(old.get(key, ([], []))) == lower((pts, cells))
        elif key[1] == 'Detail' and key[2] in ('Steel', 'Graphite', 'Alu'):
            op, of = old[key]
            assert op == pts[:len(op)] and of == cells[:len(of)]
        else:
            assert old[key] == (pts, cells)
        for f in cells:
            faces.extend(v[[f[0], f[i], f[i+1]]] for i in range(1, len(f)-1))
    t = np.array(faces)
    areas = np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1)/2.
    assert areas.min() > 1e-7
    assert abs(t[:, :, 2].max() - (base.H+.05)) < .0001  # Existing top lip.
    return dict(trianglesExcludingLettering=len(t), areaMinM2=round(float(areas.min()), 8),
                maximumTrimRelativeZM=round(float(t[:, :, 2].max()), 4),
                wordsExcludingMesh=[list(w[:2]) for w in words])


def main():
    for name in ('innosphere_front.py', 'fieldwork.py'):
        assert sha(B / name) == sha(R1 / 'sources' / name)
    doc = read(R1 / 'sources/innosphere-front-review.json')[base.KEY]
    assert sha(R1 / 'B_13192.blend') == next(item['sha256'] for item in
           read(R1 / 'queue.json')['entries'] if item['id'] == base.KEY)
    for name, digest in doc['gis']['sourceSha256'].items():
        assert sha(G / 'source' / name) == digest
    mesh = next(f for f in read(G / 'generated/meshes.json') if f['name'] == base.KEY)
    assert [mesh['vertices'][i][:2] for i in doc['gis']['sourceRingVertexIds']] == doc['gis']['sourceRing']
    city = read(G.parent / 'assets/map.json')
    site = city['buildings'][base.KEY]
    for k in ('register', 'height', 'floors', 'groundM', 'address', 'centroid'):
        assert site[k] == doc['gis'][k]
    grade = surface(site['groundM'] - city['terrain']['datumM'])
    old, words1 = simulate(base.build, mesh, grade)
    new, words2 = simulate(study.build, mesh, grade)
    assert words1 == words2
    result = compare(old, new, words2)
    result['stairRingRelativeZM'] = [round(grade(*p, clip=False), 4) for p in doc['obstacles'][-1]]
    result['slabTopsM'] = [round(k*study.STOREY + .05, 3) for k in study.BALCONIES]
    candidate = HERE / 'innosphere-details-review.json'
    if candidate.exists():
        row = read(candidate)[base.KEY]
        for field in ('gis', 'obstacles', 'originalParts', 'newGlyphs'):
            assert row[field] == doc[field]
        for field, value in result.items():
            assert row['numericDraft'][field] == value
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
