"""A2 visual study, with the pavement centre as (0,0,0), metres.

+Y is southeast, towards Seongnam. The end of the P12 span is at y=0
and the incoming girders are at y<0. +X is to the traveller's right.
make_a2() returns local, closed geometry only. build_a2(top_z) only lifts
it into the parent's elevation frame. Apply plan placement and skew once:

    for obj in wall.build_a2(a2['crownZ']):
        transform(obj, 'A2', 'Abutment', a2, prev=p12)

The parent's normal BearingPrev pass fits each upper shoe to the incoming
girder's longitudinal slope. This module supplies no deck, beams, columns,
joint signage, approach road, terrain, access or buried foundation.
"""

import itertools
import json
from math import cos, isfinite, sin

import galhyeon_light_girders as light
from galhyeon_girders import _deck
from galhyeon_line_piers import _light_bearing
from galhyeon_piers import FINISH as SUPPORT_FINISH
from galhyeon_section import REF, Model

# The city image shows the treatment at the waterside end. It does not
# identify any absolute level, the extents of the wall or all the seats.
PHOTO = {
    'key': '2046-1',
    'date': '2026-04-20',
    'publisher': '과천시',
    'url': 'https://www.gccity.go.kr/portal/newsList/view.do?idx=2046&mId=0301140000',
    'sha256': '8fb77c1f4cd9cc4beada451086027e6da4735bf59cbab9d319dd5896a66a7619',
    'observed': '평행한 밝은 보 끝과 받침부, 줄무늬 경사면, 계단식 두겁과 회색 블록 위 적갈색 띠·마름모 무늬',
}
VIEWS = (
    ('1211808405', 153, 0),
    ('1211808401', 163, 0),
    ('1211808411', 140, 0),
    ('1211807974', 191, 0),
    ('1211807885', 243, 0),
)
OBSERVED = (
    '좌측 거더 끝의 받침부, 녹색 비탈면 일부, 경사면의 반복 줄과 옹벽 상단 단차·가로띠, 윗면의 풀과 수풀'
)
LIMITS = (
    '단면 치수와 반복 개수, 색상·줄눈·단차는 비교용 추정이다. 방위와 실제 기초 위치는 실측하지 않았다.',
    '14개 받침은 기존 검토 모형의 7개씩 두 줄 거더 단면에 맞춘다. 개별 받침 내부는 사진에서 식별되지 않는다.',
    '좌측에 보이는 비탈·옹벽의 상부만 표현한다. 가려진 우측은 거더 접속부와 지지턱만 남긴다.',
    '옹벽 저면과 지형 사이의 빈 공간은 미확인 영역이다. 토공, 지중부, 도로변 난간의 연장과 통행은 구현하지 않는다.',
)
# All local dimensions other than the shared girder interface are adjustable
# estimates. A narrow cutaway stops well above the paths in the lower city.
PARAMETERS = {
    'shelfFront': -1.226,
    'shelfBack': 0.241,
    'shelfTop': -2.354,
    'shelfDepth': 0.504,
    'shelfOuterX': 15.424,
    'medianGap': 0.088,
    'faceY': -4.045,
    'leftEndX': -15.57,
    'blockPitch': 0.465,
    'courseHeight': 0.215,
    'courses': 9,
    'faceDepth': 0.241,
    'capDepth': 0.123,
    'slopeThickness': 0.153,
    # Number of block modules, elevation of wall cap. X increases rightward
    # from the exposed left edge to the centre of the abutment.
    'terraces': ((5, -4.911), (5, -4.743), (14, -4.574), (8, -4.727)),
}
FINISH = {
    **{k: SUPPORT_FINISH[k] for k in ('Seat', 'Edge', 'Steel', 'Pad', 'Bolt', 'Cap', 'Pour')},
    'Joint': (0.101, 0.106, 0.106, 0.01, 0.94),
    'Shadow': (0.056, 0.067, 0.071, 0, 0.95),
    'Recess': (0.175, 0.179, 0.173, 0, 0.91),
    'Grey': (0.416, 0.407, 0.371, 0, 0.92),
    'Pale': (0.524, 0.517, 0.469, 0, 0.88),
    'Cool': (0.379, 0.388, 0.382, 0, 0.93),
    'Earth': (0.337, 0.305, 0.268, 0, 0.97),
    'Clay': (0.325, 0.152, 0.103, 0, 0.89),
    'Burnt': (0.227, 0.114, 0.086, 0, 0.93),
    'Slope': (0.326, 0.293, 0.278, 0, 0.95),
    'Sleeper': (0.462, 0.439, 0.408, 0, 0.91),
    'Moss': (0.152, 0.209, 0.076, 0, 0.98),
    'Green': (0.074, 0.196, 0.097, 0, 0.97),
    'Blade': (0.222, 0.291, 0.087, 0, 0.96),
}


def sources():
    return {
        'photo': PHOTO,
        'month': '2026-06',
        'observations': OBSERVED,
        'urls': [
            f'https://map.kakao.com/?panoid={pid}&pan={pan}&tilt={tilt}&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW'
            for pid, pan, tilt in VIEWS
        ],
        'limitations': LIMITS,
        'assumedDimensionsM': PARAMETERS,
        'girderInterface': {
            k: light.PARAMETERS[k]
            for k in ('centreX', 'bearingOffsetY', 'bearingWidth', 'bearingLength', 'depth', 'endInset')
        },
        'estimate': True,
        'approved': False,
    }


def _shelf(m, side, sign):
    """Mirror just the upper seating ledge, not a full-height lower wall."""
    p = PARAMETERS
    inner = p['medianGap'] / 2
    outer = p['shelfOuterX']
    top = p['shelfTop']
    bottom = top - p['shelfDepth']
    face, back = p['shelfFront'], p['shelfBack']

    def section(x):
        # Eased front arris and a short lower return.
        return [
            (x, face + 0.042, top),
            (x, back, top),
            (x, back, bottom),
            (x, face + 0.104, bottom),
            (x, face, bottom + 0.104),
            (x, face, top - 0.042),
        ]

    part = f'A2_{side}_Ledge'
    m.prism(part, 'Cap', section(sign * inner), section(sign * outer))
    for z, material, depth, h in (
        (top - 0.083, 'Edge', 0.018, 0.039),
        (bottom + 0.143, 'Joint', 0.009, 0.018),
    ):
        m.box(
            part,
            material,
            sign * (outer + inner) / 2,
            face - depth / 2,
            z,
            outer - inner - 0.052,
            depth,
            h,
        )
    # The end face stays behind y=0, outside the existing movement trough.
    # Follow the actual deck underside at its transverse slope break.
    key = f'A2_{side}_Stop'

    def back_face(x):
        ceiling = _deck(x, 0.0) - 0.035
        return [
            (x, 0.022, top),
            (x, back, top),
            (x, back, ceiling),
            (x, 0.051, ceiling),
            (x, 0.022, ceiling - 0.029),
        ]

    cuts = (inner, REF['flatCrown'], outer)
    for a, b in itertools.pairwise(cuts):
        m.prism(key, 'Pour', back_face(sign * a), back_face(sign * b))
    axes = light.PARAMETERS['centreX']
    if len(axes) != 7:
        raise ValueError('Review the A2 seat positions for the revised girder row')
    y = -light.PARAMETERS['bearingOffsetY']
    for i, u in enumerate(axes, 1):
        x = sign * u
        _light_bearing(m, f'A2_{side}_BearingPrev{i}', x, y, top, light.girder_bottom(x, 0.0))
        if i < len(axes):
            joint = sign * (u + axes[i]) * 0.5
            m.box(part, 'Pour', joint, face - 0.005, top - 0.233, 0.017, 0.009, 0.309)
            # Short, recessed line on the upper back face at the same joint.
            m.box(key, 'Recess', joint, 0.019, top + 0.531, 0.011, 0.008, 0.953)


def _block(m, x0, x1, z0, z1, y, finish):
    """A shallow bevel around the visible face of a modular wall unit."""

    def outline(d, inset):
        l, r = x0 + inset, x1 - inset
        b, t = z0 + inset, z1 - inset
        k = 0.014
        return [
            (x, d, z)
            for x, z in (
                (l + k, b),
                (r - k, b),
                (r, b + k),
                (r, t - k),
                (r - k, t),
                (l + k, t),
                (l, t - k),
                (l, b + k),
            )
        ]

    m.prism('A2_Left_Facing', finish, outline(y + 0.018, 0), outline(y - 0.022, 0.009))


def _course(m, a, b, cap, first):
    p = PARAMETERS
    y = p['faceY']
    depth = p['faceDepth']
    pitch = p['blockPitch']
    rise = p['courseHeight']
    high = cap - p['capDepth']
    low = high - p['courses'] * rise
    m.box(
        'A2_Left_WallBand',
        'Recess',
        (a + b) / 2,
        y + depth / 2,
        (low + high) / 2,
        b - a,
        depth,
        high - low,
    )
    count = round((b - a) / pitch)
    for row in range(p['courses']):
        top = high - row * rise
        for j in range(count + row % 2):
            left = a + (j - 0.5 * (row % 2)) * pitch
            right = min(left + pitch, b)
            left = max(left, a)
            # Stagger blocks, leaving vertical slots and one reddish band.
            # The inset lozenge is a colour detail on the visible courses.
            x = first + j + 0.5 - 0.5 * (row % 2)
            diamond = abs(abs(x - 14.5) + abs(row - 5) - 2) < 0.51
            if row == 1 or diamond:
                colour = 'Burnt' if j % 5 == 3 else 'Clay'
            else:
                colour = ('Grey', 'Cool', 'Grey', 'Pale', 'Grey', 'Pale', 'Cool')[
                    (7 * first + 3 * j + 2 * row) % 7
                ]
            _block(m, left + 0.018, right - 0.018, top - rise + 0.005, top - 0.005, y, colour)
    for j in range(count):
        left = a + j * pitch
        m.box(
            'A2_Left_Coping',
            'Pale',
            left + pitch / 2,
            y + 0.144,
            cap - p['capDepth'] / 2,
            pitch - 0.007,
            0.383,
            p['capDepth'],
        )
    m.box('A2_Left_Coping', 'Joint', (a + b) / 2, y - 0.021, high - 0.009, b - a - 0.008, 0.019, 0.014)


def _bank(m, a, b, cap, first):
    """Partial striped slope looking towards A2. Leave the right bank open."""
    p = PARAMETERS
    foot = p['faceY'] + 0.301
    crest = p['shelfFront'] + 0.112
    z0 = cap - 0.027
    z1 = p['shelfTop'] - p['shelfDepth'] + 0.016

    def panel(x, offset, depth):
        return [
            (x, foot, z0 + offset - depth),
            (x, crest, z1 + offset - depth),
            (x, crest, z1 + offset),
            (x, foot, z0 + offset),
        ]

    m.prism('A2_Left_Slope', 'Slope', panel(a, 0, p['slopeThickness']), panel(b, 0, p['slopeThickness']))
    count = round((b - a) / p['blockPitch'])
    for i in range(count):
        x = a + (i + 0.5) * p['blockPitch']
        tone = 'Green' if first + i < 3 else 'Sleeper'
        width = 0.358 if tone == 'Green' else 0.183
        m.prism(
            'A2_Left_SlopeStrips',
            tone,
            panel(x - width / 2, 0.021, 0.023),
            panel(x + width / 2, 0.021, 0.023),
        )
    if first == 0:
        # Limited planting relief at the visible outer shoulder. There is
        # no second wing, forest mask or terrain operation in this module.
        m.prism('A2_Left_Turf', 'Moss', panel(a, 0.031, 0.037), panel(a + 0.242, 0.031, 0.037))
        for i in range(24):
            f = (i + 0.5) / 24
            y = foot + (crest - foot) * f
            x = a + 0.112 + 0.048 * sin(i * 2.41)
            z = z0 + (z1 - z0) * f + 0.022
            for j in range(3):
                angle = i * 1.38 + j * 2.07
                ux, uy = 0.041 * cos(angle), 0.041 * sin(angle)
                h = 0.085 + 0.091 * (0.5 + 0.5 * sin(i * 3.25 + j))

                def blade(t, rad, x=x, y=y, z=z, ux=ux, uy=uy, h=h):
                    return [
                        (x + t * ux + dx * rad, y + t * uy + dy * rad, z + t * h)
                        for dx, dy in ((1, 0), (-0.5, 0.866), (-0.5, -0.866))
                    ]

                m.prism(
                    'A2_Left_Grass', 'Blade' if j == 1 else 'Green', blade(0, 0.022), blade(1, 0.004)
                )


def make_a2():
    """Numerical model in A2 local metres. Every part consists of closed solids."""
    m = Model()
    for side, sign in (('Left', -1), ('Right', 1)):
        _shelf(m, side, sign)
    x = PARAMETERS['leftEndX']
    first = 0
    for count, top in PARAMETERS['terraces']:
        end = x + count * PARAMETERS['blockPitch']
        if end > 0:
            raise ValueError('Retaining detail would cross the centreline')
        _course(m, x, end, top, first)
        _bank(m, x, end, top, first)
        first += count
        x = end
    return m


def _material(bpy, key):
    name = 'GH_A2_' + key
    existing = bpy.data.materials.get(name)
    if existing is not None and existing.get('a2Finish') == key:
        return existing
    mat = bpy.data.materials.new(name)
    mat['a2Finish'] = key
    mat.use_nodes = True
    red, green, blue, metal, rough = FINISH[key]
    rgba = (red, green, blue, 1.0)
    mat.diffuse_color = rgba
    node = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    node.inputs['Base Color'].default_value = rgba
    node.inputs['Metallic'].default_value = metal
    node.inputs['Roughness'].default_value = rough
    return mat


def build_a2(top_z=0.0):
    """Link to the current working copy only. Parent places the local plan axes."""
    import bpy

    if not isfinite(top_z):
        raise ValueError('Expected a finite A2 crown elevation')
    model = make_a2()
    group = bpy.data.collections.new('GH_A2_Abutment')
    bpy.context.scene.collection.children.link(group)
    group['evidence'] = json.dumps(sources(), ensure_ascii=False, separators=(',', ':'))
    materials = {}
    items = []
    for (part, finish), (verts, faces) in model.parts.items():
        name = 'GH_' + part + '_' + finish
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([(x, y, z + top_z) for x, y, z in verts], [], faces)
        mesh.update()
        if mesh.validate() or len(mesh.polygons) != len(faces):
            raise ValueError('Invalid A2 mesh ' + name)
        if finish not in materials:
            materials[finish] = _material(bpy, finish)
        mesh.materials.append(materials[finish])
        obj = bpy.data.objects.new(name, mesh)
        obj['part'] = part
        obj['finish'] = finish
        obj['estimate'] = True
        obj['notNavigable'] = True
        obj['scope'] = 'A2 upper abutment study. Unverified lower extent and right bank omitted.'
        obj['source'] = (
            'Kakao 2026-06 ' + ', '.join(pid for pid, _, _ in VIEWS) + ' and Gwacheon photo 2046-1'
        )
        group.objects.link(obj)
        items.append(obj)
    return items
