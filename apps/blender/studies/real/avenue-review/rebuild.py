"""과천대로·가일로 11동의 검수 기록과 판정 렌더를 대조한다. --check는 읽기 전용이다."""
from pathlib import Path
import re
import runpy
import struct
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
# Reuse the signed image, camera, per-edition and CLI checks of the other
# local galleries. None of their batch-specific supplements should run here.
foothills = runpy.run_path(str(HERE.parent / 'foothills-review/rebuild.py'))
common = foothills['common']
read, require, link = common.read, common.require, common.link

AVENUE = common.Gallery(HERE, '20261216-avenue', {
    'B_13192': '과천대로12길 140 · 이노스피어',
    'B_13611': '과천대로12다길 23 · 에버그린하우스',
    'B_472': '가일로 56 · 오페라박물관 전시동',
    'B_14192': '가일1로 29', 'B_423': '가일1로 30 · 숲속의하얀집',
    'B_447': '가일로 8 · 애니카랜드',
    'B_7726': '가일로 36-1 · 원하우스빌',
    'B_471': '가일로 48 · 오페라박물관 교육동',
    'B_12891': '과천대로6길 75 · JYP빌딩',
    'B_13032': '과천대로6길 74',
    'B_3113': '과천대로 157 · 티스테이션',
}, '과천대로·가일로 11동', '[제작 전 대조](../../../review-queue/20261216-avenue/field/README.md)')

MANIFESTS = {
    'r1': 'e6ad45a6b271baab40774f8673456061ad67c4388f43490c9d8391cd889a0d9e',
    'r2': 'db24a5f7a984c40837756d17db89ce00be2c5f9971252ee86af5d94ce88ba435',
}


def dependencies(gallery, editions):
    """Verify all inputs against their archived copies, including the two different masters."""
    base = gallery.queue / 'baseline'
    result = {}
    for rev, digest in MANIFESTS.items():
        require(editions[rev]['manifest']['sha256'] == digest, rev + ' 제작 목록 변경')
        root = gallery.queue / rev
        q = read(root / 'queue.json')
        files = {}
        for original, sha in q['inputs'].items():
            name = Path(original).name
            if original == 'apps/blender/Gwacheon-Real.blend' and rev == 'r1':
                file = gallery.queue.parent / 'baselines' / sha / name
            elif name.endswith('.blend'):
                file = base / name
            elif '/generated/' in original:
                file = base / 'generated' / name
            else:
                file = root / 'sources' / name
            files[original] = gallery.proof(file, sha)
        parent = files['apps/blender/Gwacheon-Real.blend']
        result[rev] = dict(parent=parent, parentSHA256=parent['sha256'], keep=q['recipe']['keep'], sources=files)
    require(result['r1']['keep'] == result['r2']['keep'], '기존 부품 목록 변경')
    return result


def field_groups(gallery, editions):
    """Use the r2 archive to identify actual candidates independently of team folder order."""
    field = gallery.queue / 'field'
    groups = []
    for previous, source in zip(editions['r1']['sources'], editions['r2']['sources'], strict=True):
        ids = source['ids']
        require(ids == previous['ids'], '사본별 대상 변경')
        paths = list(field.glob('*/' + Path(source['code']['file']).name))
        require(len(paths) == 1, '현장 제작 경로 확인 필요 ' + source['module'])
        folder = paths[0].parent
        if previous['module'] != source['module']:
            gallery.proof(gallery.queue / 'r2/sources' / Path(previous['code']['file']).name,
                          previous['code']['sha256'])
        files = {k: gallery.proof(folder / Path(source[k]['file']).name, source[k]['sha256'])
                 for k in ('code', 'evidence')}
        groups.append(dict(group=folder.name, ids=ids, readme=gallery.proof(folder / 'README.md'),
                           originalModule=previous['module'], r2Module=source['module'], **files))
    return groups


def references(row):
    """Normalize the six survey formats. A post date never becomes a capture date."""
    extra = row['supportingEvidence']
    notes = {v['url']: v['title'] for v in row['otherViews']}
    result = []

    def add(item, kind, url=None, sha=None):
        url = url or item.get('page') or item['url']
        digest = sha or next((item[k] for k in ('imageSHA256', 'captureSHA256', 'screenshotSha256', 'sha256')
                              if k in item), None)
        require(digest and re.fullmatch('[a-f0-9]{64}', digest), row['id'] + ' 자료 해시 확인 필요')
        capture = (item.get('captureMonth') or item.get('month') or item.get('capture')
                   or item.get('shotOn') or item.get('captureDate'))
        posted = item.get('published') or item.get('posted')
        note = item.get('observation') or item.get('observed') or item.get('note') or notes.get(url)
        query = parse_qs(urlsplit(url).query)
        if 'panoid' in query:
            kind = '로드뷰 ' + query['panoid'][0] + ' · ' + query['pan'][0] + '°'
        result.append(dict(kind=kind, url=url, capture=capture, posted=posted,
                           accessed=item.get('accessed') or item.get('retrieved'),
                           sha256=digest, observed=note))

    for item in extra.get('fieldObservations', []):
        add(item, {'design': '도면', 'project': '작품 소개', 'photo': '사진'}.get(item.get('type'), '로드뷰'))
    for item in [*extra.get('roadviewEvidence', []), *extra.get('fieldViews', []),
                 *extra.get('fieldReview', {}).get('views', [])]:
        add(item, '로드뷰')
    for item in [*row['photos'], *extra.get('fieldPhotos', [])]:
        add(item, '사진')
    for item in extra.get('storePhotos', []):
        for image in item['images']:
            add(item, '점포 사진', sha=image['sha256'])
    if extra.get('fieldPlan'):
        item = extra['fieldPlan']
        add(item, '평면도', url=item['source'])
    require(result, row['id'] + ' 자료 누락')
    return result


def tables(gallery, editions, deps, groups, observations):
    lines = ['## 제작 원본과 건물별 사본', '',
             '| 판 | 기준 도시 | GIS 원본 | 제작 목록 | 도시 사본 | 대조한 입력 |',
             '| --- | --- | --- | --- | --- | ---: |']

    def proof(item):
        return link(item['sha256'][:12], item['file'])

    for rev, inputs in deps.items():
        edition = editions[rev]
        refs = [inputs['parent'], inputs['sources']['apps/blender/Gwacheon.blend'],
                edition['manifest'], edition['district']]
        lines.append('| ' + ' | '.join([rev, *map(proof, refs), str(len(inputs['sources']))]) + ' |')
    lines.extend(['', 'r2에서는 이노스피어의 보완 모듈을 분리하고 기존 함수를 유지했다. '
                  '현장 대조표는 제작 당시의 기록이다. 승인과 보류는 각 판의 판정 파일에서만 읽었다.', '',
                  '| 건물 | r1 개별 사본 | r2 개별 사본 | 현장 기록 | r2 근거 자료 |',
                  '| --- | --- | --- | --- | ---: |'])
    rows = {rev: {r['id']: r for r in edition['buildings']} for rev, edition in editions.items()}
    for group in groups:
        for key in group['ids']:
            copies = [link(r['individualSHA256'][:12], r['individualFile'])
                      for r in (rows['r1'][key], rows['r2'][key])]
            ref = link('현장 대조표', group['readme']['file'])
            lines.append(f'| {gallery.labels[key]} | {copies[0]} | {copies[1]} | {ref} | {len(observations[key])}건 |')
    lines.extend(['', '## r2 자료와 확인 범위', '',
                  '촬영일과 게시일을 구분했다. 같은 촬영점에서 본 여러 방향도 각각 표시했다. '
                  '외부 자료의 SHA-256은 보관한 근거표에서 가져왔다. 원본 이미지를 다시 내려받지 않았다.', ''])
    for key, refs in observations.items():
        r = rows['r2'][key]
        lines.extend([f'<details><summary>{r["label"]} · {len(refs)}건</summary>', '', r['observation'], ''])
        for title, field in [('후면', 'rearEvidence'), ('옥상', 'roofPhoto')]:
            if r[field]:
                lines.extend([f'**{title}** {r[field]}', ''])
        lines.extend(['| 출처 | 촬영 | 게시 | SHA-256 앞 12자리 | 판독 내용 |', '| --- | --- | --- | --- | --- |'])
        for item in refs:
            ref = link(item['kind'], item['url'])
            text = (item['observed'] or '근거표 참조').replace('|', '&#124;').replace('\n', ' ')
            lines.append(f'| {ref} | {item["capture"] or "미확인"} | {item["posted"] or "—"} | '
                         f'{item["sha256"][:12]} | {text} |')
        lines.extend(['', '</details>', ''])
    return lines


def supplement(data, gallery):
    editions = {**data['history'], data['revision']: data}
    require(MANIFESTS.keys() <= editions.keys(), 'r1과 r2 제작 목록이 필요합니다.')
    for edition in editions.values():
        for row in edition['buildings']:
            row['resultKo'] = common.STATUS[row['result']]
    deps = dependencies(gallery, editions)
    groups = field_groups(gallery, editions)
    observations = {row['id']: references(row) for row in editions['r2']['buildings']}
    pairs, comparison = foothills['comparison'](gallery, editions)
    sections = tables(gallery, editions, deps, groups, observations)
    return dict(sourceDependencies=deps, fieldGroups=groups, r2References=observations,
                renderComparisons=pairs), comparison + sections


def main():
    # The shared reader already checks for a race while reading the reviews.
    # Also cover the later verification of the frozen inputs and field files.
    initial = common.snapshot(AVENUE)
    latest = next(reversed(initial)).name
    gallery = AVENUE._replace(field=f'[건물별 판정과 렌더](#{latest}-건물별-판정) · ' + AVENUE.field)

    def checked(data, gallery):
        result = supplement(data, gallery)
        require(initial == common.snapshot(gallery), '검수 중 판정 또는 렌더가 바뀌었습니다. 다시 실행하세요.')
        return result

    common.main(gallery, checked, __doc__)


if __name__ == '__main__':
    try:
        main()
    except (KeyError, ValueError, OSError, TypeError, StopIteration, struct.error) as exc:
        raise SystemExit(str(exc))
