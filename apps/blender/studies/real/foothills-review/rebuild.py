"""가일로·가일1로 14동의 사본, 판독 근거와 판정 렌더를 검증하고 갤러리를 다시 만든다."""
from pathlib import Path
from types import SimpleNamespace
import re
import runpy
import struct

HERE = Path(__file__).resolve().parent
common = SimpleNamespace(**runpy.run_path(str(HERE.parent / 'gail-review/rebuild.py')))
read, require, link = common.read, common.require, common.link

FOOTHILLS = common.Gallery(HERE, '20261216-foothills', {
    'B_6040': '가일로 19', 'B_11892': '가일로 21 · 반야문화재보존',
    'B_459': '가일로 22', 'B_3969': '가일로 23', 'B_458': '가일로 24', 'B_456': '가일로 26',
    'B_8309': '가일로 26-14 · 솔하임 A동', 'B_8308': '가일로 26-14 · 솔하임 B동',
    'B_13971': '가일1로 21', 'B_417': '가일1로 22', 'B_8005': '가일1로 26-12 · 메이플빌리지 제1동',
    'B_3531': '가일1로 26-8', 'B_429': '가일1로 23', 'B_11460': '가일1로 34 · 장연재',
}, '가일로·가일1로 14동', '[현장 대조와 제작 후보](#현장-대조와-제작-후보)')

# Immutable first two editions. Later editions retain their own recipes,
# evidence, review outcomes and checksums, never those of a former edition.
MANIFESTS = {
    'r1': '6ab01d580c531373d7466bb5bd49ff3f2162d16231cf035fb80446ab384de3ce',
    'r2': '752699846d9240a1fc387e67e573f37b5fdf56333bd460c3a52f7acbee84c26a',
}
# The r2 group order is pinned by its manifest, including both renamed modules.
FIELDS = {
    'banya': '8309b5efe11a85fdabe346b559324a232d8e942fe9c00c0800cc27b311c99b37',
    'steps': '018284d9a52cc8f0642208dd68d24bab4c8564eb25aa7b8a08bd0a4c70915696',
    'blue2': '31db3672c563b282b78db84e1237a3b17595add1b62060c04357177bbba0aa0a',
    'solheim2': '1de1ba6b78def5898b02f79f4b83a04c7a67f1cf292ca79813566feafc8e79d2',
    'gables2': '64bfa67f00f718d60036aec2eab224a55c33db39637f637b8009cc4b007b777d',
    'twins2': 'c474309ec5394a797a67cbfee2fcc8e58ea1bb26a2436a5f9517669bc2da6613',
    # This group has no standalone checksum list.
    'terraces2': {
        'README.md': 'b67be729dfdbd95c6ac280d23b67e58736e09ca0a914923f5720f230fe1cf2d0',
        'gail1-terraces-review.json': '8e58e6a0f69e944db2d49bcfaefebecb61fa6448c23900d33bbb34e5c37fce7c',
        'gail1_terraces.py': '34a9c0c5bd7fbbcb06983069c116dd104ac97b2e31c877660d4dbae544af847b',
    },
}


def dependencies(gallery, versions):
    """Check the frozen local sources, not the mutable working copies."""
    result = {}
    for rev, edition in versions.items():
        if rev in MANIFESTS:
            require(edition['manifest']['sha256'] == MANIFESTS[rev], rev + ' 제작 목록 변경')
        folder = gallery.queue / rev
        inputs = read(folder / 'queue.json')['inputs']
        result[rev] = dict(parentSHA256=inputs['apps/blender/Gwacheon-Real.blend'], sources={
            name: gallery.proof(folder / 'sources' / Path(name).name, sha)
            for name, sha in inputs.items() if '/generated/' not in name and not name.endswith('.blend')
        })
    return result


def field_records(gallery, versions):
    groups = []
    old = versions['r1']['sources']
    new = versions['r2']['sources']
    for (name, pin), previous, source in zip(FIELDS.items(), old, new, strict=True):
        root = gallery.queue / 'field' / name
        files = {}
        if isinstance(pin, str):
            files['sha256.json'] = gallery.proof(root / 'sha256.json', pin)
            checks = read(root / 'sha256.json')
        else:
            checks = pin
        for path, digest in checks.items():
            require((root / path).resolve().is_relative_to(root.resolve()), path)
            files[path] = gallery.proof(root / path, digest)
        require(previous['ids'] == source['ids'], name + '의 건물 배정 변경')
        for key in ('code', 'evidence'):
            file = Path(source[key]['file']).name
            require(files[file]['sha256'] == source[key]['sha256'], name + ' 후보와 r2 사본 불일치 ' + file)
        if previous['module'] != source['module']:
            # gail_blue and solheim also serve other buildings.
            gallery.proof(gallery.queue / 'r2/sources' / (previous['module'] + '.py'), previous['code']['sha256'])
        groups.append(dict(group=name, ids=source['ids'], fieldFiles=files,
                           originalModule=previous['module'], r2Module=source['module']))
    return groups


def roof_studies(gallery):
    """A standalone roof study is not part of the approved district."""
    studies = {}
    for key, folder, glb in [('B_13971', 'gables2/roof-study', 'B_13971-roof.glb'),
                             ('B_11460', 'terraces-roof', 'B_11460-roof-court.glb')]:
        root = gallery.queue / 'field' / folder
        info = read(root / 'inspection.json')
        require(info['buildingId'] == key and info['estimate'] is True and info['applied'] is False
                and info['approved'] is False, key + ' 지붕 사본 상태 확인 필요')
        studies[key] = dict(readme=gallery.proof(root / 'README.md'), inspection=gallery.proof(root / 'inspection.json'),
                            model=gallery.proof(root / glb, info['glbSHA256']), approved=False, applied=False)
    return studies


def evidence_table(gallery, groups, versions, roofs):
    lines = ['## 현장 대조와 제작 후보', '',
             '각 묶음의 보완 코드와 판독 기록을 r2에 보관된 파일과 대조했다. 가일로 24·26과 솔하임은 공통 함수가 있는 기존 모듈을 유지하고 보완 코드를 분리했다.', '',
             '| 건물 | 현장 기록 | r1 모듈 | r2 모듈 |', '| --- | --- | --- | --- |']
    for group in groups:
        labels = ' · '.join(gallery.labels[k] for k in group['ids'])
        ref = link(group['group'], group['fieldFiles']['README.md']['file'])
        lines.append(f'| {labels} | {ref} | {group["originalModule"]} | {group["r2Module"]} |')
    lines.extend(['', '독립 검토용 지붕 사본은 입면 판정과 구분했다. ' +
                  ' · '.join(link(gallery.labels[k], s['readme']['file']) for k, s in roofs.items()), '',
                  '### 사진과 도면', '',
                  '게시일과 촬영일을 구분한다. 아래 해시는 r2에 기록한 사진·도면의 값이다. 외부 원본은 다시 내려받지 않았다.', '',
                  '| 건물 | 출처 | 게시일 | SHA-256 앞 12자리 | 관찰 범위 |', '| --- | --- | --- | --- | --- |'])
    types = {'photo': '사진', 'section': '단면', 'elevation': '입면'}
    for row in versions['r2']['buildings']:
        for photo in row['photos']:
            require(re.fullmatch('[a-f0-9]{64}', photo['sha256']) and photo['observed'], row['id'])
            title = types.get(photo.get('kind'), '사진') + ' ' + photo.get('number', '')
            ref = link(title.strip(), photo.get('source') or photo['url'])
            date = photo.get('published') or photo['posted']
            lines.append(f'| {row["label"]} | {ref} | {date} | {photo["sha256"][:12]} | {photo["observed"]} |')
    lines.append('')
    return lines


def comparison(gallery, versions):
    # Never pair images by filename alone. Compare all signed cameras and
    # distinguish an identical eye/target/lens/light from a revised framing.
    lines = []
    pairs = []
    editions = list(versions.values())
    for before, after in zip(editions, editions[1:]):
        a, b = before['revision'], after['revision']
        lines.extend([f'## {a} → {b} 건물별 대조', '',
                      '사본 링크 옆에 판정과 판정에 사용한 렌더 수를 표시한다. 촬영점과 추천 구도는 검수 결과에 포함하지 않는다.', '',
                      f'| 대상 | {a} 사본과 판정 | {b} 사본과 판정 | 권장 구도 수 | {a} 대조 범위 | {b} 대조 범위 |',
                      '| --- | --- | --- | --- | --- | --- |'])
        rows = {row['id']: row for row in before['buildings']}
        for current in after['buildings']:
            key = current['id']
            prior = rows[key]
            cells = [gallery.labels[key]]
            for row in (prior, current):
                decision = common.STATUS[row['result']]
                if row['decisionFile']:
                    decision = link(decision, row['decisionFile'])
                value = link(key, row['individualFile']) + ' · ' + decision + f' {len(row["renders"])}장'
                if row is prior and row['renders']:
                    value += '<br>' + ' '.join(link(str(i), r['file']) for i, r in enumerate(row['renders'], 1))
                cells.append(value)
            cells.append(f'{len(prior["recommended"])} → {len(current["recommended"])}')
            cells.extend(link(row['visualScope'].replace('|', '&#124;'), row['sourceEvidence']['file'])
                         for row in (prior, current))
            lines.append('| ' + ' | '.join(cells) + ' |')
            left = {r['name']: r for r in prior['renders']}
            right = {r['name']: r for r in current['renders']}
            for name in sorted(left.keys() & right.keys()):
                x, y = left[name], right[name]
                pairs.append(dict(id=key, before=a, after=b, name=name, left=x['file'], right=y['file'],
                                  sameCameraAndLight=x['camera'] == y['camera']))
        lines.append('')
    if pairs:
        lines.extend(['### 판정에 사용한 같은 이름의 렌더', '',
                      '| 건물과 구도 | 이전 | 이후 | 카메라와 조명 |', '| --- | --- | --- | --- |'])
        for item in pairs:
            same = '동일' if item['sameCameraAndLight'] else '변경'
            lines.append(f'| {gallery.labels[item["id"]]} · {item["name"]} | '
                         f'!{link(item["before"], item["left"])} | !{link(item["after"], item["right"])} | {same} |')
        lines.append('')
    return pairs, lines


def supplement(data, gallery):
    versions = {**data['history'], data['revision']: data}
    require('r2' in versions, 'r2 제작 목록이 아직 없습니다. 제작 완료 후 다시 실행하세요.')
    deps = dependencies(gallery, versions)
    fields = field_records(gallery, versions)
    roofs = roof_studies(gallery)
    pairs, lines = comparison(gallery, versions)
    return dict(sourceDependencies=deps, fieldGroups=fields, roofStudies=roofs, renderComparisons=pairs), (
        evidence_table(gallery, fields, versions, roofs) + lines)


if __name__ == '__main__':
    try:
        common.main(FOOTHILLS, supplement, __doc__)
    except (KeyError, ValueError, OSError, TypeError, StopIteration, struct.error) as exc:
        raise SystemExit(str(exc))
