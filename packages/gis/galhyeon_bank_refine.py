"""Visibility only. No mesh edits, inferred earthworks, or scene generation.

Run .venv/bin/python -B galhyeon_bank_refine.py --check in packages/gis.
--write regenerates only galhyeon-bank-visibility.json for the archived r1 pair.
"""

import argparse
import json
import mmap
from collections import defaultdict

import numpy as np
import shapely as sh

from galhyeon_abutment import clean
from test_galhyeon_section import read_glb
from test_galhyeon_span import (
    ORIGIN,
    ROOT,
    Site,
    close,
    digest,
    enu_matrix,
    load,
    require,
)

ARCHIVE = ROOT.parents[1] / 'apps/blender/review-queue/infrastructure'
WHOLE = ARCHIVE / 'galhyeon-whole/r1'
APRON = ARCHIVE / 'galhyeon-approach/r1'
REPORT = ROOT / 'galhyeon-bank-visibility.json'
GROUND = ROOT / 'generated/terrain.json'
JOINT = ROOT / 'galhyeon-abutment-review.json'
KEY = 'Galhyeon-A1-A2.glb'
FRONT = -4.067
EPS = 5e-5


def facing(raw):
    """Read only the original red and grey block meshes in global ENU."""
    doc, access = read_glb(raw)
    result = defaultdict(list)
    for node in doc['nodes']:
        extra = node.get('extras', {})
        if extra.get('part') != 'A2_Left_Facing':
            continue
        require(extra['segment'] == 'A2' and not node.get('children'), 'Unexpected transform')
        mat = enu_matrix(node)
        for prim in doc['meshes'][node['mesh']]['primitives']:
            p = access(prim['attributes']['POSITION'], True) @ mat[:3, :3].T + mat[:3, 3]
            result[extra['finish']].append(p[access(prim['indices'], False)])
    require(set(result) == {'Cool', 'Pale', 'Grey', 'Clay', 'Burnt'}, 'Facing changed')
    return {k: np.concatenate(v) for k, v in result.items()}


def cut(tri, y):
    """Clip one triangle to the half space y < target, returning its fan."""
    pts = []
    for i, p in enumerate(tri):
        q = tri[(i + 1) % 3]
        if p[1] < y:
            pts.append(p)
        if (p[1] < y) != (q[1] < y):
            pts.append(p + (q - p) * (y - p[1]) / (q[1] - p[1]))
    return [[pts[0], pts[i], pts[i + 1]] for i in range(1, len(pts) - 1)]


class Study:
    def __init__(self):
        self.g = load(APRON / 'geometry.json')
        self.east = load(APRON / 'sources/galhyeon-east-bank-review.json')
        self.base = load(WHOLE / 'metadata.json')
        self.record = load(APRON / 'city/context.json')
        self.joint = load(JOINT)
        require(self.g['estimate'] and not self.g['applied'] and not self.g['approved'], 'Not a trial')
        require(self.g['datumM'] == 55 and self.g['crs'] == 'EPSG:5186', 'Coordinate system')
        close(self.g['origin'], ORIGIN, 'Map origin')
        require(self.record['geometrySHA256'] == digest(APRON / 'geometry.json'), 'Wrong approach input')
        require(
            self.g['parentSHA256'] == load(WHOLE / 'city/context.json')['packedSHA256'], 'Wrong parent'
        )
        require(self.base['outputs'][KEY] == digest(WHOLE / KEY), 'Wrong bridge GLB')
        require(
            self.g['sources']['galhyeon-east-bank-review.json']
            == digest(APRON / 'sources/galhyeon-east-bank-review.json'),
            'Wrong bank inputs',
        )
        require(
            self.east['inputs']['packages/gis/generated/terrain.json'] == digest(GROUND),
            'Ground changed',
        )
        a = self.g['rows']['A2'][0]
        self.origin = np.array([*a['centre'], a['crownZ']])
        self.basis = np.eye(3)
        self.basis[:2, :2] = np.array([a['across'], a['along']]).T
        self.inv = np.linalg.inv(self.basis)
        self.scale = np.linalg.norm(self.basis[:, 0])
        self.p = self.base['wallSources']['A2']['assumedDimensionsM']
        close(self.p['faceY'] - 0.022, FRONT, 'Expected original facing')
        with (
            (WHOLE / KEY).open('rb') as stream,
            mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as raw,
        ):
            walls = facing(raw)
        self.targets = self.classify(walls)
        self.bounds = np.asarray(sh.total_bounds(list(self.targets.values()))).reshape(2, 2)
        self.parts = {
            p['material']: p
            for p in self.g['parts']
            if p['name'].startswith(('A2_Apron', 'A2_LowerFacing'))
        }
        self.tri = {k: self.local(np.array(p['vertices'])[p['faces']]) for k, p in self.parts.items()}
        require(
            len(self.tri) == 7 and sum(map(len, self.tri.values())) == self.east['checks']['triangles'],
            'Bank changed',
        )
        self.screen = self.clip(np.concatenate(list(self.tri.values())))
        triangles = []
        for key, (v, f) in load(GROUND)['layers'].items():
            if not f or key.startswith('Highway_'):
                continue
            t = np.array(v, dtype='f')[f].astype(float)
            t = t[np.linalg.norm(t[:, :, :2] - self.origin[:2], axis=2).min(1) < 135]
            if len(t):
                triangles.append(t[sh.area(sh.polygons(t[:, :, :2])) > 1e-9])
        self.ground = object.__new__(Site)
        self.ground.tri = np.concatenate(triangles)
        self.ground.index = sh.STRtree(sh.polygons(self.ground.tri[:, :, :2]))

    def local(self, x):
        return (x - self.origin) @ self.inv.T

    def world(self, x):
        return self.origin + x @ self.basis.T

    def ground_z(self, xy):
        return self.ground.heights(np.array([xy]))[0]

    def classify(self, walls):
        # Use terrace-specific row indices. A fixed Z cut would mistake the
        # upper point of the lozenge for the lower part of a neighbouring band.
        p = self.p
        counts, levels = np.asarray(p['terraces']).T
        limits = p['leftEndX'] + np.cumsum(counts) * p['blockPitch']
        groups = defaultdict(list)
        for mat, f in walls.items():
            tri = self.local(f)
            flat = tri[np.all(abs(tri[:, :, 1] - FRONT) < EPS, axis=1)]
            cen = flat.mean(axis=1)
            top = levels[np.searchsorted(limits, cen[:, 0])] - p['capDepth']
            row = np.floor((top - cen[:, 2]) / p['courseHeight']).astype(int)
            require(row.min() >= 0 and row.max() < 9, 'Invalid block row')
            faces = sh.polygons(flat[:, :, [0, 2]])
            if mat in ('Clay', 'Burnt'):
                require(set(row) <= {1, 3, 4, 5, 6, 7}, 'Review colour rows')
                groups['redBand'].extend(faces[row == 1])
                groups['lozenge'].extend(faces[row != 1])
            else:
                groups['grey'].extend(faces)
        out = {k: sh.union_all(v, grid_size=1e-7) for k, v in groups.items()}
        require(all(g.is_valid and g.area > 0 for g in out.values()), 'Missing wall material')
        return out

    @staticmethod
    def clip(tri):
        """Only objects in front of the actual wall face can obscure it."""
        triangles = tri[tri[:, :, 1].min(1) < FRONT]
        inside = triangles[:, :, 1].max(1) < FRONT
        edge = [tr for p in triangles[~inside] for tr in cut(p, FRONT)]
        return np.concatenate([triangles[inside], edge]) if edge else triangles

    def projection(self, c):
        x, y, z = c
        require(y < self.screen[:, :, 1].min(), 'Camera behind/inside clipping volume')
        # Project the clipped triangles onto local wall coordinates x,z.
        xy = [x, z] + (self.screen[:, :, [0, 2]] - [x, z]) * ((FRONT - y) / (self.screen[:, :, 1:2] - y))
        keep = ((xy.min(1) <= self.bounds[1]) & (xy.max(1) >= self.bounds[0])).all(1)
        polys = sh.polygons(xy[keep])
        return sh.union_all(polys[sh.area(polys) > 1e-10], grid_size=1.0e-7)

    def coverage(self, eye):
        c = self.local(eye)
        result = {
            'eye': eye,
            'a2LocalEye': c,
            'heightAboveModelGroundM': eye[2] - self.ground_z(eye[:2]),
        }
        if c[1] >= FRONT:
            return {**result, 'side': 'behindFacing', 'occludedPercent': None}
        mask = self.projection(c)
        result.update(
            side='inFront',
            occludedPercent={
                k: 100 * g.intersection(mask).area / g.area if not mask.is_empty else 0.0
                for k, g in self.targets.items()
            },
        )
        return result

    def plane_contact(self):
        # For a candidate intersection, the face and the triangle must overlap
        # in all three coordinates. Then intersect the section on the panel.
        out = {}
        for mat, tri in self.tri.items():
            sect = tri[(tri[:, :, 1].min(1) < FRONT) & (tri[:, :, 1].max(1) > FRONT)]
            lines = []
            for t in sect:
                a = []
                for i, p in enumerate(t):
                    q = t[(i + 1) % 3]
                    if (p[1] < FRONT) != (q[1] < FRONT):
                        a.append((p + (q - p) * (FRONT - p[1]) / (q[1] - p[1]))[[0, 2]])
                lines.append(a)
            if lines:
                mask = sh.union_all(sh.linestrings(lines))
                out[mat] = {k: g.distance(mask) for k, g in self.targets.items()}
                require(
                    all(g.disjoint(mask) for g in self.targets.values()), 'Front surface intersection'
                )
        return out

    def sections(self):
        # Vertex order and 12 cells per section belong to the archived mesh.
        def v(key):
            return np.asarray(self.parts[key]['vertices'])

        count = self.east['checks']['toePoints']
        soil = v('BankSoil')[: count * 13].reshape(count, 13, 3)
        dark = v('BankMoss')[: count * 3].reshape(count, 3, 3)
        require(len(v('BankSoil')) == count * 26 and len(v('BankMoss')) == count * 6, 'Ridge revision')
        result = []
        for row in self.east['sections']:
            i = np.linalg.norm(soil[:, 0] - row['crest'], axis=1).argmin()
            close(soil[i, 0], row['crest'], 'Crest mismatch')
            close(soil[i, -1], row['meshEnd'], 'Toe mismatch')
            result.append(
                {
                    'distanceM': row['distanceM'],
                    'crest': soil[i, 0],
                    'toe': soil[i, -1],
                    'mossFrom': dark[i, 0],
                    'mossTo': dark[i, -1],
                    'mossWidthM': np.linalg.norm(np.diff(dark[i], axis=0), axis=1).sum(),
                    'horizontalM': row['runM'],
                    'inclinationDeg': row['fullInclinationDeg'],
                }
            )
        return result


def captures(study, folder, names):
    details = load(folder / 'city/renders/cameras.json')
    city = load(folder / 'city/context.json')['packedSHA256']
    out = {}
    for name in names:
        x = details[name]
        require(
            city == x['city'] and digest(folder / 'city/renders' / x['file']) == x['sha256'],
            'Different image',
        )
        out[name] = {**x, 'computedWithAddedBank': study.coverage(x['view'][1])}
    return out


def solution():
    st = Study()
    renders = captures(st, APRON, ('south-bank', 'south-above'))
    prior = captures(st, WHOLE, ('a2-blocks', 'a2-bearing'))
    roadviews = {}
    for pid, pan in (
        ('1211808401', 152),
        ('1211808405', 139),
        ('1211808411', 140),
        ('1211807974', 191),
        ('1211807885', 234),
    ):
        xy = np.asarray(st.joint['cameras'][pid]['xy']) - ORIGIN
        z = (
            next(r['modelGridM'] for r in st.joint['groundFit']['verticalCheck'] if r['panoId'] == pid)
            - 55
        )
        roadviews[pid] = {
            'pan': pan,
            'tilt': 0,
            'date': '2026-06',
            'url': f'https://map.kakao.com/?panoid={pid}&pan={pan}&tilt=0&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW',
            'gridZ': z,
            'assumedEyeLevels': [st.coverage([*xy, z + h]) for h in (1.65, 2.45, 3.25)],
        }
    # Horizontal face normal avoids an apparent vertical edge skew.
    plinth = st.world(np.array([-8.13, FRONT, -7.0]))
    across = st.basis[:2, 0] / st.scale
    pos = plinth[:2] + 20.0 * np.array([across[1], -across[0]])
    eye = [*pos, st.ground_z(pos) + 1.65]
    view = ['Ground', eye, plinth, 29, [-0.8, 0.4, 1.05]]
    direct = st.coverage(eye)
    require(max(direct['occludedPercent'].values()) < 0.001, 'Inspect alternate front camera')
    require(
        renders['south-bank']['computedWithAddedBank']['occludedPercent']['lozenge'] > 0,
        'Confirm oblique sightline',
    )
    return clean(
        {
            'asOf': '2026-12-16',
            'estimate': True,
            'applied': False,
            'approved': False,
            'modifiedGeometry': False,
            'crs': 'EPSG:5186',
            'origin': ORIGIN,
            'datumM': 55,
            'scope': '갈현고가교 A2 좌측 r1 기존 옹벽과 접속부 r1 사면의 상대 시야',
            'inputs': {
                str(file.relative_to(ROOT.parents[1])): digest(file)
                for file in (
                    WHOLE / KEY,
                    WHOLE / 'metadata.json',
                    APRON / 'geometry.json',
                    APRON / 'city/context.json',
                    APRON / 'sources/galhyeon-east-bank-review.json',
                    JOINT,
                    GROUND,
                )
            },
            'frontY': FRONT,
            'frontAreaM2': {k: g.area * st.scale for k, g in st.targets.items()},
            'planeSectionMinLocalDistanceM': st.plane_contact(),
            'sitePhoto': st.base['wallSources']['A2']['photo'],
            'currentRenders': renders,
            'priorRenders': prior,
            'roadviewChecks': roadviews,
            'suggestedView': {
                'view': view,
                'estimated': True,
                'rendered': False,
                'diagnosticOnly': True,
                'coverage': direct,
            },
            'sections': st.sections(),
            'observations': [
                '원래 a2-blocks와 a2-bearing에는 적갈색 띠와 마름모 1개가 보인다. 당시에는 원래 9단 아래가 비어 있었다.',
                '새 south-bank에서 북동 사면이 화면을 채우고 옹벽의 붉은 가로띠 일부만 오른쪽 상단에 비스듬히 보인다. south-above는 옹벽의 뒤쪽이다.',
                '두 화면에서 사면 중앙 짙은 녹색 띠와 위·아래 가는 흙색 띠가 이어진다. 이는 색이 다른 삼각망 경계다.',
            ],
            'method': [
                '기존 GLB의 A2_Left_Facing 정면을 두겁 높이별 단으로 나눴다. 2번째 적색 단은 가로띠이며 아래 적색 단은 마름모다. 모서리 면과 줄눈은 제외한다.',
                '추가 사면과 하부 블록 삼각형을 기존 벽 앞면에서 잘라 시점별로 앞면에 투영하고 합집합과 실색 영역이 겹친 면적의 비율을 계산했다. 화면 픽셀 점유율이 아니다.',
                '시점이 앞면 뒤에 있으면 판독을 보류했다. 기존 벽 평면을 지나는 단면은 정면과 직접 교차하지 않아야 한다. 단면 최단거리는 국소 x·z 좌표 기준이다.',
                '기존 렌더와 새 렌더의 실제 구도를 구분했다. 각 수치에는 추가한 사면을 포함했다. 원래 사진과 렌더에 없는 임의 카메라는 제안으로만 표시했다.',
            ],
            'limits': [
                '로드뷰 평면 좌표와 2026년 6월의 영상 판독은 기록된 근거를 사용했다. 높이는 기존 추정 격자에 1.65m·2.45m·3.25m를 더한 가정이다. 실제 촬영 위치의 수직 보정은 미상이다.',
                '추가 사면에 의한 가림만 계산했다. 거더·교각·다른 건물·수목과 카메라 화각, 그림자, 픽셀 해상도는 별도다. 추천 시점은 보행 지점이나 현장 측량점이 아니다.',
                '단면의 짙은 띠는 BankMoss의 재질 구분이다. 실제 풀 군락의 높이·폭·경계는 확인되지 않았다. 25m 단면 이후는 미연결이며 형상과 재질은 바꾸지 않았다.',
            ],
        }
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument('--write', action='store_true')
    choice.add_argument('--check', action='store_true')
    args = parser.parse_args()
    result = solution()
    if args.write:
        REPORT.write_text(
            json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8'
        )
    else:
        require(load(REPORT) == result, 'Stored A2 view diagnostic differs')
    for key, d in {**result['currentRenders'], **result['priorRenders']}.items():
        print(key, d['computedWithAddedBank']['occludedPercent'])
    print('Front view', result['suggestedView'])


if __name__ == '__main__':
    main()
