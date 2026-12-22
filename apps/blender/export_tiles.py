"""Export independently importable UE meshes at the master FBX world origin.

Blender --background reviewed.blend --python-exit-code 1 --python
apps/blender/export_tiles.py -- /path/to/packages/assets /path/to/new-directory

No .blend or master FBX is saved. The manifest is published last, after the
generated per-material triangle intervals have been checked against the master.
"""
from collections import defaultdict
import gc
import hashlib
import json
import math
from pathlib import Path
import re
import sys


GRID = (197600, 533950)
CELL = 350
OMIT = {'Entry', 'Equipment', 'Trees', 'Canopy', 'Grove'}
BUILDING = re.compile(r'^(B_\d+)(?:_|$)')
# Use names, not layer properties, here. BankGrowth belongs to the Riverside
# Blender layer. Stable grouping keeps bank edits independent of the river bed.
LAYERS = (
    {'Ground', 'Park', 'Forest', 'Water', 'Road', 'Roads', 'Width', 'RoadWidths', 'Highway', 'Lamps'},
    {'Signals'},
    {'Garden', 'GardenGround', 'GardenParts'},
    {'River', 'Riverside'},
    {'BankGrowth'},
)


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(data)
    return h.hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def check(condition, message):
    if not condition:
        raise ValueError(message)


def flatten(ranges):
    """Index independent per-material intervals. The first offset resets per material."""
    result = {}
    for material, parts in ranges.items():
        first = 0
        check(parts, f'Empty material {material}')
        for name, (offset, count) in parts.items():
            check(name not in result, f'Duplicate object {name}')
            check(offset == first and isinstance(count, int) and count > 0,
                  f'Invalid interval {material}/{name} [{offset}, {count}], expected start {first}')
            result[name] = (material, count)
            first += count
    return result


def plan(info, ranges):
    check(info['crs'] == 'EPSG:5186' and info['origin'] == [198450, 534750],
          'Wrong master CRS or world origin')
    buildings = info['buildings']
    expected = flatten(ranges)
    check(buildings.keys() <= expected.keys(), 'Master FBX ranges are missing building masses')
    groups = defaultdict(set)
    for name in expected:
        hit = BUILDING.match(name)
        if hit:
            owner = hit[1]
            x, y = buildings[owner]['centroid']
            i = math.floor((x - GRID[0]) / CELL)
            j = math.floor((y - GRID[1]) / CELL)
            check(min(i, j) >= 0, f'Out-of-grid centroid {owner}')
            key = f'Tile_{i:02d}_{j:02d}'
        else:
            layer = name.partition('_')[0]
            index = next((i for i, names in enumerate(LAYERS) if layer in names), None)
            check(index is not None, f'Unassigned object {name}')
            key = f'Layer_{index:02d}'
        groups[key].add(name)
    return dict(sorted(groups.items())), expected


def prepare(bpy, info, profiles, expected):
    """Match export.py in the disposable background process. Never save this session."""
    scene = bpy.context.scene
    check(json.loads(bpy.data.texts['map.json'].as_string()) == info, 'Different embedded GIS map')
    embedded = json.loads(bpy.data.texts['daylight.json'].as_string())
    check(embedded['surfaces'] == profiles, 'Different embedded surface recipes')
    check(math.isclose(scene.unit_settings.scale_length, 1), 'Expected metres')
    objects = {}
    for obj in scene.objects:
        if obj.type != 'MESH' or obj.get('layer') in OMIT:
            continue
        name = obj.name
        check(name in expected, f'Unexpected input mesh {name}')
        hit = BUILDING.match(name)
        owner = obj.get('buildingId')
        if hit and name != hit[1]:
            check(owner == hit[1], f'Building ownership mismatch {name}: {owner}')
        elif owner:
            check(hit and owner == hit[1], f'Unexpected building ownership {name}: {owner}')
        check(len(obj.data.materials) == 1 and obj.data.materials[0].name == expected[name][0],
              f'Material mismatch {name}')
        objects[name] = obj
    missing = expected.keys() - objects.keys()
    check(not missing, f'Missing source objects {sorted(missing)[:6]}')
    for name in profiles:
        mat = bpy.data.materials.get(name)
        if not mat:
            continue
        tree = mat.node_tree
        for node in list(tree.nodes):
            if node.type not in ('BSDF_PRINCIPLED', 'OUTPUT_MATERIAL'):
                tree.nodes.remove(node)
        bsdf = tree.nodes.get('Principled BSDF')
        bsdf.inputs['Coat Weight'].default_value = 0
        bsdf.inputs['Base Color'].default_value = mat.diffuse_color
    bpy.context.view_layer.update()
    parts = [(obj, obj.matrix_world.copy()) for obj in objects.values() if obj.get('buildingId')]
    for obj, world in parts:
        obj.hide_set(False)
        obj.hide_render = False
        obj.parent = None
        obj.matrix_world = world
    bpy.context.view_layer.update()
    return objects


def restore(obj, layer):
    if layer is None:
        if 'layer' in obj:
            del obj['layer']
    else:
        obj['layer'] = layer


def export_one(bpy, batch, basis, profiles, expected, names, key, folder):
    index = batch.batch(profiles)
    selected = list(bpy.context.selected_objects)
    check(len(selected) == len(index), f'{key}: unexpected selection')
    source = {name: expected[name] for name in names}
    check(flatten(index) == source, f'{key}: names, materials or triangle counts differ from master')
    lower = [math.inf] * 3
    upper = [-math.inf] * 3
    meshes = []
    slots = []
    for obj in selected:
        mesh = obj.data
        mat = mesh.materials[0].name
        check(obj.type == 'MESH' and obj.name == mesh.name == 'UE_' + mat
              and len(mesh.materials) == 1 and mat in index and obj.matrix_world.is_identity,
              f'{key}: invalid mesh or non-identity transform on {obj.name}')
        check(len(mesh.polygons) == sum(count for _, count in index[mat].values()),
              f'{key}: unexpected material triangle count {mat}')
        meshes.append(mesh)
        slots.append(mat)
        # These are the raw world-space vertices passed to the master exporter,
        # including unreferenced vertices on filtered slivers.
        coords = batch.values(mesh.vertices, 'co', 3)
        minimum, maximum = coords.min(axis=0), coords.max(axis=0)
        for axis in range(3):
            check(math.isfinite(minimum[axis]) and math.isfinite(maximum[axis]),
                  f'{key}: non-finite coordinates on {obj.name}')
            lower[axis] = min(lower[axis], float(minimum[axis]))
            upper[axis] = max(upper[axis], float(maximum[axis]))
        del coords
    check(set(slots) == index.keys(), f'{key}: repeated or missing material')
    path = folder / (key + '.fbx')
    check(not path.exists(), f'Existing tile {path}')
    result = bpy.ops.export_scene.fbx(
        filepath=str(path), object_types={'MESH'}, use_selection=True, apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
        mesh_smooth_type='FACE', use_tspace=True, bake_anim=False, use_mesh_modifiers=True)
    check('FINISHED' in result and path.stat().st_size > 0, f'{key}: FBX export failed')
    # Release both datablocks before parsing the binary for tangent repair.
    bpy.data.batch_remove(ids=selected + meshes)
    bpy.context.view_layer.update()
    gc.collect()
    basis.repair(path)
    gc.collect()
    return dict(id=key, file=path.name, sha256=digest(path),
                triangles=sum(count for _, count in source.values()),
                materials=slots, minM=lower, maxM=upper, ranges=index,
                buildings=sorted(name for name in names if re.fullmatch(r'B_\d+', name)))


def run():
    import bpy
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import fbx_batch
    import fbx_basis
    args = sys.argv[sys.argv.index('--') + 1:]
    check(len(args) == 2 and all(args) and bpy.app.background and bpy.data.filepath,
          'Open the reviewed blend in background and supply -- <assets> <new folder>')
    blend = Path(bpy.data.filepath).resolve(strict=True)
    assets = Path(args[0]).expanduser().resolve(strict=True)
    output = Path(args[1]).expanduser()
    check(not output.is_symlink() and not output.exists(), 'Choose a new output directory')
    output = output.resolve()
    info = read(assets / 'map.json')
    profiles = read(assets / 'daylight.json')['surfaces']
    ranges = read(assets / 'fbx-ranges.json')
    groups, expected = plan(info, ranges)
    check(ranges.keys() <= profiles.keys(), 'Missing material recipes')
    manifest = dict(format=1, citySHA256=digest(assets / 'Gwacheon.fbx'),
                    sourceBlendSHA256=digest(blend), triangles=sum(c for _, c in expected.values()),
                    tiles=[])
    objects = prepare(bpy, info, profiles, expected)
    output.mkdir(parents=True, exist_ok=False)
    # batch() traverses scene.objects unconditionally. Temporarily apply its own
    # omission rule to inactive objects. This keeps original traversal order,
    # material names and world transforms without copying the city or its meshes.
    layers = {name: obj.get('layer') for name, obj in objects.items()}
    exported = {}
    try:
        for obj in objects.values():
            obj['layer'] = 'Equipment'
        for key, names in groups.items():
            for name in names:
                restore(objects[name], layers[name])
            tile = export_one(bpy, fbx_batch, fbx_basis, profiles, expected, names, key, output)
            current = flatten(tile['ranges'])
            check(not exported.keys() & current.keys(), f'{key}: object was already exported')
            exported.update(current)
            manifest['tiles'].append(tile)
            for name in names:
                objects[name]['layer'] = 'Equipment'
            print('UE_TILE', key, tile['triangles'], len(tile['materials']), flush=True)
    finally:
        for name, obj in objects.items():
            restore(obj, layers[name])
    check(exported == expected, 'Object coverage differs from master')
    check(sum(tile['triangles'] for tile in manifest['tiles']) == manifest['triangles'],
          'Triangle total differs from master')
    check({b for tile in manifest['tiles'] for b in tile['buildings']} == info['buildings'].keys(),
          'Missing building IDs')
    tmp = output / 'tiles.json.partial'
    with tmp.open('x', encoding='utf-8') as fh:
        json.dump(manifest, fh, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
        fh.write('\n')
    tmp.rename(output / 'tiles.json')
    print('UE_TILES_READY', len(groups), len(exported), manifest['triangles'], flush=True)


if __name__ == '__main__':
    run()
