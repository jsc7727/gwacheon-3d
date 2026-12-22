"""Rebuild this r5 inspection gallery offline, without changing the queue.

Run with --check to compare existing files, and --require-all to require
a signed-off decision (approved or held) for every assembly.
"""

import argparse
import hashlib
import json
import math
import os
import struct
import subprocess
import zlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
BATCH = '20261216-lanes'
QUEUE = HERE.parents[2] / 'review-queue' / BATCH / 'r5'
KST = timezone(timedelta(hours=9))
STATUS = {'approved': '승인', 'held': '보류', 'pending': '판정 대기'}
# Human-readable labels are navigation aids only. No result is inferred from
# these labels, a proposed camera, or the presence of a PNG on disk.
CENT = 'B_13071'
KARA, IRIM, ONE = 'B_13053', 'B_12915', 'B_7725'
INDEX_HASH = 'de65f25c0892d9981149abd791a04292f85c53a9a5e14e60f0f060291634bcbc'
MANIFESTS = {
    'r2': '6ba53f3517f5978b74b0b8ea4ed1b4406e2972f691326b7a2b7f62a9eb5a8827',
    'r3': 'ed319d573b231ed1e2db7203b53561c3ea638d943edce51c0faca2d01fd0e146',
    'r4': '10572231825a74e17b79c7a829e47269b51a0edceef0fdfd65b6008015f2a4ec',
}
DECISION_HASHES = {
    'r3': {
        'B_12915': 'e64dad34ba99b25e917c60f85f9d654799cd04aceda9d3e23e0d793b561c21c7',
        'B_13053': 'bf79afb078aeb9b3b22b934ccb99cd8667d48b9fde7bf0d912761b47976b4ea7',
    },
    'r4': {
        'B_12915': '02c2ad62a9badacfdbc99031fe68b285e67f5cf3f75e764ee222701cd8b3ab37',
        'B_13053': '6382c4bdc7b73cf5ebe72283b12f5275bf63c52b607b90118b4056b81a27128b',
        'B_13071': 'fc64905ad056cbeedfa9e638ba78c8208d354cfd4fea6da47c6709d958f3af58',
        'B_13275': '2b2c476f21eb2e3b536c7073edef4930717be4470a0eea73e31e7a35944f2b71',
    },
}
UNRATED = {
    'renders/B_13053/kara-attic.png': 'a39ef67e99b054795c87603beaf7d4f7663d8cdf3cf48d653e91f63bc979f857',
    'renders/B_13053/kara-front.png': '31fcc057c8d5d2581947b066a46bfd70c935f15097dd23cdd088163556908f40',
    'renders/B_13053/kara-shop.png': '44b290574bbe8c7418bd4fc957235d3297a9b4a23e42e24e4b9d669574fe0c4b',
    'renders/B_13053/review-13053-rear.png': 'cd9f5a00ea418a5ff47b512cfb070c82ebffaf2d261b1c5cb8e8eab1c8874665',
    'renders/B_13053/review-13053-roof.png': 'ec5bb55ef20004aac1a0ab148bd0a1d83cd417c5ed6a8f851cbb2927d252a443',
    'renders/B_13053/review-13053-side.png': 'a99af7fa9dd0dedf1b4d91012500529fdacaf43bb5e9391fe9be6a1fdba98c4e',
}
ADDITIONAL = {
    'inR2': False,
    'photos': [
        {
            'url': 'https://images.oh-car.kr/variants/w880/reviews/71ecf3bc-2fb1-4031-bf84-9cf5a78e76f6/29_general.webp',
            'sha256': 'b2343bda06675a2528bf770cd038783e679f77a987714308cdd9ed434f60eda3',
            'bytes': 87106,
            'scope': '29번 컷. 창 안에서 본 COLOR WRAPPING 역상과 WINDOW TINT 일부, 양쪽 적벽돌 기둥과 검정 틀의 꺾인 면. 작업 '
            '차량이 창 하단을 가린다.',
            'captured': None,
            'reviewed': '2026-12-16',
        },
        {
            'url': 'https://images.oh-car.kr/variants/w880/reviews/71ecf3bc-2fb1-4031-bf84-9cf5a78e76f6/28_general.webp',
            'sha256': '09c6ef1a0115eac961efc5136fb55b1046a81386d037d8f2994c5d9cba31d003',
            'bytes': 65046,
            'scope': '28번 컷. 열려 있는 출입구 가장자리와 접힌 유리문, 건너편 건물. 위치 대조용.',
            'captured': None,
            'reviewed': '2026-12-16',
        },
        {
            'id': 7,
            'url': 'https://images.oh-car.kr/variants/w880/reviews/3461e9a5-cd13-4d7b-9d7a-8398e263668f/02_general.webp',
            'bytes': 73684,
            'sha256': '5b30ebb68c23db0fc75d09326d61c9c3d6b5675089e2a72ef11fba0d827cef2d',
            'scope': '닫은 검정 다분할 유리 출입구와 옆 기둥, 사선으로 꺾인 창과 천장 선형등.',
            'captured': None,
            'reviewed': '2026-12-16',
        },
        {
            'id': 1,
            'url': 'https://images.oh-car.kr/variants/w880/reviews/57ab3965-9b5a-4ada-a443-915ed61f3ff2/02_general.webp',
            'bytes': 79880,
            'sha256': 'cd1b8f6e0879613daaac9c5041676941d54e748ae5114519bed20a2f42667923',
            'scope': '출입구 손잡이와 개방 상태, WINDOW TINT 일부.',
            'captured': None,
            'reviewed': '2026-12-16',
        },
        {
            'id': 5,
            'url': 'https://images.oh-car.kr/variants/w880/reviews/53e5606d-59d4-46ed-a4a7-861f28cbca30/03_general.webp',
            'bytes': 78758,
            'sha256': '0c4be1903b11877b7dbfe332241bb413a31069f4bce5e79ae62e8a61c0d2eaf7',
            'scope': 'Mason Wraps는 내부 벽면에 보인다. 외부 유리의 상호로 단정하지 않는다.',
            'captured': None,
            'reviewed': '2026-12-16',
        },
    ],
    'pages': [
        {
            'url': 'https://oh-car.kr/shop/c0c9d64a-6036-4f73-a006-5db4682ac118',
            'sha256': 'd35e29407c1d32408c49254ff6e1d54a337387215fb3aaa30becf4b3a1d64fdd',
        },
        {
            'url': 'https://oh-car.kr/review/2-la400-202603',
            'sha256': '29f25ab760875db2ef758dcbadf6de834cd250adbcd2693dab600623f81b7443',
        },
    ],
}
MEMOS = {
    'B_7725': '기존 해시는 주소 문서다. 별도 업체 자료는 작업장 내부에서 본 검은 유리문·벽돌 기둥·꺾이는 유리면과 역상 문자만 확인한다. 외부 상호와 상층·후면은 '
    '미확인이다.',
    'B_12915': '1.jpg에는 흰 벽돌 모서리와 MORE SPEED, MORE CONTROL 광고가 보인다. 다른 시점의 한글 표기와 구분한다.',
    'B_13275': '00-2 전면은 붉은 벽돌 상층 3열, 좌측 아치, 우측 카페. 00-3 점포는 검정 4열×2단, 왼쪽 첫 칸 유리문, 두 벽등, 오른쪽 카메라와 '
    '155, 청록 차양 양 끝 영문. 04-0에는 차양이 없다. 촬영시점 차이를 보존한다.',
    'B_13071': '11-0과 13-0에 왼쪽 어두운 긴 벽돌 FIND U, 오른쪽 밝은 벽돌 Doremi Cat. 서로 가까운 두 출입문과 발밑 노란 점자블록, 왼쪽 '
    '돌출간판과 흰 전선관. 13-0에만 작은 매달림 차양과 화분. 14-0은 주소 안내문이다.',
    'B_12192': '0·1은 입점 전 동측 유리창과 모서리. 2·3은 남쪽 입구·작은 수평창. 5·9는 우편함 8칸과 34. 7·8은 북측 삼각 다락창과 2칸 주차구역. '
    '준공 사진에서 현재 상호를 판독하지 않는다.',
    'B_13174': '0 남아 있는 모따기와 홈통 두 개, 1·3 꺾인 창과 처마등, 2 줄눈, 5 옥상 출입구 옆에 상하로 놓인 실외기 일부. 6·10·11은 실내에서 본 '
    '모서리창·고창·다락창이다.',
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


LABELS = {
    KARA: '6마길 26 · 카라하우스',
    IRIM: '6마길 18 · 이림홈',
    'B_13275': '6나길 155 · Villa Rossa',
    'B_13071': '6나길 153 · 센타우리',
    ONE: '가일로 36 · 원하우스',
    'B_13951': '가일1로 32 · 계단실과 상가',
    'B_12192': '6라길 34 · UBER HOUSE',
    'B_13174': '6라길 33 · 민디모라',
    'B_14111': '6나길 20 · 사선 모서리',
    'B_13091': '6나길 78-11 · 곡면 모서리',
    'B_12171': '6라길 6 · S.R 하우스',
    'B_13273': '7마길 19 · 짙은 벽돌면',
}
TITLES = {
    'kara-front': '북동쪽 입면',
    'kara-shop': '점포와 기둥',
    'kara-attic': '다락창·처마',
    'kara-sign': '26 표지와 EETA',
    'irim-front': '북동쪽 입면',
    'irim-shop': '주차부와 유리 모서리',
    'irim-band': '두 줄 간판 확대',
    'rossa-ne': '북동쪽 아치',
    'rossa-sw': '남서쪽 점포',
    'rossa-awning': '차양의 두 표기',
    'centauri-ne': '북동쪽 두 벽돌면',
    'centauri-sw': '남서쪽 점포',
    'centauri-shops': '인접한 두 문',
    'centauri-walk': '남서쪽 보행 시점',
    'centauri-upper': '상층부',
    'centauri-west-wing': '서쪽 날개',
    'gail36-corner': '점포가 꺾이는 면',
    'gail36-glass': '유리와 영문',
    'gail36-east': '동쪽 창',
    'gail36-stair': '입구 세 단',
    'gail1-32-road': '남쪽 상가',
    'gail1-32-entry': '오른쪽 계단실',
    'uber-shop': '교습소와 차양',
    'uber-corner': '코너창',
    'uber-parking': '북쪽 주차부',
    'uber-open': '모서리 맞은편',
    'mindi-north': '북쪽 유리면',
    'mindi-bevel': '모따기와 홈통',
    'mindi-west': '서쪽 창과 처마',
    'corner20-front': '북동쪽 외장',
    'corner20-glass': '통창과 하부 필름',
    'corner20-splay': '오른쪽 사선',
    'corner7811-front': '서북쪽 입면',
    'corner7811-glass': '낮은 유리면',
    'corner7811-bend': '남서쪽 곡면',
    'corner7811-clear': '가로수 옆 시점',
    'sr-tile': '타일과 상층 개구',
    'sr-buffet': '한식뷔페 간판',
    'buffet-seal': '도장과 네잎 무늬',
    'buffet-detail': '아래 글줄',
    'ma19-brick': '짙은 벽돌과 창틀',
    'ma19-entry': '번호와 두 기둥',
}
REFERENCES = {
    KARA: ('카카오 전면', {0: '네이버 거리뷰', 8: '문패와 기둥', 3: '점포 주소'}),
    IRIM: ('카카오 전면', {0: '네이버 거리뷰', 2: '저층부', 8: '다른 시점의 광고'}),
    'B_13275': ('과천시 기자단', {0: '네이버 북동면', 1: '카카오 도로면', 7: '아치와 벽등'}),
    'B_13071': ('점포 사진', {0: '네이버 북동면', 1: '카카오 도로면', 8: '두 점포 경계'}),
    ONE: ('카카오 남동면', {0: '계단 쪽', 2: '주소 대조'}),
    'B_13951': ('카카오 남면', {0: '계단실', 1: '네이버 거리뷰'}),
    'B_12192': ('시공사 자료', {2: '카카오 도로면', 5: '네이버 정면', 7: '점포 저층'}),
    'B_13174': ('시공사 자료', {2: '카카오 도로면', 6: '가림이 있는 시점'}),
    'B_14111': ('카카오 전면', {2: '하부 필름', 3: '사선 타일'}),
    'B_13091': ('네이버 정면', {2: '고창', 3: '카카오 모서리'}),
    'B_12171': ('카카오 전면', {0: '네이버 거리뷰', 7: '간판 확대'}),
    'B_13273': ('카카오 전면', {0: '네이버 거리뷰', 2: '출입부와 번호'}),
}


def catalogue(revision):
    folder = QUEUE.parent / revision
    manifest = evidence(folder / 'queue.json', MANIFESTS.get(revision))
    q = read(folder / 'queue.json')
    require(q['batch'] == BATCH and [p['id'] for p in q['entries']] == list(LABELS), revision)
    district = evidence(folder / 'district.blend', q['districtSHA256'])
    return folder, q, {'manifest': manifest, 'district': district}


def decisions():
    return {p.stem: digest(p) for p in (QUEUE / 'decisions').glob('*.json')}


def inspect_row(record, entry, order, expected=None):
    folder, q, hashes = record
    key = entry['id']
    mod, stem = next((m, s) for m, s, ids in q['recipe']['sources'] if key in ids)
    source = folder / 'sources' / (stem + '-review.json')
    module = folder / 'sources' / (mod + '.py')
    require(entry['file'] == key + '.blend' and mod == entry['source'], key)
    model = evidence(folder / entry['file'], entry['sha256'])
    code = evidence(module, q['inputs']['apps/blender/' + module.name])
    proof = evidence(source, q['inputs']['packages/gis/' + source.name])
    s = read(source)[key]
    recommended = {name: camera(key, name, spec) for name, *spec in s['reviewQueue']['views']}
    require(len(recommended) == len(s['reviewQueue']['views']), key)
    row = {
        'order': order,
        'revision': folder.name,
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
        'rearEvidence': s['rearEvidence'],
        'roofPhoto': s.get('roofPhoto'),
        'viewStart': s.get('viewStart'),
        'viewStartBasis': s.get('viewStartBasis'),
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
    file = folder / 'decisions' / (key + '.json')
    if folder.name == 'r2':
        require(not file.exists() and key == KARA, 'r2 상태 변경')
        row['result'] = 'unrated'
        chosen = UNRATED
    elif expected is None:
        for v in recommended.values():
            v['usedAsRecommended'] = None
        return row
    else:
        decision = evidence(file, expected)
        d = read(file)
        require(d['id'] == key and d['result'] in ('approved', 'held') and d['note'].strip(), key)
        for field, want in [
            ('sha256', model),
            ('districtSHA256', hashes['district']),
            ('manifestSHA256', hashes['manifest']),
        ]:
            require(d[field] == want['sha256'], f'{key} 판정 사본 해시 불일치')
        chosen = d['renders']
        require(d['result'] != 'approved' or chosen, f'{key} 승인 렌더 누락')
        row.update(
            result=d['result'],
            decisionFile=decision['file'],
            reviewDecisionSHA256=decision['sha256'],
            recorded=d['recorded'],
            reviewNote=d['note'],
            recordedKST=datetime.fromisoformat(d['recorded']).astimezone(KST).isoformat(),
        )
    directory = folder / 'renders' / key
    file = directory / 'cameras.json'
    specs = read(file) if file.exists() else {}
    if specs:
        row['cameraFile'] = evidence(file)
    images = {}
    for ref, sha in chosen.items():
        path = folder / ref
        name = path.stem
        require(path.suffix == '.png' and path.resolve().parent == directory.resolve(), ref)
        require(name in specs and name not in images, ref)
        shot = camera(key, name, specs[name])
        shot['usedAsRecommended'] = recommended.get(name) == shot
        images[name] = {**png(path, sha), 'caption': caption(name), 'camera': shot}
    for name, proposal in recommended.items():
        proposal['usedAsRecommended'] = name in images and images[name]['camera']['usedAsRecommended']
    row['recommendedNotInDecision'] = [n for n, v in recommended.items() if not v['usedAsRecommended']]
    row['recordedNotInDecision'] = sorted(set(specs) - images.keys())
    row['additionalDecisionViews'] = [n for n, v in images.items() if not v['camera']['usedAsRecommended']]
    row['renders'] = [images[name] for name in specs if name in images]
    override = directory / 'exposure.json'
    if override.exists():
        values = read(override)
        for name, img in images.items():
            if name in values:
                img['exposureOverride'] = {**values[name], 'source': evidence(override)}
    return row


def public_sources(catalogue_r2, source_index=None):
    """Recreate published URLs and digests without requiring temporary downloads."""
    folder, q, _ = catalogue_r2
    index = {}
    if source_index:
        require(digest(source_index) == INDEX_HASH, '공개자료 목록 변경')
        index = read(source_index)
        require(index.keys() == LABELS.keys(), '공개자료 대상 변경')
    entries = {}
    for module, stem, ids in q['recipe']['sources']:
        filename = folder / 'sources' / (stem + '-review.json')
        proof = evidence(filename, q['inputs']['packages/gis/' + filename.name])
        docs = read(filename)
        for key in ids:
            doc = docs[key]
            media = list(doc.get('photos', ()))
            for url, sha in doc.get('sourceSHA256', {}).items():
                if url.startswith('https://'):
                    media.append({'kind': 'addressOnly', 'url': url, 'sha256': sha})
            if index:
                item = index[key]
                require(
                    item['sourceSha'] == proof['sha256']
                    and item['moduleSha256'] == q['inputs']['apps/blender/' + module + '.py'],
                    key,
                )
                cached = []
                for record in item['media']:
                    require(len(record['saved']) == 1, key)
                    require(digest(Path(record['saved'][0])) == record['sha256'], key)
                    cached.append({n: v for n, v in record.items() if n != 'saved'})
                require(media == cached, f'{key} 공개자료 대조 실패')
                if key in MEMOS:
                    require(item['memo'] == MEMOS[key], key)
                if key == ONE:
                    extra = item['extraEvidence']
                    for table in ('photos', 'pages'):
                        for rec in extra[table]:
                            require(digest(Path(rec.pop('path'))) == rec['sha256'], key)
                    require(extra == ADDITIONAL, '가일로 36 추가 근거 불일치')
            entries[key] = {'recordFrom': proof, 'media': media, 'memo': MEMOS.get(key)}
    entries[ONE]['extraEvidence'] = ADDITIONAL
    counts = {
        'images': sum(r.get('kind') != 'addressOnly' for d in entries.values() for r in d['media']),
        'addressPages': sum(r.get('kind') == 'addressOnly' for d in entries.values() for r in d['media']),
        'additionalImages': len(ADDITIONAL['photos']),
        'additionalPages': len(ADDITIONAL['pages']),
    }
    require(list(counts.values()) == [25, 2, 5, 2], '원문 자료 수 불일치')
    return {'indexName': 'results.json', 'indexSHA256': INDEX_HASH, 'counts': counts, 'buildings': entries}


def mesh_arrays(row):
    """Read only the position and face-corner arrays in the pinned 5.02 copies.

    The 17-byte header and 32-byte block records are specific to these files.
    No editor or executable content from the scene is used.
    """
    file = HERE / row['individualFile']
    try:
        from compression import zstd
    except ImportError:
        buf = subprocess.check_output(['zstd', '-dqc', str(file)])
    else:
        with zstd.open(file, 'rb') as source:
            buf = source.read()
    require(buf[:17] == b'BLENDER17-01v0502', str(file))
    data = {}
    offset = 17
    mesh = None
    view = memoryview(buf)
    while offset + 32 <= len(buf):
        code, _, pointer, size, _ = struct.unpack_from('<4sIQQQ', buf, offset)
        start = offset + 32
        offset = start + size
        require(offset <= len(buf), '메시 블록 길이')
        if code == b'ME\0\0':
            name = buf[start + 40 : start + 160].split(b'\0', 1)[0].decode()
            require(name.startswith('ME' + row['id']) and name[2:] not in data, name)
            mesh = []
            data[name[2:]] = mesh
        elif code != b'DATA':
            mesh = None
        elif mesh is not None:
            mesh.append((pointer, view[start:offset]))
    result = {}
    for name, blocks in data.items():

        def channel(label, stride, records=blocks, mesh_name=name):
            idx = next(i for i, (_, block) in enumerate(records) if block == label)
            addr, content = records[idx + 1]
            meta = records[idx + 2][1]
            require(
                struct.unpack_from('<Q', meta)[0] == addr
                and struct.unpack_from('<I', meta, 16)[0] * stride == len(content),
                mesh_name,
            )
            return content

        points = channel(b'position\0', 12)
        corners = channel(b'.corner_vert\0', 4)
        result[name] = (points, corners)
    return result


def geometry_report(history, by_id):
    records = {}
    changes = {}
    totals = {}
    for row in by_id.values():
        key = row['id']
        if key == KARA:
            for version in ('r2', 'r3'):
                records[version, key] = mesh_arrays(history[version]['byID'][key])
        if key == IRIM:
            records['r3', key] = mesh_arrays(history['r3']['byID'][key])
        # The r3 source tree differs from r4 only for the sign at no. 18.
        # Avoid reading every model here; no approval is implied by equality.
        if key in (KARA, IRIM):
            records['r4', key] = mesh_arrays(row)
            old, new = records['r3', key], records['r4', key]
            require(old.keys() == new.keys(), key)
            changes[key] = sorted(n for n in old if old[n] != new[n])
            totals[key] = len(old)
    require(
        not changes[KARA]
        and changes[IRIM]
        == sorted(
            IRIM + '_' + suffix
            for suffix in ('Detail_Graphite', 'Detail_Yellow', 'Sign_Crimson', 'Sign_Frame', 'Sign_Yellow')
        ),
        '비교 대상 변경',
    )
    roof = KARA + '_Roof_Roof2'
    equal = {}
    for name in (KARA, KARA + '_Foundation_Stone', roof):
        p, c = records['r2', KARA][name]
        require(all(records[r, KARA][name] == (p, c) for r in ('r3', 'r4')), name)
        equal[name] = {
            'positionSHA256': hashlib.sha256(p).hexdigest(),
            'cornerIndexSHA256': hashlib.sha256(c).hexdigest(),
        }
    plate = {}
    for revision in ('r3', 'r4'):
        meshes = records[revision, IRIM]
        body = meshes[IRIM][0]
        a, b = [[round(v, 3) for v in struct.unpack_from('<ff', body, 12 * i)] for i in (4, 26)]
        length = math.dist(a, b)
        u, v = (b[0] - a[0]) / length, (b[1] - a[1]) / length

        def wall(layer, mat, data=meshes, origin=a, dx=u, dy=v):
            raw, idx = data[IRIM + '_' + layer + '_' + mat]
            out = []
            for j in {j for (j,) in struct.iter_unpack('<I', idx)}:
                x, y, z = struct.unpack_from('<fff', raw, 12 * j)
                x, y = x - origin[0], y - origin[1]
                out.append((x * dx + y * dy, x * dy - y * dx, z))
            return out

        front = {}
        for mat in ('WhiteBrick', 'Zinc', 'Concrete', 'Graphite', 'Yellow'):
            front[mat] = max(d for x, d, z in wall('Detail', mat) if 2.51 < x < length and 2.88 < z < 3.97)
        joints = max(front[mat] for mat in ('WhiteBrick', 'Zinc', 'Concrete'))
        letters = []
        for band, mat in (('upper', 'Frame'), ('upper', 'Crimson'), ('lower', 'Yellow'), ('lower', 'Frame')):
            board = front['Yellow' if band == 'upper' else 'Graphite']
            depths = [d for x, d, z in wall('Sign', mat) if (z > 3.35) == (band == 'upper')]
            back = min(depths)
            letters.append(
                {
                    'band': band,
                    'material': mat,
                    'backMm': round(back * 1000, 2),
                    'frontMm': round(max(depths) * 1000, 2),
                    'gapToBoardMm': round((back - board) * 1000, 2),
                    'gapToJointMm': round((back - joints) * 1000, 2),
                }
            )
        plate[revision] = {
            'edge': [4, 26],
            'projectedFrontMm': {m: round(d * 1000, 2) for m, d in front.items()},
            'lowerBoardMinusJointMm': round(1000 * (front['Graphite'] - joints), 2),
            'letters': letters,
        }
    require(plate['r3']['lowerBoardMinusJointMm'] < 0 < plate['r4']['lowerBoardMinusJointMm'], '줄눈 검증')
    require(min(i['gapToBoardMm'] for i in plate['r4']['letters']) > 4, '간판 여유')
    return {
        'basis': '개별 사본에서 면이 참조한 정점을 사용했다. 외벽 방향은 4→26이며 기단 꼭짓점을 mm로 반올림했다. 깊이는 외벽 바깥쪽이 양수다. 현장 실측값이 아니다.',
        'changedMeshArraysR3ToR4': changes,
        'meshCounts': totals,
        'unchangedKaraArraysR2R3R4': equal,
        'irimDepths': plate,
    }


def history_rows():
    archives = {r: catalogue(r) for r in MANIFESTS}
    history = {}
    for version in MANIFESTS:
        _, q, proof = archives[version]
        rows = {}
        approved_or_held = DECISION_HASHES.get(version, {KARA: None})
        for i, e in enumerate(q['entries'], 1):
            key = e['id']
            if key not in approved_or_held:
                continue
            rows[key] = inspect_row(archives[version], e, i, approved_or_held[key])
        history[version] = {**proof, 'byID': rows}
    require(
        history['r3']['byID'][IRIM]['result'] == 'held'
        and history['r3']['byID'][KARA]['result'] == 'approved',
        'r3 판정 변경',
    )
    require(
        history['r4']['byID'][CENT]['result'] == 'held'
        and history['r4']['byID'][IRIM]['result'] == 'approved',
        'r4 판정 변경',
    )
    return archives['r2'], history


def inspect(require_all=False, source_index=None):
    snapshot = decisions()
    require(snapshot.keys() <= LABELS.keys(), '대상 외 판정')
    if require_all:
        require(
            snapshot.keys() == LABELS.keys(),
            '판정 대기 중인 건물 ' + ', '.join(sorted(LABELS.keys() - snapshot.keys())),
        )
    current = catalogue('r5')
    _, q, proof = current
    rows = [inspect_row(current, e, i, snapshot.get(e['id'])) for i, e in enumerate(q['entries'], 1)]
    base, history = history_rows()
    report = geometry_report(history, history['r4']['byID'])
    public = public_sources(base, source_index)
    require(
        snapshot == decisions() and digest(QUEUE / 'queue.json') == proof['manifest']['sha256'],
        '판정이 추가되었습니다. 다시 실행해주세요.',
    )
    return summary(rows, proof, history, report, public)


def summary(rows, proof, history, report, public):
    approved = [r for r in rows if r['result'] == 'approved']
    held = [r for r in rows if r['result'] == 'held']
    counts = {name: sum(r['result'] == name for r in rows) for name in STATUS}
    counts.update(
        buildings=len(rows),
        renders=sum(len(r['renders']) for r in approved),
        recommended=sum(len(r['recommended']) for r in rows),
        recommendedUsed=sum(sum(bool(v['usedAsRecommended']) for v in r['recommended']) for r in approved),
        additionalDecisionViews=sum(len(r['additionalDecisionViews']) for r in approved),
        recordedNotInDecision=sum(len(r['recordedNotInDecision']) for r in approved),
        heldRenders=sum(len(r['renders']) for r in held),
        historicalRenders=sum(len(r['renders']) for h in history.values() for r in h['byID'].values()),
    )
    require(
        counts['renders'] == counts['recommendedUsed'] + counts['additionalDecisionViews'], '구도 집계 오류'
    )
    return {
        'batch': BATCH,
        'revision': 'r5',
        **proof,
        'hashAlgorithm': 'SHA-256',
        'scope': '승인 보고서에는 r5 승인 판정에 포함된 구도만 집계했다. 과거 사본과 보류 판정은 비교 기록이다. 공개 지도 반영 여부는 따로 확인한다.',
        'cameraUnits': 'eye와 target은 anchor 기준 m, lensMm은 mm, light는 방향 벡터다.',
        'cameraBasis': '권장 구도는 제작 사본의 reviewQueue.views다. 같은 이름과 설정을 사용했을 때만 권장 사용으로 표시한다.',
        'counts': counts,
        'approvedIDs': [r['id'] for r in approved],
        'heldIDs': [r['id'] for r in held],
        'buildings': rows,
        'comparisonHistory': history,
        'measurements': report,
        'publicReferences': public,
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


def rowlinks(row):
    links = [row['address'], link(row['id'] + ' 사본', row['individualFile'])]
    if row['decisionFile']:
        links.append(link('판정 ' + row['reviewDecisionSHA256'][:10], row['decisionFile']))
    if row['cameraFile']:
        links.append(link('구도', row['cameraFile']['file']))
    links.extend(
        [link('판독 근거', row['sourceEvidence']['file']), link('제작 코드', row['sourceModule']['file'])]
    )
    return ' · '.join(links)


def comparison(left, right, tag):
    def shot(row):
        return next(v for v in row['renders'] if v['camera']['name'] == tag)

    original, current = shot(left), shot(right)
    first, second = original['camera'], current['camera']
    require(all(first[f] == second[f] for f in ('anchor', 'eye', 'target', 'lensMm', 'light')), tag)

    def preview(item):
        return link('!' + link(item['caption'], item['file']), item['file'])

    def heading(row, frame):
        label = STATUS.get(row['result'], '판정 없음')
        return link(f'{row["revision"]} · {label} · {frame["caption"]}', frame['file'])

    return [
        f'| {heading(left, original)} | {heading(right, current)} |',
        '| --- | --- |',
        f'| {preview(original)} | {preview(current)} |',
        '',
    ]


def compare_sections(data):
    h = data['comparisonHistory']
    previous = h['r3']['byID'][IRIM]
    current = h['r4']['byID']
    m = data['measurements']
    lines = [
        '## 수정 전후 비교',
        '',
        'r2~r4의 이미지와 판정은 r5 승인 집계에서 제외했다. 6마길의 두 비교는 같은 카메라와 조명을 사용했다.',
        '',
        '### 6마길 18 · 벽돌 줄눈에 가린 글자',
        '',
        'r3 보류 · ' + rowlinks(previous),
        '',
        '> ' + previous['reviewNote'],
        '',
        'r4 ' + STATUS[current[IRIM]['result']] + ' · ' + rowlinks(current[IRIM]),
        '',
    ]
    lines += comparison(previous, current[IRIM], 'irim-band')
    lines += [
        m['basis'] + ' 글자 뒷면은 각 줄의 두 색 가운데 바탕에 더 가까운 쪽을 기준으로 했다. 단위는 mm다.',
        '',
        '| 버전 | 줄눈 끝 | 아래판 | 아래 글자 뒷면 | 위판 | 위 글자 뒷면 |',
        '| --- | ---: | ---: | ---: | ---: | ---: |',
    ]
    for v, row in m['irimDepths'].items():
        d = row['projectedFrontMm']
        top, bottom = [min(p['backMm'] for p in row['letters'] if p['band'] == b) for b in ('upper', 'lower')]
        lines.append(
            f'| {v} | {d["Concrete"]:.2f} | {d["Graphite"]:.2f} | {bottom:.2f} | {d["Yellow"]:.2f} | {top:.2f} |'
        )
    lines += [
        '',
        'r3에서는 줄눈이 아래판보다 19mm 더 나와 글자와 겹쳤다. r4에서는 아래판이 줄눈보다 6mm 앞에 있다. 글자 뒷면과 각 판 사이의 최소 간격은 아래쪽 4.13mm, 위쪽 5.17mm다. 색상별 앞뒷면과 간격은 [측정표](inspections.json)에 담았다.',
        '',
    ]
    original = h['r2']['byID'][KARA]
    change = h['r3']['byID'][KARA]
    lines += [
        '### 6마길 26 · 다락창과 처마',
        '',
        'r2는 판정이 없는 대조용 사본이다. r3에서 거울처럼 대칭이던 다락창 두 개를 오른쪽으로 비스듬히 올라가는 형태로 바꾸고, 1층 두 기둥과 출입구도 조정했다. r2부터 r4까지 본체·기단·지붕면의 정점 좌표와 면의 꼭짓점 인덱스는 같다. 사진에서 확인하지 못한 지붕 물매는 미확인이다.',
        '',
        'r2 · ' + rowlinks(original),
        '',
        'r3 · ' + rowlinks(change),
        '',
        'r4 · ' + rowlinks(current[KARA]),
        '',
    ]
    lines += comparison(original, change, 'kara-attic')
    lines += comparison(original, change, 'kara-shop')
    lines += [
        '지붕면 대조  '
        + ' · '.join(
            link(
                row['revision'],
                next(p['file'] for p in row['renders'] if p['camera']['name'] == 'review-13053-roof'),
            )
            for row in (original, change, current[KARA])
        ),
        '',
    ]
    past = current[CENT]
    latest = next(r for r in data['buildings'] if r['id'] == CENT)
    lines += [
        '### 6나길 153 · 차양과 벽돌 색',
        '',
        'r4 보류 · ' + rowlinks(past),
        '',
        '> ' + past['reviewNote'],
        '',
        'r5 ' + STATUS[latest['result']] + ' · ' + rowlinks(latest),
        '',
    ]
    for tag in ('centauri-ne', 'centauri-walk'):
        old = next(p for p in past['renders'] if p['camera']['name'] == tag)
        new = next((p for p in latest['renders'] if p['camera']['name'] == tag), None)
        fields = ('anchor', 'eye', 'target', 'lensMm', 'light')
        if new and all(old['camera'][k] == new['camera'][k] for k in fields):
            lines += comparison(past, latest, tag)
        else:
            lines += [link('!' + link('r4 보류 · ' + old['caption'], old['file']), old['file']), '']
            lines += [
                link('r5 · 다른 구도 또는 조명', new['file']) if new else 'r4 보류 구도만 표시했다.',
                '',
            ]
    lines += [
        '### 과거 사본의 판정과 원본',
        '',
        '이전 시점의 판정은 각 사본에만 적용된다. r2에는 카라하우스의 미판정 렌더 6장이 남아 있다.',
        '',
    ]
    for v, archive in h.items():
        sources = [
            link(v + ' 제작 목록', archive['manifest']['file']),
            link(v + ' 도시 사본', archive['district']['file']),
        ]
        for key, row in archive['byID'].items():
            if row['decisionFile']:
                sources.append(link(key + ' ' + STATUS[row['result']], row['decisionFile']))
        lines += [' · '.join(sources), '']
    return lines


def public_section(data):
    public = data['publicReferences']
    lines = [
        '## 공개자료 대조',
        '',
        '기존 자료의 사진 25장과 주소 확인 문서 2건, 가일로 36을 위한 추가 사진 5장과 원문 페이지 2건을 구분했다. 원문 링크 옆에는 SHA-256 앞 12자리를 표시했다. 전체 해시와 관찰 범위는 [근거표의 publicReferences](inspections.json)에 있다. 외부 사진은 링크로만 제공한다.',
        '',
        '자료 목록 `results.json` SHA-256  `' + public['indexSHA256'] + '`',
        '',
        '| 건물 | 분류 | 원문과 SHA-256 | 확인 범위 |',
        '| --- | --- | --- | --- |',
    ]

    def item(key, kind, ref, detail):
        return f'| {LABELS[key]} | {kind} | {link("원문", ref["url"])} `{ref["sha256"][:12]}` | {detail.replace("|", "·")} |'

    for key, src in public['buildings'].items():
        for r in src['media']:
            if r.get('kind') == 'addressOnly':
                lines.append(item(key, '문서', r, '주소·지번 대조만 가능'))
            else:
                n = r.get('imageNumber', r.get('ordinal', ''))
                lines.append(item(key, '사진 ' + str(n), r, r['observed']))
    x = public['buildings'][ONE]['extraEvidence']
    lines += [
        '',
        '### 가일로 36 · 별도 보조 자료',
        '',
        '촬영월은 미확인이다. 실내에서 유리문을 바라본 사진의 뒤집힌 영문과 창틀 접합부만 참고했다. 실내 글자로 건물 외부의 상호를 확정할 수 없다.',
        '',
        '| 건물 | 분류 | 원문과 SHA-256 | 확인 범위 |',
        '| --- | --- | --- | --- |',
    ]
    for p, title in zip(x['pages'], ('작업장 소개', '작업 후기'), strict=True):
        lines.append(item(ONE, '페이지', p, title))
    for p in x['photos']:
        lines.append(item(ONE, '추가 사진', p, p['scope']))
    return [*lines, '']


def markdown(data):
    c = data['counts']
    lines = [
        '# 골목 주택과 상가 입면 · 20261216-lanes / r5',
        '',
        f'**전체 {c["buildings"]}동 · 승인 {c["approved"]}동 · 보류 {c["held"]}동 · 판정 대기 {c["pending"]}동 · 승인 렌더 {c["renders"]}장**',
        '',
        data['scope'] + ' 상호는 촬영 당시 판독한 표기다. 현행 영업 여부와 실내 통행은 별도 확인이 필요하다.',
        '',
        ' · '.join(
            [
                '[전체 근거표와 SHA-256](inspections.json)',
                link('r5 제작 목록', data['manifest']['file']),
                link('r5 도시 사본', data['district']['file']),
                '[재생성 도구](rebuild.py)',
            ]
        ),
        '',
        '## 승인 보고서',
        '',
        '구도 이름과 카메라·조명 설정이 권장안과 모두 같을 때 권장 사용으로 집계했다. 판정에 포함된 다른 구도는 추가 사용으로 집계했다. 카메라 목록에만 있는 구도는 미사용이다.',
        '',
        '| 대상 | 판정 | 권장 사용 | 추가 사용 | 승인 합계 | 미사용 |',
        '| --- | --- | ---: | ---: | ---: | ---: |',
    ]
    for row in data['buildings']:
        if row['result'] != 'approved':
            continue
        count = len(row['renders'])
        more = len(row['additionalDecisionViews'])
        lines.append(
            f'| {row["label"]} | {link(row["reviewDecisionSHA256"][:10], row["decisionFile"])} | {count - more} | {more} | {count} | {len(row["recordedNotInDecision"])} |'
        )
    lines += [
        f'| **승인 {c["approved"]}동** | | **{c["recommendedUsed"]}** | **{c["additionalDecisionViews"]}** | **{c["renders"]}** | **{c["recordedNotInDecision"]}** |',
        '',
    ]
    if c['pending']:
        pending = [r['label'] for r in data['buildings'] if r['result'] == 'pending']
        lines += ['**판정 대기**  ' + ', '.join(pending), '']
    if c['held']:
        lines += [
            '## r5 보류 기록',
            '',
            '보류 사유와 판정에 사용된 구도를 남겼다. 각 이미지는 승인 집계에서 제외했다.',
            '',
        ]
        for row in data['buildings']:
            if row['result'] == 'held':
                lines += [
                    '### ' + row['label'] + ' · 보류',
                    '',
                    rowlinks(row),
                    '',
                    '> ' + row['reviewNote'].replace('\n', '\n> '),
                    '',
                    ' · '.join(link(img['caption'], img['file']) for img in row['renders']),
                    '',
                ]
    lines += [
        '## r5 승인 사본',
        '',
        '인용문은 해당 사본의 판정 원문이다. 판정 링크의 10자는 SHA-256 앞부분이다. 이미지를 누르면 r5 원본 렌더가 열린다.',
        '',
    ]
    for row in data['buildings']:
        if row['result'] != 'approved':
            continue
        lines += [
            '### ' + row['label'],
            '',
            rowlinks(row),
            '',
            '> ' + row['reviewNote'].replace('\n', '\n> '),
            '',
        ]
        main, refs = REFERENCES[row['id']]
        sources = [link(main, row['primaryURL'])]
        sources.extend(link(title, row['otherViews'][i]['url']) for i, title in refs.items())
        lines += [row['evidenceDate'], '', ' · '.join(sources), '']
        for name, title in (
            ('recommendedNotInDecision', '권장안 중 미사용'),
            ('recordedNotInDecision', '판정에서 제외한 카메라'),
        ):
            if row[name]:
                lines += [title + '  ' + ', '.join(f'`{v}`' for v in row[name]), '']
        lines.extend(gallery(row['renders']))
    lines.extend(compare_sections(data))
    lines.extend(public_section(data))
    lines += [
        '## 재생성 및 대조',
        '',
        '저장소 루트에서 Python 3.11 이상으로 실행한다. 3.13 이하에서는 사본의 좌표를 읽으려면 zstd 명령이 필요하다. 기본 실행은 현재까지의 판정으로 두 문서를 갱신한다. `--require-all`은 12동의 판정이 모두 있을 때만 실행한다. `--check`와 `--dry-run`은 파일을 쓰지 않는다.',
        '',
        '~~~sh',
        'python3 -B apps/blender/studies/real/lanes-review/rebuild.py --require-all',
        'python3 -B apps/blender/studies/real/lanes-review/rebuild.py --require-all --check',
        '~~~',
        '',
    ]
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--require-all', action='store_true', help='require all twelve decisions, approved or held'
    )
    parser.add_argument(
        '--references', type=Path, help='verify the original results.json and its local source files'
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--history-only', action='store_true', help='validate r2 to r4 only, without writing')
    mode.add_argument(
        '--dry-run', action='store_true', help='validate and assemble the gallery without writing'
    )
    mode.add_argument('--check', action='store_true', help='compare the current files without writing')
    args = parser.parse_args()
    if args.history_only:
        if args.require_all:
            parser.error('--history-only excludes r5')
        base, history = history_rows()
        public = public_sources(base, args.references)
        measurements = geometry_report(history, history['r4']['byID'])
        print('과거 사본 대조 완료', public['counts'], measurements['changedMeshArraysR3ToR4'])
        return
    data = inspect(args.require_all, args.references)
    outputs = {
        'README.md': markdown(data),
        'inspections.json': json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n',
    }
    if not args.dry_run:
        for name, text in outputs.items():
            path = HERE / name
            payload = text.encode('utf-8')
            if args.check:
                require(path.is_file() and path.read_bytes() == payload, f'{name} 재생성 필요')
            else:
                path.write_bytes(payload)
    print('검사 완료' if args.check or args.dry_run else '기록 완료', data['counts'])


if __name__ == '__main__':
    try:
        main()
    except (KeyError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc))
