"""A procedural, stylised Zelkova for the existing city tree points.

All dimensions and colours are illustrative, not a species inventory. The two
LOD meshes are alternatives, in metres. Use only one per tree at run time.
Run in a fresh Blender process. Generated files are staged separately from
the editable copy, so manual Blender edits are never overwritten.
"""
from collections import defaultdict
from math import pi, sin, cos, sqrt
from pathlib import Path
from random import Random

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
UP = Vector((0, 0, 1))
TURN = pi * (3 - sqrt(5))
rng = Random(51279)
detail = Random(81741)
coarse = Random(38576)


def radial(angle):
    return Vector((cos(angle), sin(angle), 0))


def colour(rgb, multiplier):
    return tuple(min(1., max(.001, ((c / 255 + .055) / 1.055)**2.4 * multiplier))
                 for c in rgb) + (1.,)


class Builder:
    def __init__(self, name):
        self.name = name
        self.verts = []
        self.faces = []
        self.colors = []
        self.regions = defaultdict(list)

    def point(self, p, rgb, value, region):
        self.regions[region].append(len(self.verts))
        self.verts.append(tuple(p))
        self.colors.append(colour(rgb, value))

    def wood(self, points, radii, sides, region='Branches'):
        """Taper a ring along a curved axis, transporting the local frame."""
        rot = Vector((1, 0, 0))
        shades = [detail.uniform(.71, 1.13) for _ in range(sides)]
        for i, (p, radius) in enumerate(zip(points, radii)):
            tangent = (points[min(len(points)-1, i+1)] - points[max(i-1, 0)]).normalized()
            side = tangent.cross(rot).normalized()
            rot = side.cross(tangent).normalized()
            start = len(self.verts)
            for j in range(sides):
                a = j * 2*pi/sides
                r = radius
                if region == 'Trunk' and sides > 8:
                    r *= 1 + (.15 if i == 0 else .055) * sin(5*a+.14*i)
                v = p + r * (rot*cos(a) + side*sin(a))
                if region == 'Trunk' and i == 0:
                    v.z = 0
                self.point(v, (104, 86, 69), shades[j] * (.74 if i == 0 else 1.), region)
            if i:
                for j in range(sides):
                    a = start+j
                    b = start+(j+1) % sides
                    self.faces.append((a-sides, b-sides, b, a))

    def build(self, mat):
        geo = bpy.data.meshes.new(self.name)
        geo.from_pydata(self.verts, [], self.faces)
        geo.update()
        colors = geo.color_attributes.new('Foliage', 'BYTE_COLOR', 'POINT')
        colors.data.foreach_set('color', [v for c in self.colors for v in c])
        geo.polygons.foreach_set('use_smooth', [True]*len(geo.polygons))
        geo.materials.append(mat)
        ob = bpy.data.objects.new(self.name, geo)
        bpy.context.scene.collection.objects.link(ob)
        for name, points in self.regions.items():
            ob.vertex_groups.new(name=name).add(points, 1, 'REPLACE')
        geo.calc_loop_triangles()
        assert not any(t.area < 1.e-10 for t in geo.loop_triangles)
        print(self.name, len(geo.vertices), 'vertices', len(geo.loop_triangles), 'triangles',
              'height', max(v[2] for v in self.verts), 'm')
        return ob


near = Builder('TreeNear')
far = Builder('TreeFar')


def shoot(origin, angle, length, pitch, tint, light):
    """Small shoot with alternate leaves and a tapered petiole."""
    direction = radial(angle)
    lateral = radial(angle + pi/2)
    end = origin + direction*length + UP*pitch
    start = len(near.verts)
    for v in (origin-.008*lateral, origin+.008*lateral, end):
        near.point(v, (98, 87, 49), light, 'Twigs')
    near.faces.append((start, start+2, start+1))
    for j in range(9):
        t = .13 + .10*j
        p = origin.lerp(end, t)
        turn = (-1 if j%2 else 1) * detail.uniform(.69, 1.54)
        axis = radial(angle + turn)
        cross = radial(angle + turn + pi/2)
        length_leaf = detail.uniform(.131, .222) * (1. -.1*t)
        width = length_leaf*detail.uniform(.224, .348)
        tip = p + axis*length_leaf + UP*detail.uniform(-.118, .117)
        stem = p.lerp(tip, .43) + UP*.016
        across = (cross+UP*detail.uniform(-1.04, 1.04)).normalized() * width
        ink = light * detail.uniform(.61, 1.35) * (.72 + .43*t)
        start = len(near.verts)
        for idx, v in enumerate((p, stem-across, tip, stem+across)):
            near.point(v, tint, ink * (.62, .91, 1.15, 1.)[idx], 'Leaves')
        near.faces.extend(((start, start+1, start+2), (start, start+2, start+3)))


def spray(center, angle, scale):
    radial_distance = min(1, (center.x**2 + center.y**2)**.5 / 2.35)
    light = (.55 + .28*radial_distance + .37*max(0, center.z-3.)/4.) * detail.uniform(.92, 1.15)
    tint = detail.choice([(98, 138, 50), (83, 132, 53), (119, 151, 55),
                          (101, 148, 54), (88, 134, 63), (134, 155, 62)])
    for j in range(10):
        a = angle + TURN*j + detail.uniform(-.33,.33)
        shoot(center, a, detail.uniform(.30, .60)*scale,
              detail.uniform(-.32, .5)*scale, tint, light)
    # A sparse irregular shell follows the same crown anchors at distance.
    idx = len(far.verts)
    axis = radial(coarse.uniform(0, 2*pi))
    tilt = coarse.uniform(-.62, .62)
    depth = coarse.uniform(.19,.36)
    far.point(center - UP*depth*scale, tint, light*.42, 'Leaves')
    for j in range(5):
        along = radial(angle+2*pi*j/5)
        offset = along*coarse.uniform(.4,.65)
        p = center + (offset+UP*(coarse.uniform(-.19,.2)+offset.dot(axis)*tilt))*scale
        far.point(p, tint, light*.52, 'Leaves')
    far.point(center+UP*depth*scale, tint, light*.91, 'Leaves')
    for j in range(5):
        a,b = idx+j+1,idx+(j+1)%5+1
        far.faces.extend(((idx, b, a), (idx+6, a, b)))


def grow():
    trunk = [Vector(p) for p in [(0,0,0),(.008,.004,.13),(.018,.008,.29),(.021,.014,.62),
             (.019,-.012,1.27),(-.023,-.007,1.95),(.009,.025,2.25),(.064,.057,2.56),
             (-.01,.054,2.92),(-.055,.02,3.39),(-.01,.02,3.95)]]
    radii = [.253,.212,.174,.151,.141,.138,.149,.121,.107,.078,.046]
    near.wood(trunk,radii,16,'Trunk')
    far.wood(trunk[::2],radii[::2],6,'Trunk')
    # Vase-shaped silhouette, with a lower open aisle and spreading forks.
    for i in range(10):
        a = TURN*i + rng.uniform(-.165,.165)
        axis, across = radial(a), radial(a+pi/2)
        base = trunk[6+min(i//3,3)]
        dist = rng.uniform(1.68,2.14) if i<7 else rng.uniform(.6,1.17)
        z = 4.27 + i*.263 + rng.uniform(-.15,.15)
        end = dist*axis + z*UP
        side = rng.uniform(-.43,.43)
        limb = [base]
        for t in (.19,.39,.65,.83,1.):
            v = base.lerp(end,t)
            v += across*(side*sin(pi*t)+rng.uniform(-.055,.055))
            v += axis*(.16*sin(1.45*pi*t)) - UP*(.17*sin(t*pi))
            limb.append(v)
        near.wood(limb,[.1,.087,.068,.048,.034,.018],7)
        far.wood(limb[::2]+[limb[-1]],[.107,.075,.055,.026],3)
        for j in range(3):
            start = limb[2+j]
            sign = (-1 if j%2 else 1)*(-1 if i%2 else 1)
            out = axis*(.32-.10*j) + across*sign*rng.uniform(.47,.93)
            rise = UP*(.68-.18*j)
            fork = [start,start+out*.33+rise*.35,start+out*.73+rise*.64,
                    start+out+rise]
            near.wood(fork,[.043,.032,.022,.012],5)
            far.wood([start,fork[-1]],[.046,.016],3)
            for branch in range(3):
                anchor = fork[2] if branch==0 else fork[-1]
                tip = (anchor+radial(a+sign*(branch*1.4-.88))*rng.uniform(.20,.52)
                       +UP*rng.uniform(.08,.45))
                middle = anchor.lerp(tip,.42)+UP*.084
                near.wood([anchor,middle,tip],[.016,.011,.004],3)
                spray(tip,a,rng.uniform(.86,1.19))
        spray(limb[-1],a,1.1)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC'
    mat=bpy.data.materials.new('ZelkovaSummer')
    tree=mat.node_tree
    col=tree.nodes.new('ShaderNodeVertexColor')
    col.layer_name='Foliage'
    col.location=(-520,40)
    bsdf=tree.nodes.get('Principled BSDF')
    tree.links.new(col.outputs['Color'],bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value=.82
    mat.use_backface_culling=False
    grow()
    # The coarse leaf hull has fewer extremities. Match crown height at
    # the LOD transition while keeping the trunk and ground pivot fixed.
    stretch=(max(v[2] for v in near.verts)-2)/(max(v[2] for v in far.verts)-2)
    far.verts=[(x,y,2+(z-2)*stretch if z>2 else z) for x,y,z in far.verts]
    full=near.build(mat)
    simple=far.build(mat)
    for ob,maximum in ((full,25000),(simple,1500)):
        assert len(ob.data.loop_triangles)<=maximum
        assert min(v.co.z for v in ob.data.vertices)==0
        assert 6<max(v.co.z for v in ob.data.vertices)<8
    simple.hide_set(True)
    simple.hide_render=True
    full.select_set(True)
    bpy.context.view_layer.objects.active=full
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.shading.color_type='VERTEX'
            area.spaces.active.region_3d.view_location=Vector((0,0,3.55))
            area.spaces.active.region_3d.view_distance=9.7
    scene['scope']='Indicative summer street-tree form. Both LOD meshes share a ground pivot. Species and height not measured.'
    out=ROOT/'generated'
    out.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Zelkova.blend'),compress=True)
    simple.hide_set(False)
    simple.hide_render=False
    bpy.ops.export_scene.gltf(filepath=str(out/'Zelkova.glb'),export_format='GLB',
        export_yup=True,export_apply=True,export_animations=False,export_vertex_color='ACTIVE')


if __name__=='__main__':
    main()
