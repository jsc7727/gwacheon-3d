"""Shared local gallery for the two Nagil queues. No Blender or network access."""
from pathlib import Path
import re
import runpy
import struct
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent.parent
# The shared CLI checks individual files, manifest, decisions, signed images
# and cameras. The comparison helper keeps older reviews separate.
foothills = runpy.run_path(str(ROOT / 'foothills-review/rebuild.py'))
common = foothills['common']
read, require, link = common.read, common.require, common.link

PARKVIEW = '89aeb0442436db4964c62d33e64ba7b3a3cf86915a0423acc6d5a1fed5c902d2'
SUPPLEMENTS = {
    'gables': '574e476d3e45a537b85de0a5d63e9e3c9fa7a77eb21b99d3ea7ba2c58f564269',
    'may': 'fe968b8b080cb2d70300c671208e7cd0d525b793f110ca18e3676175e2ceca65',
    'mokha': '2ff41af8f16aa985a23f57d15c9bdf4f929af3319bc66877ebe6c667014a817f',
    'daon': '747dbbe4961de2261e1a2bee961e97f1b083d6351ba973f4b8433e3df6258b18',
}


def dependencies(gallery, editions, hashes):
    """Use content-addressed parent cities. The GIS archive is common to both."""
    queue = gallery.queue.parent
    gis = queue / '20261216-avenue/baseline'
    result = {}
    for rev, edition in editions.items():
        if rev in hashes:
            require(edition['manifest']['sha256'] == hashes[rev], rev + ' 제작 목록 변경')
        root = gallery.queue / rev
        manifest = read(root / 'queue.json')
        inputs = manifest['inputs']
        files = {}
        for path, digest in inputs.items():
            name = Path(path).name
            if path == 'apps/blender/Gwacheon-Real.blend':
                archived = queue / 'baselines' / digest / name
            elif path == 'apps/blender/Gwacheon.blend':
                archived = gis / name
            elif path.startswith('packages/gis/generated/'):
                archived = gis / 'generated' / name
            else:
                archived = root / 'sources' / name
            files[path] = gallery.proof(archived, digest)
        if rev in hashes and (rev == 'r1' or gallery.batch.endswith('-east')):
            require(inputs['apps/blender/nagil_parkview.py'] == PARKVIEW, '공통 갈현파크뷰 모듈 변경')
        master = files['apps/blender/Gwacheon-Real.blend']
        result[rev] = dict(parentSHA256=master['sha256'], parent=master,
                           sources=files, keep=manifest['recipe']['keep'])
    require(result['r1']['keep'] == result['r2']['keep'], '원본 보존 부품 목록 변경')
    return result


def candidates(gallery, versions):
    groups, records = [], {}
    field = gallery.queue / 'field'
    for old, new in zip(versions['r1']['sources'], versions['r2']['sources'], strict=True):
        ids = new['ids']
        require(ids == old['ids'], '제작 순번 또는 대상 변경')
        # The parkview team filed its new code under the old name. The
        # installation step renamed only that local copy to protect summit.
        module = old['module'] + '.py'
        expected = 'nagil_parkview_details' if module == 'nagil_parkview.py' else old['module']
        require(new['module'] == expected, 'r2 모듈 배정 확인 필요 ' + expected)
        folders = [p.parent for p in field.glob('*/' + module)]
        require(len(folders) == 1, '현장 후보 파일 누락 또는 중복 ' + module)
        folder = folders[0]
        group = dict(group=folder.name, ids=ids, originalModule=old['module'], r2Module=new['module'],
                     readme=gallery.proof(folder / 'README.md'),
                     code=gallery.proof(folder / module, new['code']['sha256']),
                     evidence=gallery.proof(folder / Path(new['evidence']['file']).name, new['evidence']['sha256']))
        if folder.name in SUPPLEMENTS:
            path = folder / 'evidence.json'
            group['supplement'] = gallery.proof(path, SUPPLEMENTS[folder.name])
            data = read(path)
            require(data['batch'] == gallery.batch and data['status'] == 'pending' and
                    not any(data[k] for k in ('applied', 'approved', 'blenderChecked')), folder)
            require(set(data.get('records', data.get('buildings'))) == set(ids), folder)
            for name, digest in data['candidateSHA256'].items():
                require(Path(name).name == name, name)
                gallery.proof(folder / name, digest)
            records.update(data.get('records', {}))
        groups.append(group)
    return groups, records


def references(row, record):
    """Collect photographed views from both the frozen JSON and the team's separate survey."""
    extra = row['supportingEvidence']
    update = extra.get('referenceUpdate', {})
    images = []

    def add(item, kind, capture=None, url=None):
        url = url or item['url']
        digest = item.get('imageSHA256') or item['sha256']
        require(re.fullmatch('[0-9a-f]{64}', digest), row['id'] + ' 자료 해시 확인 필요')
        note = next((item[k] for k in ('observation', 'note', 'read', 'scope') if item.get(k)), None)
        images.append(dict(kind=kind, url=url, capture=capture, published=item.get('published'),
                           observed=note, sha256=digest))

    for item in [*extra.get('fieldObservations', []), *extra.get('fieldViews', []),
                 *update.get('street', []), *record.get('views', [])]:
        parts = urlsplit(item['url'])
        query = parse_qs(parts.query)
        capture = next(item[k] for k in ('month', 'captureMonth', 'date', 'captured') if item.get(k))
        if 'panoid' in query:
            kind = f"카카오 {query['panoid'][0]} · {query['pan'][0]}°"
        else:
            require(parts.hostname == 'map.naver.com' and 'p' in query, item['url'])
            kind = '네이버 ' + query['p'][0].split(',')[1] + '°'
        add(item, kind, capture)
    require(images, row['id'] + ' 거리 자료 없음')
    for photo in update.get('shopPhotos', []):
        add(photo, '점포 사진', photo.get('capture'))
    if extra.get('fieldPlan'):
        source = extra['fieldPlan']
        add(source['plan'], '계획도', url=source['url'])
    return images


def tables(gallery, editions, deps, groups, refs):
    lines = ['## 제작 원본과 대조 범위', '',
             '두 묶음의 r2는 같은 기준 도시를 사용했다. 갈현파크뷰 보완 모듈을 분리해 동쪽 묶음의 기존 공통 함수를 유지했다. '
             '원본은 보존한 사본에서 검증했고 아래 SHA-256은 앞 12자리다.', '',
             '| 판 | 기준 도시 | 제작 목록 | 도시 사본 | 대조한 입력 |', '| --- | --- | --- | --- | ---: |']
    for rev, item in deps.items():
        files = [item['parent'], editions[rev]['manifest'], editions[rev]['district']]
        links = [link(f['sha256'][:12], f['file']) for f in files]
        lines.append('| ' + ' | '.join([rev, *links, str(len(item['sources']))]) + ' |')
    lines.extend(['', '| 대상 | 현장 대조표 | 대장 층수 | 대장 높이 | 추정 지반 표고 | r2 장애물 | r2 자료 |',
                  '| --- | --- | ---: | ---: | ---: | ---: | ---: |'])
    records = {row['id']: row for row in editions['r2']['buildings']}
    for group in groups:
        links = [link('조사 기록', group['readme']['file'])]
        if group.get('supplement'):
            links.append(link('검사표', group['supplement']['file']))
        for key in group['ids']:
            row = records[key]
            extra = row['supportingEvidence']
            source = extra['gis']
            lines.append(f"| {row['label']} | {' · '.join(links)} | {source['floors']}층 | "
                         f"{source['height']}m | {source['groundM']}m | {len(extra['obstacles'])}개 | {len(refs[key])}건 |")
    lines.extend(['', '## r2 촬영 자료와 판독 기록', '',
                  '여러 방향에서 본 같은 촬영점은 구도별로 구분했다. 외부 자료의 해시는 당시 판독 기록에서 가져왔다. '
                  '사진을 다시 내려받지 않았으며 현장 조사표의 대기 상태와 실제 판정은 따로 집계한다.', ''])
    for key, images in refs.items():
        row = records[key]
        lines.extend([f"<details><summary>{row['label']} · {len(images)}건</summary>", '', row['observation'], ''])
        for label, field in [('후면', 'rearEvidence'), ('옥상', 'roofPhoto')]:
            if row[field]:
                lines.extend([f'**{label}** {row[field]}', ''])
        lines.extend(['| 출처 | 촬영 | 게시 | SHA-256 앞 12자리 | 확인 범위 |', '| --- | --- | --- | --- | --- |'])
        for item in images:
            ref = link(item['kind'], item['url'])
            note = (item['observed'] or '조사 기록 참조').replace('|', '&#124;').replace('\n', ' ')
            lines.append(f"| {ref} | {item['capture'] or '미확인'} | {item['published'] or '—'} | "
                         f"{item['sha256'][:12]} | {note} |")
        lines.extend(['', '</details>', ''])
    return lines


def run(here, batch, title, labels, hashes, description):
    """Use the shared signed-render schema consumed by web/inspection-check.mjs."""
    gallery = common.Gallery(here, batch, labels, title, '')
    try:
        state = common.snapshot(gallery)
        latest = next(reversed(state)).name
        gallery = gallery._replace(field=f'[건물별 판정과 렌더](#{latest}-건물별-판정) · '
                                   '[두 묶음 제작 기록](../../../review-queue/20261216-nagil/field/README.md)')

        def supplement(data, active):
            editions = {**data['history'], data['revision']: data}
            require(hashes.keys() <= editions.keys(), 'r1과 r2 제작 목록이 필요합니다.')
            for edition in editions.values():
                for row in edition['buildings']:
                    row['resultKo'] = common.STATUS[row['result']]
            sources = dependencies(active, editions, hashes)
            groups, extra = candidates(active, editions)
            refs = {row['id']: references(row, extra.get(row['id'], {})) for row in editions['r2']['buildings']}
            pairs, sections = foothills['comparison'](active, editions)
            sections.extend(tables(active, editions, sources, groups, refs))
            require(state == common.snapshot(active), '검사 도중 판정 또는 렌더가 변경됐습니다. 다시 실행하세요.')
            return dict(sourceDependencies=sources, fieldGroups=groups,
                        r2References=refs, renderComparisons=pairs), sections

        common.main(gallery, supplement, description)
    except (KeyError, ValueError, OSError, TypeError, StopIteration, struct.error) as exc:
        raise SystemExit(str(exc))
