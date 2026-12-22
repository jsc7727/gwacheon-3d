"""Rebuild this r3 inspection gallery offline, without changing the queue.

Run with --check to compare existing files, and --require-all to require
a signed-off decision (approved or held) for every assembly.
"""

import argparse
import hashlib
import json
import math
import os
import struct
import zlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
BATCH = '20261216-local'
QUEUE = HERE.parents[2] / 'review-queue' / BATCH / 'r3'
KST = timezone(timedelta(hours=9))
STATUS = {'approved': '승인', 'held': '보류', 'pending': '판정 대기'}
# Human-readable labels are navigation aids only. No result is inferred from
# these labels, a proposed camera, or the presence of a PNG on disk.
LABELS = {
    'B_13012': '6나길 30 · 석판 모서리',
    'B_12532': '6나길 78-5 · 필로티와 남동측 벽',
    'B_13272': '재정희하우스 · Sunhaus',
    'B_12191': '카사벨라',
    'B_12371': '7다길 12 · 미용실과 꽃집',
    'B_14093': '7마길 8 · WASHENJOY',
    'B_462': '가일로 38 · 모따기 상가',
    'B_4037': '가일로 40 · 후퇴한 점포',
}
TITLES = {
    'lane6-30': '서북측 전경',
    'lane6-30-glass': '전면 통유리',
    'lane6-30-angle': '사선 모서리와 루버',
    'lane6-sw': '남서쪽 벽',
    'lane6-sw-entry': '남서측 출입부',
    'lane6-door-pair': '유리문 두 묶음',
    'lane6-west-turn': '모서리 연결부',
    'lane6-785': '서북측 전경',
    'lane6-785-glass': '저층 유리',
    'lane6-785-rear': '6바길 쪽 남동면',
    'lane6-785-terrace': '왼쪽 테라스',
    'lane6-rear-angle': '후면 사선 구도',
    'lane6-stair-light': '계단과 벽등',
    'sunhaus-corner': '모서리 전경',
    'sunhaus-arch': '아치 입구',
    'sunhaus-awning': '두 폭의 차양',
    'sunhaus-grille': '주차 쪽 창과 설비',
    'sunhaus-pull': '금속 손잡이',
    'sunhaus-alley': '골목 쪽 시야',
    'sunhaus-steps': '입구 하단',
    'casa-west': '서측 박공',
    'casa-river': '수변 전경',
    'casa-parking': '주차 공간 방향',
    'casa-river-low': '수변 저층 창',
    'casa-river-upper': '수변 상층 창',
    'casa-entry': '출입구',
    'casa-upper': '상부 개구',
    'lane7da-12': '두 점포 전경',
    'lane7da-flower': '꽃집',
    'lane7da-hair': '미용실',
    'local-stack': '층별 창 배열',
    'local-pair': '왼쪽 문 두 개',
    'local-wing': '오른쪽 후퇴부',
    'local-wing-top': '후퇴부 상층',
    'lane7ma-8': '세탁소 전경',
    'lane7ma-wash': '저층 유리문',
    'lane7ma-blade': '돌출 표지',
    'local-wash-high': '상부 오각형 창',
    'local-wash-window': '창틀과 유리',
    'B_462-1': '동면 전경',
    'B_462-2': '동면 저층',
    'gail38-alley': '골목 방향',
    'gail38-behind': '후면 이격',
    'B_4037-1': '남측 전경',
    'B_4037-2': '남동측 저층',
    'gail38-gold': '모서리 글자',
    'gail38-south': '남쪽 주차면',
    'gail40-both': '전진면과 후퇴면',
    'gail40-sign': '점포 간판',
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def relative(path):
    return os.path.relpath(path, HERE)


def evidence(path, expected=None):
    actual = digest(path)
    require(expected is None or actual == expected, f'해시 불일치 {path}')
    return {'file': relative(path), 'sha256': actual}


def camera(key, name, spec):
    anchor, eye, target, lens, light = spec
    require(anchor in (key, 'Ground') and 0 < lens < 300 and math.dist(eye, target) > 0.01, name)
    require(all(len(vec) == 3 and all(map(math.isfinite, vec)) for vec in (eye, target, light)), name)
    return {'name': name, 'anchor': anchor, 'eye': eye, 'target': target, 'lensMm': lens, 'light': light}


def png(path, expected):
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == expected, f'판정 이미지 변경 {path}')
    require(data[:8] == b'\x89PNG\r\n\x1a\n' and data[12:16] == b'IHDR', str(path))
    width, height = struct.unpack_from('>II', data, 16)
    offset = 8
    parts = []
    while offset < len(data):
        size, kind = struct.unpack_from('>I4s', data, offset)
        stop = offset + 8 + size
        require(zlib.crc32(data[offset + 4 : stop]) == struct.unpack_from('>I', data, stop)[0], str(path))
        parts.append(kind)
        offset = stop + 4
    require(width and height and offset == len(data) and b'IDAT' in parts and parts[-1] == b'IEND', str(path))
    return {'file': relative(path), 'sha256': expected, 'width': width, 'height': height}


def caption(name):
    if name.startswith('review-'):
        return {'side': '측면', 'rear': '후면', 'roof': '지붕', 'low': '저층'}.get(name.split('-')[-1], name)
    return TITLES.get(name, name)


def decisions():
    return {f.stem: digest(f) for f in (QUEUE / 'decisions').glob('*.json')}


def inspect(require_all=False):
    manifest = evidence(QUEUE / 'queue.json')
    q = read(QUEUE / 'queue.json')
    sources = {k: (mod, src) for mod, src, ids in q['recipe']['sources'] for k in ids}
    keys = [v['id'] for v in q['entries']]
    require(
        q['batch'] == BATCH and len(keys) == 8 and set(keys) == set(LABELS) == set(sources), 'r3 목록 불일치'
    )
    snapshot = decisions()
    require(snapshot.keys() <= set(keys), '알 수 없는 판정 파일')
    if require_all:
        require(
            set(snapshot) == set(keys), '판정 대기 중인 건물 ' + ', '.join(sorted(set(keys) - set(snapshot)))
        )
    district = evidence(QUEUE / 'district.blend', q['districtSHA256'])
    rows = []
    for order, entry in enumerate(q['entries'], 1):
        key = entry['id']
        mod, stem = sources[key]
        source = QUEUE / 'sources' / (stem + '-review.json')
        module = QUEUE / 'sources' / (mod + '.py')
        require(entry['file'] == key + '.blend' and mod == entry['source'], key)
        code = evidence(module, q['inputs']['apps/blender/' + module.name])
        proof = evidence(source, q['inputs']['packages/gis/' + source.name])
        s = read(source)[key]
        model = evidence(QUEUE / entry['file'], entry['sha256'])
        recommended = {}
        for i, v in enumerate(s['reviewQueue']['views'], 1):
            name, *spec = v if len(v) == 6 else [f'{key}-{i}', *v]
            require(name not in recommended, f'{key} 중복 권장 시점')
            recommended[name] = camera(key, name, spec)
        row = {
            'order': order,
            'id': key,
            'name': entry['name'],
            'label': LABELS[key],
            'address': entry['address'],
            'individualFile': model['file'],
            'individualSHA256': model['sha256'],
            'sourceModule': code,
            'sourceEvidence': proof,
            'evidenceDate': s['date'],
            'primaryURL': s['url'],
            'sign': s['sign'],
            'visualScope': s['view'],
            'limits': s['limits'],
            'otherViews': [{'title': t, 'date': d, 'url': u} for t, d, u in s['otherViews']],
            'result': 'pending',
            'reviewNote': None,
            'decisionFile': None,
            'reviewDecisionSHA256': None,
            'cameraFile': None,
            'recommended': list(recommended.values()),
            'renders': [],
            'recommendedNotInDecision': [],
            'recordedNotInDecision': [],
            'additionalDecisionViews': [],
        }
        rows.append(row)
        if key not in snapshot:
            # A render in progress is neither selected nor rejected.
            for proposal in recommended.values():
                proposal['usedAsRecommended'] = None
            continue
        file = QUEUE / 'decisions' / (key + '.json')
        decision = read(file)
        result = decision['result']
        require(decision['id'] == key and result in ('approved', 'held') and decision['note'].strip(), key)
        require(
            (decision['sha256'], decision['districtSHA256'], decision['manifestSHA256'])
            == (model['sha256'], district['sha256'], manifest['sha256']),
            f'{key} 판정 대상 해시 불일치',
        )
        require(result != 'approved' or decision['renders'], f'{key} 판정 렌더 누락')
        directory = QUEUE / 'renders' / key
        camera_file = directory / 'cameras.json'
        specs = read(camera_file) if camera_file.exists() else {}
        row.update(
            result=result,
            decisionFile=relative(file),
            reviewDecisionSHA256=snapshot[key],
            recorded=decision['recorded'],
            reviewNote=decision['note'],
            recordedKST=datetime.fromisoformat(decision['recorded']).astimezone(KST).isoformat(),
            cameraFile=evidence(camera_file) if camera_file.exists() else None,
        )
        images = {}
        for ref, expected in decision['renders'].items():
            path = QUEUE / ref
            require(path.suffix == '.png' and path.resolve().parent == directory.resolve(), ref)
            name = path.stem
            require(name in specs and name not in images, f'{ref} 카메라 구도 확인 필요')
            shot = camera(key, name, specs[name])
            shot['usedAsRecommended'] = recommended.get(name) == shot
            images[name] = {**png(path, expected), 'caption': caption(name), 'camera': shot}
        for name, proposal in recommended.items():
            proposal['usedAsRecommended'] = name in images and images[name]['camera']['usedAsRecommended']
        row['recommendedNotInDecision'] = [n for n, v in recommended.items() if not v['usedAsRecommended']]
        row['recordedNotInDecision'] = sorted(set(specs) - set(images))
        row['additionalDecisionViews'] = [
            n for n, v in images.items() if not v['camera']['usedAsRecommended']
        ]
        row['renders'] = [images[name] for name in specs if name in images]
        override = directory / 'exposure.json'
        if override.exists():
            values = read(override)
            for name, img in images.items():
                if name in values:
                    img['exposureOverride'] = {**values[name], 'source': evidence(override)}
    require(
        snapshot == decisions() and digest(QUEUE / 'queue.json') == manifest['sha256'],
        '검사 중 판정이 변경됐다. 다시 실행한다.',
    )
    counts = {s: sum(x['result'] == s for x in rows) for s in STATUS}
    counts.update(
        buildings=len(rows),
        renders=sum(len(x['renders']) for x in rows),
        recommended=sum(len(x['recommended']) for x in rows),
        recommendedUsed=sum(sum(bool(v['usedAsRecommended']) for v in x['recommended']) for x in rows),
        additionalDecisionViews=sum(len(x['additionalDecisionViews']) for x in rows),
        recordedNotInDecision=sum(len(x['recordedNotInDecision']) for x in rows),
    )
    require(
        counts['renders'] == counts['recommendedUsed'] + counts['additionalDecisionViews'], '시점 집계 불일치'
    )
    return {
        'batch': BATCH,
        'revision': 'r3',
        'scope': 'r3의 건물별 판정 기록이다. 검수 판정과 공개 지도 동기화는 별개다.',
        'manifest': manifest,
        'district': district,
        'hashAlgorithm': 'SHA-256',
        'cameraUnits': 'eye와 target은 anchor 기준 m, lensMm은 mm, light는 방향 벡터다.',
        'cameraBasis': '권장은 근거 파일의 reviewQueue.views다. 같은 이름과 설정의 판정 이미지에만 권장 사용을 표시했다. 대기 중인 시점은 미채택이나 제외로 집계하지 않는다.',
        'counts': counts,
        'buildings': rows,
    }


# Indices refer to the archived otherViews in this revision only.
REFERENCES = {
    'B_13012': ('카카오 서북면', {0: '네이버 거리뷰', 5: '남서쪽 두 출입부', 7: '통창·벽등'}),
    'B_12532': ('카카오 전면', {0: '네이버 거리뷰', 5: '6바길 쪽 후면'}),
    'B_13272': ('방문 사진', {1: '카카오 정면', 9: '주차부·벽돌', 10: '레빗가이드 매장 사진'}),
    'B_12191': ('시공사 사진', {10: '수변 로드뷰 1211807703', 11: '수변 로드뷰 1211807889'}),
    'B_12371': ('카카오 서측', {3: '전면', 1: '후퇴부', 2: '네이버 거리뷰'}),
    'B_14093': ('카카오 전면', {0: '네이버 거리뷰', 7: '운영사 매장 안내'}),
    'B_462': ('카카오 동면', {6: '추가 로드뷰', 8: '주소 대조'}),
    'B_4037': ('카카오 정면', {7: '추가 로드뷰'}),
}


def link(title, url):
    return f'[{title}]({url.replace("(", "%28").replace(")", "%29")})'


def gallery(images):
    while images:
        n = 2 if len(images) in (2, 4) else min(len(images), 3)
        group, images = images[:n], images[n:]
        titles = []
        thumbnails = []
        for item in group:
            detail = '권장' if item['camera']['usedAsRecommended'] else '추가'
            title = item['caption']
            titles.append(link(title, item['file']) + ' · ' + detail)
            thumbnails.append(link('!' + link(title, item['file']), item['file']))
        for cells in (titles, ['---'] * n, thumbnails):
            yield '| ' + ' | '.join(cells) + ' |'
        yield ''


def markdown(data):
    c = data['counts']
    lines = [
        '# 주택과 점포 입면 검토 갤러리 · 20261216-local / r3',
        '',
        f'**전체 {c["buildings"]}동 · 승인 {c["approved"]}동 · 보류 {c["held"]}동 · 판정 대기 {c["pending"]}동 · 판정 렌더 {c["renders"]}장**',
        '',
        data['scope']
        + ' 승인은 각 판정문에서 확인한 부분에 한한다. 촬영 당시의 표지로 현재 입점을 판단하지 않는다.',
        '',
        ' · '.join(
            [
                '[근거표와 SHA-256](inspections.json)',
                link('r3 제작 목록', data['manifest']['file']),
                link('도시 사본', data['district']['file']),
                '[재생성 도구](rebuild.py)',
            ]
        ),
        '',
        '## 권장 구도와 판정 이미지',
        '',
        '각 판정 파일에 경로와 SHA-256이 기록된 PNG만 실었다. 이름과 카메라 설정이 제작 당시 권장안과 같은 구도는 권장 사용으로, 검수 중 달라지거나 새로 생긴 구도는 추가 사용으로 집계했다. 카메라 목록에만 있는 구도는 제외했다.',
        '',
        '| 대상 | 판정 | 권장 | 권장 사용 | 추가 사용 | 판정 합계 | 제외 |',
        '| --- | --- | ---: | ---: | ---: | ---: | ---: |',
    ]
    for row in data['buildings']:
        name = row['label']
        values = '— | — | — | —'
        if row['decisionFile']:
            name = link(name, row['decisionFile'])
            total = len(row['renders'])
            more = len(row['additionalDecisionViews'])
            values = f'{total - more} | {more} | {total} | {len(row["recordedNotInDecision"])}'
        lines.append(f'| {name} | {STATUS[row["result"]]} | {len(row["recommended"])} | {values} |')
    lines += [
        f'| **합계** | | **{c["recommended"]}** | **{c["recommendedUsed"]}** | **{c["additionalDecisionViews"]}** | **{c["renders"]}** | **{c["recordedNotInDecision"]}** |',
        '',
    ]
    if c['pending']:
        lines += ['판정 대기 중인 동은 권장 구도 수만 집계했다.', '']
    lines += [
        '## 건물별 검수 기록',
        '',
        '판정 링크에 표시한 10자는 판정 파일 SHA-256의 앞부분이다. 인용문은 해당 판정 원문이다. 이미지를 누르면 원본 렌더가 열린다.',
        '',
    ]
    for row in data['buildings']:
        if row['result'] == 'pending':
            continue
        lines += [f'### {row["label"]} · {STATUS[row["result"]]}', '']
        links = [
            row['address'],
            link(row['id'] + ' 사본', row['individualFile']),
            link('판정 ' + row['reviewDecisionSHA256'][:10], row['decisionFile']),
        ]
        if row['cameraFile']:
            links.append(link('구도', row['cameraFile']['file']))
        links.extend(
            [link('판독 근거', row['sourceEvidence']['file']), link('제작 코드', row['sourceModule']['file'])]
        )
        lines += [' · '.join(links), '', '> ' + row['reviewNote'].replace('\n', '\n> '), '']
        main, refs = REFERENCES[row['id']]
        sources = [link(main, row['primaryURL'])]
        sources.extend(link(title, row['otherViews'][i]['url']) for i, title in refs.items())
        lines += [row['evidenceDate'], '', ' · '.join(sources), '']
        for key, title in (
            ('recommendedNotInDecision', '권장안 중 미사용'),
            ('recordedNotInDecision', '판정에서 제외한 카메라'),
        ):
            if row[key]:
                lines += [title + '  ' + ', '.join(f'`{n}`' for n in row[key]), '']
        lines.extend(gallery(row['renders']))
    lines += [
        '## 재생성 및 대조',
        '',
        '저장소 루트에서 Python 3.11 이상으로 실행한다. 기본 실행은 현재 판정까지 두 문서를 갱신한다. `--require-all`은 8동 중 판정이 하나라도 없으면 쓰기 전에 중단한다. `--check`는 파일을 바꾸지 않고 대조한다.',
        '',
        '~~~sh',
        'python3 -B apps/blender/studies/real/local-review/rebuild.py --require-all',
        'python3 -B apps/blender/studies/real/local-review/rebuild.py --require-all --check',
        '~~~',
        '',
    ]
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--require-all', action='store_true', help='require all eight decision files')
    parser.add_argument(
        '--check', action='store_true', help='verify both generated files without writing them'
    )
    args = parser.parse_args()
    data = inspect(args.require_all)
    outputs = {
        'README.md': markdown(data),
        'inspections.json': json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n',
    }
    for name, content in outputs.items():
        file = HERE / name
        payload = content.encode('utf-8')
        if args.check:
            require(file.is_file() and file.read_bytes() == payload, f'{name} 재생성 필요')
        else:
            file.write_bytes(payload)
    print('검사 완료' if args.check else '기록 완료', data['counts'])


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError) as exc:
        raise SystemExit(str(exc))
