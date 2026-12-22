"""Northwest abutment, cut off at the limit of visible upper detail.

Local metres about A1 pavement crown. +X is the right hand side towards
Seongnam. +Y leads from A1 to P1. build_a1 supplies Z only. Use:

    for obj in wall.build_a1(a1['crownZ']):
        transform(obj, 'A1', 'Abutment', a1, nxt=p1)

No terrain, foundations, road extension, deck markings or pier is authored
here. The deck assembly owns the joint and its two labels.
"""

import itertools
import json
from math import cos, isfinite, pi, sin

import galhyeon_a2_wall as shared
import galhyeon_light_girders as light
from galhyeon_section import Model

KEY = 'A1'
VIEWS = (
    ('1208328186', '2026-04', 3, 0, '삼현로에서 가까운 교각 왼쪽으로 보이는 옅은 회색 사선과 비탈 상부'),
    ('1208328185', '2026-04', 17, 0, '평행한 밝은 거더 아래의 회색 피복과 경사 위 녹지'),
    ('1211803848', '2026-06', 215, 0, '반대측 교대 상부와 식재에 가려진 둑'),
)
# These are display extents in the isolated study, not surveyed measurements.
# The shelf and seats are the existing light-girder interface, reversed in Y.
PARAMETERS = {
    'shelfFront': -shared.PARAMETERS['shelfFront'],
    'shelfBack': -shared.PARAMETERS['shelfBack'],
    **{k: shared.PARAMETERS[k] for k in ('shelfTop', 'shelfDepth', 'shelfOuterX', 'medianGap')},
    'coverInnerX': 5.28,
    'coverOuterX': 15.39,
    'coverUpperY': 1.102,
    'coverCutY': 3.332,
    'coverDrop': 1.794,
    'coverThickness': 0.128,
    'greenRelief': 0.047,
}
FINISH = {
    **{
        k: shared.FINISH[k]
        for k in ('Seat', 'Edge', 'Steel', 'Pad', 'Bolt', 'Cap', 'Pour', 'Joint', 'Recess')
    },
    'PaleGrey': (0.486, 0.491, 0.478, 0, 0.94),
    'Verge': (0.074, 0.126, 0.048, 0, 0.94),
    'Leaf': (0.121, 0.195, 0.049, 0, 0.95),
    'Grass': (0.228, 0.298, 0.092, 0, 0.91),
    'Sage': (0.156, 0.247, 0.083, 0, 0.95),
}
LIMITS = (
    '성남 진행 기준 오른쪽에서 확인한 회색 피복과 위쪽 식재의 일부만 묘사했다. 가려진 반대편의 경사·벽체 마감은 보류했다.',
    '양쪽의 거더 축 7개씩과 받침 간격은 기존 검토용 단면에 맞췄다. 받침 내부와 재질, 지지턱 깊이, 피복 경사·끝선 및 수풀 분포는 사진 비례에 따른 추정이다.',
    '표시된 비탈의 끝은 관찰 범위의 절단면이다. 흙채움·옹벽 하단·기초·접속도로를 만들지 않으며 노출 하부를 실제 통로로 사용하지 않는다.',
)


def sources():
    return {
        'label': KEY,
        'provider': '카카오 로드뷰',
        'views': [
            {
                'panoId': pid,
                'month': month,
                'pan': pan,
                'tilt': tilt,
                'observed': note,
                'url': f'https://map.kakao.com/?panoid={pid}&pan={pan}&tilt={tilt}&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW',
            }
            for pid, month, pan, tilt, note in VIEWS
        ],
        'orientation': '상판 중심을 원점으로 둔다. +Y는 성남 쪽 P1, +X는 그 방향의 오른쪽이다.',
        'girderInterface': {
            k: light.PARAMETERS[k]
            for k in ('centreX', 'bearingOffsetY', 'bearingWidth', 'bearingLength', 'depth', 'endInset')
        },
        'assumedDimensionsM': PARAMETERS,
        'limitations': LIMITS,
        'estimate': True,
        'approved': False,
        'notNavigable': True,
    }


class _Outbound(Model):
    """Reverse only the common ledge and seat geometry, before triangulation.

    Negating the vertices of an already wound mesh would invert its normals.
    Model.prism handles both mirrored sides by winding each face outwards.
    """

    def prism(self, part, mat, a, b):
        if part.startswith('A2_'):
            part = KEY + part[2:].replace('_BearingPrev', '_BearingNext')
            a = [(x, -y, z) for x, y, z in a]
            b = [(x, -y, z) for x, y, z in b]
        super().prism(part, mat, a, b)


def _cover(m):
    # A smooth apron and a small irregular shoulder. These surfaces are in
    # abutment space, with no footprint or height edits to the terrain grid.
    p = PARAMETERS
    left, right = p['coverInnerX'], p['coverOuterX']
    top, cut = p['coverUpperY'], p['coverCutY']
    high = p['shelfTop'] - p['shelfDepth'] + 0.008
    slope = p['coverDrop'] / (cut - top)

    def bed(y):
        return high - (y - top) * slope

    def profile(x, y0, y1, offset, depth):
        return [
            (x, y, bed(y) + z)
            for y, z in ((y0, offset), (y1, offset), (y1, offset - depth), (y0, offset - depth))
        ]

    m.prism(
        'A1_Right_Slope',
        'PaleGrey',
        profile(left, top, cut, 0.0, p['coverThickness']),
        profile(right, top, cut, 0.0, p['coverThickness']),
    )
    # The grass occupies one irregular patch at the upper outside corner.
    # The inclined base of each tuft follows the same plane as the cover.
    edge = (
        (11.292, 1.56),
        (11.96, 1.775),
        (12.54, 1.69),
        (13.162, 1.83),
        (13.56, 2.081),
        (14.17, 2.192),
        (14.83, 2.405),
        (right, 2.751),
    )
    turf_top = top + 0.134
    relief = p['greenRelief']
    for (a, ya), (b, yb) in itertools.pairwise(edge):
        m.prism(
            'A1_Right_Turf',
            'Verge',
            profile(a, turf_top, ya, relief, relief + 0.009),
            profile(b, turf_top, yb, relief, relief + 0.009),
        )
        for i in range(9):
            frac = (i + 0.5) / 9.0
            x = a + (b - a) * frac
            width = ya + (yb - ya) * frac - turf_top
            y = turf_top + width * (0.45 + 0.29 * sin(x * 36.17))
            z = bed(y) + relief - 0.011
            for j in range(3):
                angle = 1.82 * j + 5.39 * x
                h = 0.077 + 0.095 * (0.5 + 0.5 * sin(j * 2.31 + x * 13.4))
                a0 = [
                    (x + dx, y + dy, z - dy * slope)
                    for dx, dy in ((-0.011, -0.009), (0.013, -0.006), (0.002, 0.012))
                ]
                tip = (x + 0.04 * cos(angle), y + 0.032 * sin(angle), z + h)
                a1 = [
                    (tip[0] + dx, tip[1] + dy, tip[2] - dy * slope)
                    for dx, dy in ((-0.0025, -0.002), (0.0029, -0.0015), (0.0003, 0.0026))
                ]
                m.prism('A1_Right_Grass', 'Grass' if j == 0 else 'Sage', a0, a1)
    # Small low clumps belong to the upper cover, never to the ground trees.
    for i, (x, y, r, h) in enumerate(
        (
            (12.041, 1.431, 0.137, 0.154),
            (12.83, 1.506, 0.209, 0.243),
            (13.228, 1.524, 0.176, 0.204),
            (13.964, 1.581, 0.221, 0.28),
            (14.297, 1.83, 0.254, 0.283),
            (14.876, 1.605, 0.256, 0.328),
            (15.144, 1.994, 0.185, 0.195),
        )
    ):
        levels = []
        for dz, scale in ((-0.018, 0.63), (0.36, 1.0), (0.77, 0.786), (1.0, 0.312)):
            ring = []
            for j in range(8):
                t = j * pi / 4 + i * 0.59
                u = x + r * cos(t) * scale
                v = y + r * sin(t) * scale * 0.83
                ring.append((u, v, bed(v) + relief + h * dz))
            levels.append(ring)
        for j in range(3):
            m.prism('A1_Right_Shrub', 'Verge' if j == 0 else 'Leaf', levels[j], levels[j + 1])


def make_a1():
    """Return a pure, closed numerical model in A1-local metres."""
    model = _Outbound()
    for side, sign in (('Left', -1), ('Right', 1)):
        shared._shelf(model, side, sign)
    _cover(model)
    expected = {f'A1_{side}_BearingNext{i}' for side in ('Left', 'Right') for i in range(1, 8)}
    actual = {name for name, _ in model.parts if '_Bearing' in name}
    if actual != expected or any(
        not name.startswith('A1_') or key not in FINISH for name, key in model.parts
    ):
        raise ValueError('A1 bearing row or material contract changed')
    return model


def _material(bpy, key):
    name = 'GH_A1_' + key
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.get('a1Finish') == key:
        return mat
    mat = bpy.data.materials.new(name)
    mat['a1Finish'] = key
    mat.use_nodes = True
    red, green, blue, metal, rough = FINISH[key]
    rgba = (red, green, blue, 1.0)
    mat.diffuse_color = rgba
    node = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    node.inputs['Base Color'].default_value = rgba
    node.inputs['Metallic'].default_value = metal
    node.inputs['Roughness'].default_value = rough
    return mat


def build_a1(crownZ=0.0):
    """Lift into the line assembly's Z space, with XY and longitudinal fit left to it."""
    import bpy

    if not isfinite(crownZ):
        raise ValueError('A1 requires a finite pavement elevation')
    model = make_a1()
    collection = bpy.data.collections.new('GH_A1_Abutment')
    bpy.context.scene.collection.children.link(collection)
    collection['evidence'] = json.dumps(sources(), ensure_ascii=False, separators=(',', ':'))
    materials = {}
    result = []
    for (part, finish), (verts, faces) in model.parts.items():
        name = 'GH_' + part + '_' + finish
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([(x, y, z + crownZ) for x, y, z in verts], [], faces)
        mesh.update()
        if mesh.validate() or len(mesh.polygons) != len(faces):
            raise ValueError('Invalid A1 mesh ' + name)
        if finish not in materials:
            materials[finish] = _material(bpy, finish)
        mesh.materials.append(materials[finish])
        obj = bpy.data.objects.new(name, mesh)
        obj['part'] = part
        obj['finish'] = finish
        obj['estimate'] = True
        obj['notNavigable'] = True
        obj['source'] = 'Kakao 2026-04 1208328186, 1208328185 / 2026-06 1211803848'
        obj['scope'] = 'A1 upper bearing ledges and visible slope only. Unverified foundations omitted.'
        collection.objects.link(obj)
        result.append(obj)
    return result
