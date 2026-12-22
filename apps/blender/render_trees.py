"""Render-only, shared Zelkova instances at the daylight scene's tree anchors.

Call install(camera.location) on a disposable scene. The original tree batches
stay editable. No city files, geometry or exports are written by this module.
"""
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from grove import TRUNK


def _vertices(ob, stride):
    mesh = ob.data
    if len(mesh.vertices) % stride:
        raise ValueError(f'Unexpected vertex layout in {ob.name}')
    xyz = np.empty(len(mesh.vertices)*3, dtype=np.float32)
    mesh.vertices.foreach_get('co', xyz)
    transform = np.asarray(ob.matrix_world, dtype=np.float64)
    world = xyz.reshape(-1, 3) @ transform[:3, :3].T + transform[:3, 3]
    return world.reshape(-1, stride, 3)


def _sites(objects):
    """Reverse the stem and crown layouts in daylight.py without a second GIS import."""
    rows = []
    for ob in objects:
        if ob.get('layer') in ('Trees','Grove'):
            if ob.data.materials[0].name != 'Bark':
                continue
            # Both stem batches have a five-point contact ring.
            stems = _vertices(ob, 10)
            p = stems[:, :5].mean(axis=1)
            if not np.allclose(stems[:, :5, 2], p[:, 2:3], atol=.003):
                raise ValueError('Tree trunk ring order changed')
            if ob.get('layer') == 'Grove':
                # Garden paths, steps and grass have already been sampled by
                # the site generator. Preserve its exact root depth.
                size = (stems[:, 5:, 2].mean(axis=1)-p[:, 2])/TRUNK
                if np.any(size<=0):
                    raise ValueError('Invalid garden tree height')
            else:
                p[:, 2] += .1
                size = (6.33 + .85*np.sin(p[:, 0]*3.14 + p[:, 1]*1.82))/7.169
        elif ob.get('layer') == 'Canopy':
            # Crown endpoints were created at centre ± tall. The lower one
            # lies exactly on the axis in plan, but may be above *or* below
            # the actual ground. Use its XY and raycast against the terrain.
            crowns = _vertices(ob, 12)
            p = crowns[:, 0].copy()
            radii = np.linalg.norm(crowns[:, 1:11, :2]-p[:, None, :2], axis=2)
            r = radii.max(axis=1)
            if np.any(r < 3) or np.any(r > 9.3) or np.any(crowns[:, -1, 2] <= p[:, 2]):
                raise ValueError(f'Canopy ring order changed in {ob.name}')
            size = np.clip(r*.246, 1.2, 1.92)
            # Beyond the rectangular ground extent a sampled crown may
            # extend into a neighbouring parcel. Recover its original base
            # from the generator's top vertex offset (0.12 × nominal radius).
            p[:, 2] = (p[:, 2] + crowns[:, -1, 2])*.5 - (crowns[:, -1, 0]-p[:, 0])*(.75/.12)
        else:
            continue
        rows.append(np.column_stack((p, size)))
    return np.concatenate(rows) if rows else np.empty((0,4))


def _ground(scene, rows):
    # The city includes a continuous ground mesh as well as offset pavement
    # and forest overlays. Use the highest hit from only the ground layers.
    surfaces = {'Ground', 'Roads', 'RoadWidths', 'Park', 'Forest', 'Water'}
    layers = {'Road', 'Width', 'Garden', 'Highway', 'River', 'GardenGround'}
    graph = bpy.context.evaluated_depsgraph_get()
    highest = np.full(len(rows), -np.inf)
    for ob in scene.objects:
        if ob.type != 'MESH' or (ob.name not in surfaces and ob.get('layer') not in layers):
            continue
        tree = BVHTree.FromObject(ob, graph, deform=False)
        world = ob.matrix_world
        inverse = world.inverted()
        direction = inverse.to_3x3().col[2].copy()
        direction.negate()
        for i, (x, y, _, _) in enumerate(rows):
            # Ground layers in the city are untransformed, but keep the
            # world transform valid if a user moved a layer in Blender.
            start = inverse @ Vector((x, y, 250.))
            hit = tree.ray_cast(start, direction)[0]
            if hit is not None:
                highest[i] = max(highest[i], (world @ hit).z)
    found = np.isfinite(highest)
    rows[found, 2] = highest[found]
    rows[:, 2] -= .09


def _instances(scene, source_mesh, points, title, camera_visible):
    """Two objects per LOD: a point carrier and a non-realized GN instancer."""
    if not len(points):
        return
    sites = bpy.data.meshes.new(title+' locations')
    sites.from_pydata(points[:, :3].tolist(), [], [])
    sites.update()
    for name, values in (
        ('gc_scale', np.repeat(points[:, 3:4], 3, axis=1)),
        ('gc_yaw', np.column_stack((np.zeros((len(points), 2)), points[:, 0]+points[:, 1]))),
    ):
        attr = sites.attributes.new(name, 'FLOAT_VECTOR', 'POINT')
        attr.data.foreach_set('vector', values.astype(np.float32).ravel())
    carrier = bpy.data.objects.new(sites.name, sites)
    scene.collection.objects.link(carrier)
    host = bpy.data.objects.new(title, source_mesh)
    scene.collection.objects.link(host)
    host.visible_camera = camera_visible
    host['instance_count'] = len(points)
    group = bpy.data.node_groups.new(title, 'GeometryNodeTree')
    group.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    create, link = group.nodes.new, group.links.new
    model = create('NodeGroupInput')
    target = create('NodeGroupOutput')
    info = create('GeometryNodeObjectInfo')
    info.inputs['Object'].default_value = carrier
    instancer = create('GeometryNodeInstanceOnPoints')
    link(info.outputs['Geometry'], instancer.inputs['Points'])
    link(model.outputs['Geometry'], instancer.inputs['Instance'])
    for attr, socket in (('gc_scale', 'Scale'), ('gc_yaw', 'Rotation')):
        field = create('GeometryNodeInputNamedAttribute')
        field.data_type = 'FLOAT_VECTOR'
        field.inputs['Name'].default_value = attr
        value = field.outputs['Attribute']
        if socket == 'Rotation':
            rotation = create('FunctionNodeEulerToRotation')
            link(value, rotation.inputs['Euler'])
            value = rotation.outputs['Rotation']
        link(value, instancer.inputs[socket])
    link(instancer.outputs['Instances'],target.inputs['Geometry'])
    host.modifiers.new('Shared tree canopy', 'NODES').node_group = group


def install(eye):
    """Return the total street, woodland and residential garden instances."""
    scene = bpy.context.scene
    if scene.get('gc_tree_count'):
        return scene['gc_tree_count']
    old = [ob for ob in scene.objects if ob.get('layer') in ('Trees','Canopy','Grove')]
    if not old:
        return 0
    rows = _sites(ob for ob in old if ob.get('layer')!='Grove')
    if len(rows):
        _ground(scene, rows)
    garden = _sites(ob for ob in old if ob.get('layer')=='Grove')
    rows = np.concatenate((rows,garden))
    if not len(rows):
        return 0
    eye = np.asarray(eye)
    horizontal = np.linalg.norm(rows[:, :2] - eye[:2], axis=1)
    rise = eye[2]-rows[:, 2]
    scale = rows[:, 3]
    close = np.hypot(horizontal,rise) <= 50
    # A lens inside a crown/trunk can be completely obscured. Exclude only
    # those instances from primary rays, keeping their indirect light/shadows.
    inside = ((horizontal < 3.15*scale+.55) & (rise > 1.75*scale) & (rise < 7.6*scale))
    inside |= (horizontal < .45*scale) & (rise < 3.5*scale)
    inside &= close
    library = Path(__file__).resolve().with_name('Zelkova.blend')
    with bpy.data.libraries.load(str(library), link=False) as (src, dst):
        dst.meshes = ['TreeNear', 'TreeFar']
    near, far = dst.meshes
    if near is None or far is None:
        raise RuntimeError('Zelkova.blend requires TreeNear and TreeFar meshes')
    _instances(scene, near, rows[close & ~inside], 'Street detail', True)
    _instances(scene, near, rows[inside], 'Camera clearance', False)
    _instances(scene, far, rows[~close], 'Distant crowns', True)
    for ob in old:
        ob.hide_render = True
    scene['gc_tree_count'] = len(rows)
    scene['gc_garden_tree_count'] = len(garden)
    bpy.context.view_layer.update()
    print('GC_TREE_INSTANCES', len(rows), 'garden', len(garden),
          'near', int(close.sum()), 'lens exclusions', int(inside.sum()))
    return len(rows)
