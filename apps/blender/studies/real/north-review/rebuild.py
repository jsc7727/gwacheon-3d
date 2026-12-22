"""과천대로12나길·12다길의 사본별 검수와 현장 자료를 대조한다. 외부 사진은 다시 받지 않는다."""
import importlib.util
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('review_gallery', HERE.parent / 'gail-review/rebuild.py')
common = importlib.util.module_from_spec(spec)
spec.loader.exec_module(common)
read, require, link = common.read, common.require, common.link

NORTH = common.Gallery(HERE, '20261216-north', {
    'B_12071': '12다길 3 · 다온당라이프', 'B_13274': '12다길 6',
    'B_14034': '12나길 9', 'B_14031': '12다길 11',
    'B_13531': '12다길 16 · THE SOUTH', 'B_13431': '12다길 19',
}, '과천대로12나길·12다길', '[현장 사진과 촬영점](../../../review-queue/20261216-north/field/README.md)')

# The field candidate predates the module split. Do not substitute its
# .py hashes for those of the actual frozen r1 or r2 modules.
MANIFESTS = {
    'r1': '809c3e6f6a0029db8908da04a8e28493fe3f027ac1dd11b710da87b2dcc42e4a',
    'r2': '18aaac6b73a4892f1461c5c15d07333bbfa84cebd9cff01491e69d9ea774ea0e',
}
FIELD = {
    'candidate.json': 'fdf175c175cccdc12822c3b9b010004a65d3275dbc582fe42bb13a04b0081820',
    'daondang-daon-check.json': '39da10be101c4c099da3b5535c32784e14416cfb18f007955c35c326d813038f',
    'daondang-evidence.json': 'e640b443e547d6329703da7e2f2b004103598e6d4dceee18c12bc79de2002da8',
    'panels-evidence.json': 'f5d506c96d65c7686c4a10dfc317be14cef41425d5e7d97a22921f0f07c364c6',
    'panels-rays.json': '6e874174186aa131b208529238dfa69246ffe818897e800899bbf36b20c8f49e',
    'south-checks.json': '4c6a37ddb33da36d51773ee6398dc14bd20680800417795363bcdf3f1afcd438',
    'south-evidence.json': '3a8a5a86ba8a22a08802b4b7099b559a3666e2b2503f446156be7658aadc7db5',
    'south-gallery.json': 'dd28d3515c6f02ed5183d61598b6bea903c291acb088cae3eb738007eb82187f',
    'south-rays.json': 'bf0970b7aecbdea877c835b63623da6618aae728eac6a8f008b8957ec6f34bca',
    'south-screenings.json': '1ff7a7b1ebb33efcf3dab75a6ebdf23a778ab6947958cb26daac26d865668604',
}


def source_history(versions, gallery, candidate):
    for rev, digest in MANIFESTS.items():
        require(versions[rev]['manifest']['sha256'] == digest, f'{rev} 제작 목록 변경')
    require(candidate['parent'] == MANIFESTS['r1'], '현장 후보의 부모 해시 불일치')
    initial = candidate['sourceHashes']
    change = []
    by_module = {v['module']: v for v in versions['r1']['sources']}
    for current in versions['r2']['sources']:
        before = next(s for s in by_module.values() if s['ids'] == current['ids'])
        old, new = before['module'], current['module']
        source = Path(current['evidence']['file']).name
        require(current['evidence']['sha256'] == initial['packages/gis/' + source], source)
        draft = initial['apps/blender/' + old + '.py']
        if old == new:
            require(draft == current['code']['sha256'], new)
        else:
            gallery.proof(gallery.queue / 'r2/sources' / (old + '.py'), before['code']['sha256'])
        change.append(dict(ids=current['ids'], originalModule=old, candidateSHA256=draft,
                           r2Module=new, r2SHA256=current['code']['sha256']))
    # Keep the parent and reused helpers separate for each version.
    dependencies = {}
    names = {s['module'] for rec in versions.values() for s in rec['sources']}
    for rev, version in versions.items():
        root = gallery.queue / rev
        inputs = read(root / 'queue.json')['inputs']
        active = {s['module'] for s in version['sources']}
        shared = [gallery.proof(root / 'sources' / (name + '.py'), inputs[path])
                  for name in sorted(names - active)
                  if (path := 'apps/blender/' + name + '.py') in inputs]
        dependencies[rev] = dict(parentSHA256=inputs['apps/blender/Gwacheon-Real.blend'], sharedModules=shared)
    return change, dependencies


def field_references(field, versions):
    daon = read(field / 'daondang-evidence.json')
    coffee = daon['references']
    panels = read(field / 'panels-evidence.json')
    south = read(field / 'south-evidence.json')
    inputs = dict(daondang=daon['inputs'], lane12=panels['sources'], south=south['sourceHashes'])
    # These are the inputs to the field comparisons, before the r2 split.
    for s in versions['r1']['sources']:
        for original in (s['code'], s['evidence']):
            key = Path(original['file']).name
            require(any(Path(p).name == key and digest == original['sha256']
                        for group in inputs.values() for p, digest in group.items()), key)
    require(panels['sources']['panels/rays.json'] == FIELD['panels-rays.json'], '현장 시선 파일 불일치')
    records = {row['id']: row for row in versions['r2']['buildings']}
    require(records['B_12071']['photos'] == coffee['photos'], '테스터커피 사진 출처 불일치')
    require(records['B_12071']['supportingEvidence']['brandSource'] == coffee['brandSource'], '브랜드 자료 불일치')
    portfolio = records['B_13531']['supportingEvidence']['officialGallery']
    require(portfolio['sha256'] == south['files']['5299099.html'] and
            portfolio['url'] == south['web']['TheSouth'], '미래하우징 원문 불일치')
    archive = read(field / 'south-gallery.json')
    require(len(archive) == len(south['gallery']) == 8, '미래하우징 사진 목록 불일치')
    selected = {p['sha256']: p for p in records['B_13531']['photos']}
    for source, observation in zip(archive, south['gallery']):
        require(source.items() <= observation.items(), source['title'])
        photo = selected.get(source['sha256'])
        if photo:
            require(observation.items() <= photo.items(), source['title'])
    require(len(selected) == 5 and selected.keys() <= {x['sha256'] for x in archive}, '준공 사진 대조 실패')
    return dict(fieldInputs=inputs, testerCoffee=coffee, panelsPublic=panels['public'], southPublisher=portfolio,
                southPages=south['web'], southPageHashes=south['files'],
                southPhotos=[dict(**p, inR2=p['sha256'] in selected) for p in south['gallery']])


def supplement(data, gallery):
    field = gallery.queue / 'field'
    versions = {**data['history'], data['revision']: data}
    files = {name: gallery.proof(field / name, digest) for name, digest in FIELD.items()}
    for p in sorted(field.iterdir()):
        if p.is_file() and p.suffix in ('.md', '.json') and p.name not in files:
            files[p.name] = gallery.proof(p)
    candidate = read(field / 'candidate.json')
    change, dependencies = source_history(versions, gallery, candidate)
    references = field_references(field, versions)
    lines = ['## 현장 자료와 r2 제작 근거', '',
             'r1 이후 다온당과 12나길·12다길 패널의 보완 코드를 별도 모듈로 옮겨 r2를 제작했다. '
             '제작 목록별 원본 해시와 아래 현장 후보 해시를 구분했다. '
             '사진의 출처와 해시는 보관 기록끼리 대조했다. 이번 검사에서는 외부 사진을 다시 내려받지 않았다.', '',
             '| r1 모듈 | 후보 코드 SHA-256 앞 12자리 | r2 모듈 |',
             '| --- | --- | --- |']
    for item in change:
        lines.append(f'| {item["originalModule"]} | {item["candidateSHA256"][:12]} | {item["r2Module"]} |')
    lines.extend(['', ' · '.join(link(name, item['file']) for name, item in files.items()), '',
                  '### 테스터커피와 THE SOUTH', '',
                  '테스터커피 게시일과 미래하우징의 EXIF 촬영일을 구분했다. 브랜드 대표 사진은 외장이 달라 제외했다. '
                  '미래하우징 실내 복층 사진 3장은 r2 제작 근거에 포함하지 않았다.', '',
                  '| 대상 | 출처 | 시점 | 사진 SHA-256 앞 12자리 | r2 관찰 범위 |',
                  '| --- | --- | --- | --- | --- |'])
    for photo in references['testerCoffee']['photos']:
        lines.append(f'| 테스터커피 | {link("게시물", photo["url"])} | 게시 {photo["published"]} | '
                     f'{photo["sha256"][:12]} | {photo["observed"]} |')
    for photo in references['southPhotos']:
        if photo['inR2']:
            lines.append(f'| THE SOUTH | {link("미래하우징", photo["source"])} | 촬영 {photo["dateOriginal"][:10].replace(":", "-")} | '
                         f'{photo["sha256"][:12]} | {photo["observed"]} |')
    lines.append('')
    for rev, record in data['history'].items():
        if not any(row['decisionFile'] for row in record['buildings']):
            continue
        lines.extend([f'## {rev} 이전 판정 기록', '',
                      '| 건물 | 판정 | 구도 | 판정 렌더 |', '| --- | --- | --- | ---: |'])
        for row in record['buildings']:
            result = common.STATUS[row['result']]
            if row['decisionFile']:
                result = link(result, row['decisionFile'])
            cameras = link('카메라', row['cameraFile']['file']) if row['cameraFile'] else '—'
            lines.append(f'| {row["label"]} | {result} | {cameras} | {len(row["renders"])} |')
        lines.append('')
    return dict(fieldFiles=files, fieldCandidate=candidate, moduleChanges=change,
                sourceDependencies=dependencies, publicReferences=references), lines


if __name__ == '__main__':
    try:
        common.main(NORTH, supplement, __doc__)
    except (KeyError, ValueError, OSError, TypeError, StopIteration, struct.error) as exc:
        raise SystemExit(str(exc))
