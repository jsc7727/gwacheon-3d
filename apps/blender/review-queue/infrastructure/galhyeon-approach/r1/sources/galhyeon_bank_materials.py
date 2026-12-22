"""Shade a copy of the r1 A1–A2 approach study, in Blender background mode.

Open review-queue/infrastructure/galhyeon-approach/r1/city/Galhyeon-city.blend
then --python-exit-code 1 --python galhyeon_bank_materials.py -- NEW_FOLDER.
The only intentional scene edits are shader nodes on the allowlisted materials.
The original meshes, UV maps, material slots and packed photographs stay intact.
"""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT.parents[1] / 'packages/assets'
R1 = ROOT / 'review-queue/infrastructure/galhyeon-approach/r1'
ORIGINAL = R1 / 'city/Galhyeon-city.blend'
SPAN = 'A1-A2-approach'
# Keep the map's physical texture periods, including its effective paving scale.
PERIODS = {
    'aerial_grass_rock': 10., 'river_small_rocks': 2.9, 'grey_plaster': 1.4,
    'concrete_pavement': 1.8, 'clean_asphalt': 2.1,
}
# A1 and A2 use different heights relative to the city's 55 m elevation datum.
# They are the visible r1 mesh extrema, not a survey or foundation depth.
BANK_Z = {'A1': (-6.24, 6.67), 'A2': (-6.09, 11.76)}
STYLES = {
    'GH_Approach_': {
        'earth': 'A1Grass A1Verge A1Soil BankGrass BankMoss BankSoil',
        'cover': 'A1Grey A1Rib A1Joint',
        'blocks': 'BankStone BankCool BankPale BankJoint',
        'plant': 'A1Tuft',
        'road': 'Asphalt',
    },
    'GH_A1_': {'cover': 'PaleGrey', 'plant': 'Verge Leaf Grass Sage'},
    # Joint and Recess also serve the bearing ledges or stops. Do not touch
    # those materials, or replace the actual red band and diamond courses.
    'GH_A2_': {'cover': 'Slope Sleeper', 'blocks': 'Grey Cool Pale Clay Burnt',
               'plant': 'Green Moss Blade'},
}
TARGETS = {prefix + word: style for prefix, groups in STYLES.items()
           for style, words in groups.items() for word in words.split()}
PRIOR_PARTS = {
    'A1': {'A1_Right_Slope', 'A1_Right_Turf', 'A1_Right_Grass', 'A1_Right_Shrub'},
    'A2': {'A2_Left_Slope', 'A2_Left_SlopeStrips', 'A2_Left_Turf', 'A2_Left_Grass',
           'A2_Left_Facing', 'A2_Left_Coping'},
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def packed_maps(bpy):
    checks = {name: sha for sha, name in
              (row.split() for row in (ASSETS/'pbr.sha256').read_text().splitlines())}
    textures = {}
    evidence = {}
    for asset, width in PERIODS.items():
        files = {}
        for channel in ('diff', 'rough', 'nor_gl'):
            name = f'{asset}_{channel}_1k.jpg'
            im = bpy.data.images[name]
            packed = im.packed_file
            require(packed is not None and tuple(im.size) == (1024, 1024), name)
            require(im.colorspace_settings.name == ('sRGB' if channel == 'diff' else 'Non-Color'), name)
            sha = hashlib.sha256(packed.data).hexdigest()
            require(checks[name] == sha, 'Unexpected embedded bytes for ' + name)
            files[name] = sha
            textures[asset, channel] = im
        evidence[asset] = dict(periodM=width, url='https://polyhaven.com/a/'+asset, sha256=files)
    return textures, evidence


class Shader:
    """Metric projections in world space shared across mesh and finish boundaries."""
    def __init__(self, material, textures):
        self.tree = material.node_tree
        self.bsdf, = [n for n in self.tree.nodes if n.type == 'BSDF_PRINCIPLED']
        self.out, = [n for n in self.tree.nodes if n.type == 'OUTPUT_MATERIAL']
        require(not any(self.bsdf.inputs[k].is_linked for k in ('Base Color', 'Roughness', 'Normal')),
                'Expected untextured source ' + material.name)
        self.images = textures
        self.tint = tuple(self.bsdf.inputs['Base Color'].default_value[:3])
        self.created = []
        geo = self.node('NewGeometry', 'World metres')
        self.p = geo.outputs['Position']
        self.normal = geo.outputs['Normal']
        self.curve = geo.outputs['Pointiness']
        self.z = self.node('SeparateXYZ', 'Height from 55 m', self.p).outputs['Z']
        self.axes = None

    def connect(self, socket, value):
        if hasattr(value, 'is_output'):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = value

    def node(self, kind, label, *args, **options):
        n = self.tree.nodes.new('ShaderNode'+kind)
        self.created.append(n)
        for key, value in options.items():
            setattr(n, key, value)
        n.label = label
        n.hide = kind in ('VectorMath', 'Math', 'CombineXYZ', 'SeparateXYZ')
        for i, value in enumerate(args):
            self.connect(n.inputs[i], value)
        return n

    def scalar(self, op, *args, clip=False, label=''):
        return self.node('Math', label or op, *args, operation=op, use_clamp=clip).outputs[0]

    def vector(self, op, *args):
        n = self.node('VectorMath', op, *args, operation=op)
        return n.outputs['Value' if op == 'DOT_PRODUCT' else 'Vector']

    def scale(self, vec, gain):
        n = self.node('VectorMath', 'Scale', vec, operation='SCALE')
        self.connect(n.inputs['Scale'], gain)
        return n.outputs['Vector']

    def mix(self, a, b, fac):
        # A vector mix keeps signed normal gradients instead of clamping them.
        return self.vector('ADD', a, self.scale(self.vector('SUBTRACT', b, a), fac))

    def noise(self, frequency, detail):
        n = self.node('TexNoise', f'{frequency:g} / m', self.p, noise_dimensions='3D')
        n.inputs['Scale'].default_value = frequency
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = .62
        return self.scalar('SUBTRACT', n.outputs['Fac'], .5)

    def weights(self):
        # w.x + w.y + w.z = 1. The fourth power attenuates grazing axes.
        squared = self.vector('MULTIPLY', self.normal, self.normal)
        fourth = self.vector('MULTIPLY', squared, squared)
        total = self.vector('DOT_PRODUCT', fourth, (1., 1., 1.))
        unit = self.scale(fourth, self.scalar('DIVIDE', 1., total))
        return self.node('SeparateXYZ', 'Projection weights', unit).outputs

    def sample(self, asset, planar=False):
        """Return linear albedo, roughness and a surface gradient.

        A tangent-space normal map needs the same coordinate basis as its
        texture. Project each OpenGL slope pair onto its own two world axes.
        Tangents from the existing mesh UVs would rotate at part boundaries.
        """
        xyz = self.node('SeparateXYZ', asset, self.scale(self.p, 1./PERIODS[asset])).outputs
        if self.axes is None and not planar:
            self.axes = self.weights()
        channels = [[], [], []]
        for axis, (u, v) in enumerate(((1, 2), (0, 2), (0, 1))):
            if planar and axis != 2:
                continue
            uv = self.node('CombineXYZ', 'Projected metres', xyz[u], xyz[v], 0.).outputs[0]
            samples = []
            for key in ('diff', 'rough', 'nor_gl'):
                image = self.images[asset, key]
                tex = self.node('TexImage', f'{asset} · {key}', uv, image=image, extension='REPEAT')
                samples.append(tex.outputs['Color'])
            albedo, rough, normal = samples
            signed = self.vector('SUBTRACT', self.scale(normal, 2.), (1., 1., 1.))
            values = self.node('SeparateXYZ', 'OpenGL slope', signed).outputs
            slope = [0., 0., 0.]
            slope[u], slope[v] = values[0], values[1]
            grad = self.node('CombineXYZ', 'World slope', *slope).outputs[0]
            dz = self.scalar('MAXIMUM', values[2], .45)
            grad = self.scale(grad, self.scalar('DIVIDE', 1., dz))
            for channel, value in zip(channels, (albedo, rough, grad), strict=True):
                channel.append(value if planar else self.scale(value, self.axes[axis]))
        return tuple(parts[0] if planar else self.vector('ADD', parts[0],
                     self.vector('ADD', parts[1], parts[2])) for parts in channels)

    def bank(self, side):
        # The r1 soil and thin grass skins were separate solids. Share all
        # coefficients and field positions, even on the exposed narrow seams.
        low, high = BANK_Z[side]
        math = self.scalar
        patches = self.noise(.31, 4.)
        scatter = self.noise(2.8, 2.5)
        height = math('MULTIPLY_ADD', patches, 6.5, self.z)
        toe = math('MULTIPLY_ADD', height, -.22, .94 + low*.22, clip=True, label='Toe')
        rim = math('MULTIPLY_ADD', height, .32, .84 - high*.32, clip=True, label='Shoulder')
        up = math('ABSOLUTE', self.vector('DOT_PRODUCT', self.normal, (0., 0., 1.)))
        soil = math('MULTIPLY_ADD', patches, 1.55, .20)
        soil = math('MULTIPLY_ADD', scatter, .76, soil)
        soil = math('MULTIPLY_ADD', toe, .70, soil)
        soil = math('MULTIPLY_ADD', rim, .37, soil)
        soil = math('MULTIPLY_ADD', math('SUBTRACT', .8, up), .11, soil)
        soil = math('MULTIPLY_ADD', math('SUBTRACT', .5, self.curve), .22, soil,
                    clip=True, label='Exposed soil')
        grass, green_rough, green_grad = self.sample('aerial_grass_rock')
        rock, brown_rough, brown_grad = self.sample('river_small_rocks')
        # Keep the yellow-brown scan's local detail but bias living areas
        # towards the observed olive greens. Exposed sediment mutes pebbles.
        green = self.vector('MULTIPLY', grass, (.65, 1.40, 1.25))
        green = self.mix(green, (.097, .176, .046), .13)
        brown = self.mix(rock, (.233, .168, .095), .35)
        base = self.mix(green, brown, soil)
        base = self.scale(base, math('MULTIPLY_ADD', self.noise(12., 2.), .52, 1.))
        rough = self.mix(green_rough, brown_rough, soil)
        grad = self.mix(self.scale(green_grad, .57), self.scale(brown_grad, .43), soil)
        return base, rough, grad

    def finish(self, style, side):
        if style == 'earth':
            base, rough, gradient = self.bank(side)
        else:
            asset, tint, strength = {
                'plant': ('aerial_grass_rock', .70, .25),
                'road': ('clean_asphalt', .30, .54),
                'cover': ('concrete_pavement', .75, .22),
                'blocks': ('grey_plaster', .72, .33),
            }[style]
            color, rough, gradient = self.sample(asset, planar=style == 'road')
            gradient = self.scale(gradient, strength)
            base = self.mix(color, self.tint, tint)
            if style in ('cover', 'blocks'):
                # Respect the existing modeled joints, ribs, diamonds and
                # stepped caps. No new masonry course is drawn over them.
                age = self.scalar('MULTIPLY_ADD', self.noise(1.4, 3.), .30, 1.)
                base = self.scale(base, age)
        roughness = self.mix(rough, (.9, .9, .9), .21)
        parallel = self.scale(self.normal, self.vector('DOT_PRODUCT', self.normal, gradient))
        tangent = self.vector('SUBTRACT', gradient, parallel)
        normal = self.vector('NORMALIZE', self.vector('ADD', self.normal, tangent))
        for key, socket in [('Base Color', base), ('Roughness', roughness), ('Normal', normal)]:
            self.connect(self.bsdf.inputs[key], socket)
        self.layout()

    def layout(self):
        # Leave the shader editable, with one column per dependency depth.
        depth, rows = {}, defaultdict(int)
        for n in self.created:
            prev = [depth[link.from_node.name] for inp in n.inputs for link in inp.links]
            level = 1 + max(prev, default=-1)
            depth[n.name] = level
            n.location = (level * 290, -rows[level])
            rows[level] += 102 if n.hide else 460
        x = (max(depth.values())+1)*290
        self.bsdf.location = (x, 0)
        self.out.location = (x+340, 0)


def owners(bpy):
    # A shared material may be edited in place only if every user belongs
    # to the intended approach part or to the old exposed embankment skin.
    users = defaultdict(list)
    for obj in bpy.data.objects:
        for slot in obj.material_slots:
            material = slot.material
            if not material or material.name not in TARGETS:
                continue
            name = material.name
            side = obj.get('segment')
            finish = obj.get('finish')
            part = obj.get('part')
            require(side in PRIOR_PARTS and obj.type == 'MESH', (name, obj.name))
            if name.startswith('GH_Approach_'):
                require(obj.get('spanId') == SPAN and name == 'GH_Approach_' + finish,
                        ('unexpected approach user', name, obj.name))
                if finish == 'Asphalt':
                    require(part in (side+'_Pavement_Left', side+'_Pavement_Right'), part)
            else:
                require(obj.get('spanId') == 'A1-A2' and part in PRIOR_PARTS[side]
                        and name == 'GH_'+side+'_'+finish, ('unexpected wall user', name, obj.name))
            users[name].append(obj.name)
    require(users.keys() == TARGETS.keys(), ('material scope mismatch', TARGETS.keys()-users.keys()))
    return {name: sorted(users[name]) for name in sorted(users)}


def network_hash(mat):
    """Hash shader connections, input values and texture assignments."""
    tree = mat.node_tree
    nodes, links = [], []
    if tree:
        for n in sorted(tree.nodes, key=lambda item: item.name):
            fields = [n.name, n.bl_idname, n.mute, getattr(n, 'operation', ''),
                      getattr(n, 'blend_type', ''), getattr(getattr(n, 'image', None), 'name', '')]
            for s in n.inputs:
                if s.is_linked or not hasattr(s, 'default_value'):
                    continue
                value = s.default_value
                if hasattr(value, 'name'):
                    value = value.name
                elif not isinstance(value, (float, str, int, bool, type(None))):
                    value = list(value)
                fields.append((s.identifier, value))
            nodes.append(fields)
        links = sorted((l.from_node.name, l.from_socket.identifier,
                        l.to_node.name, l.to_socket.identifier) for l in tree.links)
    data = [mat.name, list(mat.diffuse_color), mat.metallic, mat.roughness, nodes, links]
    return hashlib.sha256(json.dumps(data, ensure_ascii=False).encode()).hexdigest()


def audit_scene(bpy, audit, previous, geometry, city_hash):
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    require(scene.get('inspectionOnly') == SPAN, 'wrong isolated city')
    require(hashlib.sha256(bpy.data.texts['map.json'].as_string().encode()).hexdigest() == city_hash,
            'registry changed')
    # Reuse the r1 checks for every inherited mesh, plus the two clipped
    # overlays and the 112 new parts, which are excluded by inventory().
    require(audit.inventory(scene.objects) == previous['protectedMeshes'], 'protected city mesh changed')
    for name in audit.MASKS:
        arrays = audit.overlay_arrays(scene.objects[name])
        require([hashlib.sha256(a).hexdigest() for a in arrays] == previous['overlaySHA256'][name],
                'road overlay changed ' + name)
    manifest = {(p['part'], p['finish']):p for p in previous['parts']}
    parts = audit.selection(scene, geometry, manifest, previous['geometrySHA256'])
    require(len(parts) == previous['partCount'] == 112, 'incomplete approach')
    slots = []
    for obj in sorted(scene.objects, key=lambda ob: ob.name):
        if obj.type == 'MESH':
            slots.append([obj.name, obj.data.name, [(s.link, s.name) for s in obj.material_slots]])
    return {
        'materialNames': sorted(m.name for m in bpy.data.materials),
        'imageNames': sorted(im.name for im in bpy.data.images if im.source == 'FILE' and im.users),
        'bindingSHA256': hashlib.sha256(json.dumps(slots).encode()).hexdigest(),
        'owners': owners(bpy),
    }


def main():
    import bpy
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ROOT))
    import galhyeon_approach_copy as audit

    require(bpy.app.background and Path(bpy.data.filepath).resolve() == ORIGINAL.resolve(),
            'open the galhyeon-approach/r1 city study in background mode')
    args = sys.argv[sys.argv.index('--')+1:]
    require(len(args) == 1, 'pass one new folder after --')
    output = Path(args[0]).expanduser().resolve()
    require(not output.exists() and not output.is_symlink() and not output.is_relative_to(ORIGINAL.parent),
            'new review folder required outside the r1 city')
    require(not any(output.is_relative_to(p) for p in
                    (ROOT.parents[1]/'packages', ROOT.parent/'web', ROOT.parent/'sites-gwacheon')),
            'choose an isolated review destination')
    prior = ORIGINAL.with_name('context.json')
    geom = R1/'geometry.json'
    evidence = {side: R1/'sources'/('galhyeon-'+side+'-bank-review.json') for side in ('east', 'west')}
    helper = ROOT/'galhyeon_approach_copy.py'
    inputs = {p: digest(p) for p in (ORIGINAL, prior, geom, helper, Path(__file__).resolve(),
                                    ASSETS/'pbr.sha256', ROOT/'surfaces.py', *evidence.values())}
    previous = read(prior)
    require(previous['span'] == SPAN and previous['packedSHA256'] == inputs[ORIGINAL]
            and previous['contextCode'] == inputs[helper] and previous['geometrySHA256'] == inputs[geom],
            'r1 provenance mismatch')
    require(previous['estimate'] and previous['notNavigable'] and not previous['approved']
            and not previous['applied'] and not previous['verifiedElevation'], 'not a pending study')
    geometry = read(geom)
    city_hash = hashlib.sha256(bpy.data.texts['map.json'].as_string().encode()).hexdigest()
    baseline = audit_scene(bpy, audit, previous, geometry, city_hash)
    textures, maps = packed_maps(bpy)
    before = {m.name: network_hash(m) for m in bpy.data.materials}
    changes = {}
    for name, style in TARGETS.items():
        mat = bpy.data.materials[name]
        shader = Shader(mat, textures)
        shader.finish(style, 'A1' if name.startswith('GH_Approach_A1') else 'A2')
        changes[name] = dict(style=style, objects=baseline['owners'][name], nodesAdded=len(shader.created),
                             beforeSHA256=before[name], afterSHA256=network_hash(mat))
    after = {m.name: network_hash(m) for m in bpy.data.materials}
    require({name for name in before if before[name] != after[name]} == set(TARGETS),
            'unintended material change')
    # No duplicate materials, images, UVs, objects or block copies.
    output.mkdir(parents=True, exist_ok=False)
    path = output/ORIGINAL.name
    require('FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True,
                                                     copy=True, relative_remap=False), 'copy failed')
    require('FINISHED' in bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False), 'reopen failed')
    require(audit_scene(bpy, audit, previous, geometry, city_hash) == baseline, 'saved city changed')
    require(packed_maps(bpy)[1] == maps, 'saved textures changed')
    require({m.name: network_hash(m) for m in bpy.data.materials} == after, 'shader round trip failed')
    for p, sha in inputs.items():
        require(digest(p) == sha, 'input changed '+str(p))
    # The previous GLB describes solid-colour geometry. There is deliberately
    # no claim that Blender's procedural network was exported to the web.
    report = dict(previous)
    old_file = report.pop('glb')
    old_glb = report.pop('glbSHA256')
    west, east = read(evidence['west']), read(evidence['east'])
    report.update(
        sourceSHA256=inputs[ORIGINAL], sourceContextSHA256=inputs[prior], packedSHA256=digest(path),
        scope='갈현고가교 접속부 r1의 Blender 검토 사본. 지정된 사면·블록과 접속부 아스팔트의 셰이더만 변경했다.',
        parentStudy=dict(folder=str(ORIGINAL.parent.relative_to(ROOT)), sourceSHA256=previous['sourceSHA256'],
                         sourceContextSHA256=previous['sourceContextSHA256'], glb=old_file, glbSHA256=old_glb),
        shading=dict(
            script=Path(__file__).name, scriptSHA256=inputs[Path(__file__).resolve()],
            inputSHA256={str(p.relative_to(ROOT.parents[1])):h for p,h in inputs.items()},
            textureLicense='https://polyhaven.com/license', maps=maps,
            referenceWest=west['views'], referenceEast=east['photo'], referenceEastViews=east['roadview'],
            coverage='기존 회색 피복, 빗살형 보강재, 계단식 두겁·적갈색 무늬 및 색이 다른 블록은 기존 형상을 따른다.',
            inference='풀·흙 경계와 마모 분포는 높이·기울기·정점 곡률·3차원 잡음에 따른 시각적 추정이다. 현장 측색·실측 자료가 아니다.',
            method='도시 원점 기준 m 단위 삼면 투영. OpenGL 노멀의 기울기를 각 투영축에 맞춰 합성한 뒤 면의 접평면에 투영한다. 아스팔트는 수평 투영한다.',
            limits='재질만 변경했다. 다각형 경계와 얇은 피복의 실제 그림자, 가려진 하단 형상과 지면 높이는 그대로다. 렌더 대조 전이며 도시·보행·배포본에 미반영이다.',
            bankZ= BANK_Z, materialCount=len(baseline['materialNames']), textureCount=len(maps)*3,
            changedMaterials=changes, bindingSHA256=baseline['bindingSHA256'],
            registrySHA256=city_hash, reopened=True, renderReviewed=False, exported=False))
    with (output/'context.json').open('x', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')
    print('Shaded study verified', len(changes), 'materials', report['packedSHA256'])


if __name__ == '__main__':
    main()
