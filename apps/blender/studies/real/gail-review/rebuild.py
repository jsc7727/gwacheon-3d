"""가일 입면 사본의 판정 기록을 재생성한다. --check는 읽기 전용이다."""
import argparse
import hashlib
import json
import math
import os
import re
import struct
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
BATCH = '20261216-gail'
STATUS = {'approved': '승인', 'held': '보류', 'pending': '판정 대기'}
LABELS = {
    'B_415': '가일1로 4', 'B_5662': '가일1로 8', 'B_3887': '가일1로 10 A동',
    'B_7650': '엘리시움', 'B_8311': '숲속하우스', 'B_416': '가일1로 18',
    'B_896': '빌라트해오름', 'B_7847': '가일로 14-30',
    'B_897': '송와미술관', 'B_3051': '갈현리미술관',
    'B_8804': '봄빌리지 B동', 'B_8805': '봄빌리지 A동',
}


class Gallery(NamedTuple):
    here: Path
    batch: str
    labels: dict
    title: str
    field: str

    @property
    def queue(self):
        return self.here.parents[2] / 'review-queue' / self.batch

    def proof(self, path, expected=None):
        with path.open('rb') as f:
            sha = hashlib.file_digest(f, 'sha256').hexdigest()
        require(expected is None or sha == expected, f'해시 불일치 {path}')
        return dict(file=os.path.relpath(path, self.here), sha256=sha)


GAIL = Gallery(HERE, BATCH, LABELS, '가일로·가일1로', '[도로 양쪽에서 비교한 사진·촬영점](field/README.md)')


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def camera(key, name, spec):
    anchor, eye, target, lens, light = spec
    require(anchor in (key, 'Ground') and 0 < lens < 300 and math.dist(eye, target) > .01, name)
    require(all(len(v) == 3 and all(map(math.isfinite, v)) for v in (eye, target, light)), name)
    return dict(name=name, anchor=anchor, eye=eye, target=target, lensMm=lens, light=light)


def dimensions(path):
    with path.open('rb') as image:
        signature, chunk, width, height = struct.unpack('>8s8sII', image.read(24))
        image.seek(-12, 2)
        require(signature == b'\x89PNG\r\n\x1a\n' and chunk == b'\0\0\0\rIHDR' and width and height
                and image.read() == b'\0\0\0\0IEND\xaeB\x60\x82', f'유효하지 않은 PNG {path}')
    return dict(width=width, height=height)


def building(folder, entry, source, doc, manifest, district, gallery=GAIL):
    proof = gallery.proof
    key = entry['id']
    require(entry['file'] == key + '.blend' and entry['status'] == 'pending', key)
    require(entry['source'] == source['module'] and entry['limits'] == doc['limits'], key)
    model = proof(folder / entry['file'], entry['sha256'])
    path = folder / 'decisions' / (key + '.json')
    decision = read(path) if path.exists() else {}
    if path.exists():
        require(decision['id'] == key and decision['result'] in ('approved', 'held') and decision['note'].strip(), path)
        require(decision['sha256'] == model['sha256'] and decision['districtSHA256'] == district['sha256']
                and decision['manifestSHA256'] == manifest['sha256'], f'{key} 판정과 사본 불일치')
        require(decision['result'] == 'held' or decision['renders'], f'{key} 승인 이미지 없음')

    directory = folder / 'renders' / key
    camera_path = directory / 'cameras.json'
    specs = read(camera_path) if camera_path.exists() else {}
    actual = {name: camera(key, name, spec) for name, spec in specs.items()}
    recommended = {}
    for i, v in enumerate(doc['reviewQueue']['views'], 1):
        name, *spec = v if len(v) == 6 else [f'{key}-{i}', *v]
        require(name not in recommended, f'{key} 중복 시점 {name}')
        recommended[name] = camera(key, name, spec)
    images = {str(p.relative_to(folder)): p for p in sorted(directory.glob('*.png'))}
    signed = decision.get('renders', {})
    require(signed.keys() <= images.keys(), f'{key} 판정 이미지 누락 또는 소속 불일치')
    renders, unsigned = [], []
    for ref, p in images.items():
        require(p.resolve().parent == directory.resolve(), ref)
        shot = actual.get(p.stem)
        item = dict(**proof(p, signed.get(ref)), name=p.stem, camera=shot)
        if ref in signed:
            require(shot and signed[ref] == item['sha256'], f'{key} 구도 또는 이미지 확인 필요 {p.name}')
            renders.append(dict(**item, **dimensions(p), usedAsRecommended=shot == recommended.get(p.stem)))
        else:
            unsigned.append(item)
    return dict(
        id=key, label=gallery.labels[key], name=entry['name'], address=entry['address'],
        individualFile=model['file'], individualSHA256=model['sha256'],
        sourceModule=source['code'], sourceEvidence=source['evidence'],
        scope=doc['scope'], visualScope=doc['view'], evidenceDate=doc['date'], primaryURL=doc['url'],
        otherViews=[dict(title=t, date=d, url=u) for t, d, u in doc['otherViews']],
        addressSource=doc.get('addressSource'), photos=doc.get('photos', []),
        supportingEvidence={k: v for k, v in doc.items() if k not in (
            'scope', 'view', 'date', 'url', 'otherViews', 'addressSource', 'photos', 'sign',
            'note', 'limits', 'reviewQueue', 'roofPhoto', 'rearEvidence')},
        sign=doc['sign'], observation=doc['note'], limits=doc['limits'], check=doc['reviewQueue']['check'],
        roofPhoto=doc.get('roofPhoto'), rearEvidence=doc.get('rearEvidence'),
        result=decision.get('result', 'pending'), reviewNote=decision.get('note'), recorded=decision.get('recorded'),
        decisionFile=os.path.relpath(path, gallery.here) if decision else None,
        reviewDecisionSHA256=proof(path)['sha256'] if decision else None,
        recommended=list(recommended.values()), cameras=actual,
        cameraFile=proof(camera_path) if camera_path.exists() else None,
        renders=renders, unsignedRenders=unsigned,
    )


def revision(folder, gallery=GAIL):
    proof = gallery.proof
    manifest = proof(folder / 'queue.json')
    q = read(folder / 'queue.json')
    keys = [e['id'] for e in q['entries']]
    require(q['batch'] == gallery.batch and len(keys) == len(gallery.labels) and set(keys) == set(gallery.labels), folder)
    require({p.stem for p in (folder / 'decisions').glob('*.json')} <= set(keys), '알 수 없는 판정')
    district = proof(folder / 'district.blend', q['districtSHA256'])
    sources, records = [], {}
    for mod, stem, ids in q['recipe']['sources']:
        code, doc = mod + '.py', stem + '-review.json'
        require(all(Path(n).name == n for n in (code, doc)), mod)
        src = folder / 'sources'
        item = dict(module=mod, ids=ids, code=proof(src / code, q['inputs']['apps/blender/' + code]),
                    evidence=proof(src / doc, q['inputs']['packages/gis/' + doc]))
        sources.append(item)
        data = read(src / doc)
        require(set(ids) == data.keys() and not records.keys() & data.keys(), doc)
        for key in ids:
            records[key] = (item, data[key])
    require(list(records) == keys, f'{folder} 소스와 제작 순서 불일치')
    rows = [building(folder, e, *records[e['id']], manifest, district, gallery) for e in q['entries']]
    counts = {s: sum(r['result'] == s for r in rows) for s in STATUS}
    counts.update(buildings=len(rows), renders=sum(len(r['renders']) for r in rows),
                  approvedRenders=sum(len(r['renders']) for r in rows if r['result'] == 'approved'),
                  unsignedRenders=sum(len(r['unsignedRenders']) for r in rows))
    return dict(revision=folder.name, manifest=manifest, district=district,
                sources=sources, counts=counts, buildings=rows)


def snapshot(gallery=GAIL):
    # Ignore unfinished draft folders. Detect decisions or renders arriving
    # mid-read so the output cannot combine two review states.
    folders = sorted((p.parent for p in gallery.queue.glob('r*/queue.json') if re.fullmatch(r'r[1-9]\d*', p.parent.name)),
                     key=lambda p: int(p.name[1:]))
    require(folders and folders[0].name == 'r1', 'r1 제작 목록 누락')
    return {folder: {p: p.stat().st_mtime_ns for pattern in
                     ('queue.json', 'decisions/*.json', 'renders/*/*.png', 'renders/*/cameras.json')
                     for p in folder.glob(pattern)} for folder in folders}


def inspect(require_all=False, gallery=GAIL):
    state = snapshot(gallery)
    history = {p.name: revision(p, gallery) for p in state}
    require(state == snapshot(gallery), '검사 중 검수 기록이 바뀌었습니다. 다시 실행하세요.')
    latest = history.pop(next(reversed(history)))
    if require_all:
        pending = [r['id'] for r in latest['buildings'] if r['result'] == 'pending']
        require(not pending, '판정 대기 중인 건물 ' + ', '.join(pending))
    return dict(batch=gallery.batch, **latest, history=history, hashAlgorithm='SHA-256',
                cameraUnits='eye와 target은 anchor 기준 m, lensMm은 mm, light는 방향 벡터다.')


def link(label, url):
    return f'[{label}]({url.replace("(", "%28").replace(")", "%29")})'


def markdown(data, gallery=GAIL, sections=()):
    rev, count = data['revision'], data['counts']
    lines = [f'# {gallery.title} 입면 검수 · {gallery.batch} / {rev}', '',
             f'**전체 {count["buildings"]}동 · 승인 {count["approved"]}동 · 보류 {count["held"]}동 · 판정 대기 {count["pending"]}동 · 승인 렌더 {count["approvedRenders"]}장**', '',
             f'{rev} 판정만 집계했다. 이전 사본의 판정은 이월하지 않는다. 승인 범위는 판정문을 따르며 공개 지도 반영 여부는 별도로 확인한다.', '',
             gallery.field + ' · [전체 근거와 SHA-256](inspections.json) · [재생성 도구](rebuild.py)', '',
             '## 사본별 제작 근거', '', '링크의 해시는 SHA-256 앞 12자리다. 외부 사진은 제작 시점의 근거 링크만 남겼다.', '']
    for record in [*data['history'].values(), data]:
        c = record['counts']
        lines.extend([f'### {record["revision"]} · 승인 {c["approved"]}동 · 보류 {c["held"]}동 · 대기 {c["pending"]}동', '',
                      link('제작 목록', record['manifest']['file']) + ' · ' + link('도시 사본', record['district']['file']), '',
                      '| 건물 | 제작 모듈 | 판독 근거 |', '| --- | --- | --- |'])
        for source in record['sources']:
            cells = [' · '.join(gallery.labels[k] for k in source['ids'])]
            for entry in (source['code'], source['evidence']):
                cells.append(link(Path(entry['file']).name + ' ' + entry['sha256'][:12], entry['file']))
            lines.append('| ' + ' | '.join(cells) + ' |')
        lines.append('')
    lines.extend(sections)
    lines.extend([f'## {rev} 건물별 판정', '',
                  '판정문에 경로와 SHA-256이 기록된 이미지만 아래에 표시한다. 권장 구도와 실제 카메라 설정, 판정에 포함되지 않은 렌더는 근거표에서 구분한다.', '',
                  '| 대상 | 판정 | 권장 구도 | 판정 렌더 | 판정 외 렌더 |', '| --- | --- | ---: | ---: | ---: |'])
    for r in data['buildings']:
        status = STATUS[r['result']]
        if r['decisionFile']:
            status = link(status, r['decisionFile'])
        lines.append(f'| {r["label"]} | {status} | {len(r["recommended"])} | {len(r["renders"])} | {len(r["unsignedRenders"])} |')
    for r in data['buildings']:
        lines.extend(['', f'### {r["label"]} · {STATUS[r["result"]]}', ''])
        info = [r['address'], link(r['id'] + ' 사본', r['individualFile']), link('근거', r['sourceEvidence']['file'])]
        if r['cameraFile']:
            info.append(link('카메라', r['cameraFile']['file']))
        if r['decisionFile']:
            info.append(link('판정 ' + r['reviewDecisionSHA256'][:12], r['decisionFile']))
        lines.extend([' · '.join(info), ''])
        if r['reviewNote']:
            lines.extend(['> ' + r['reviewNote'].replace('\n', '\n> '), ''])
        lines.extend([r['visualScope'] + ' · ' + r['evidenceDate'], ''])
        if r['sign']:
            lines.extend(['판독 표기 · ' + r['sign'], ''])
        lines.extend([r['limits'], ''])
        urls = {r['primaryURL']: '대표 자료'}
        if r['addressSource']:
            urls.setdefault(r['addressSource'], '주소 자료')
        for v in r['otherViews']:
            urls.setdefault(v['url'], v['title'])
        for photo in r['photos']:
            urls.setdefault(photo['url'], '공개 사진 출처')
        lines.extend([' · '.join(link(label, u) for u, label in urls.items()), ''])
        for i in range(0, len(r['renders']), 3):
            row = r['renders'][i:i+3]
            lines.extend(['| ' + ' | '.join(link(x['name'], x['file']) for x in row) + ' |',
                          '| --- ' * len(row) + '|',
                          '| ' + ' | '.join('!' + link(x['name'], x['file']) for x in row) + ' |', ''])
    return '\n'.join(lines).rstrip() + '\n'


def main(gallery=GAIL, supplement=None, description=__doc__):
    args = argparse.ArgumentParser(description=description)
    mode = args.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help='두 결과물이 현 검수 기록과 일치하는지 확인')
    mode.add_argument('--dry-run', action='store_true', help='결과물 저장 없이 입력과 집계를 확인')
    args.add_argument('--require-all', action='store_true', help='최신 사본의 모든 동에 승인 또는 보류 판정 요구')
    args.add_argument('--output', type=Path, default=gallery.here, help='임시 출력 폴더. 문서 링크는 원래 위치 기준')
    opts = args.parse_args()
    data = inspect(opts.require_all, gallery)
    sections = []
    if supplement:
        additions, sections = supplement(data, gallery)
        require(not data.keys() & additions.keys(), '공통 판정 기록에 중복 항목이 있습니다.')
        data.update(additions)
    outputs = {'README.md': markdown(data, gallery, sections), 'inspections.json': json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n'}
    if opts.dry_run:
        print(data['revision'], data['counts'])
        return
    if not opts.check:
        opts.output.mkdir(parents=True, exist_ok=True)
    for name, text in outputs.items():
        p = opts.output / name
        if opts.check:
            require(p.read_bytes() == text.encode(), f'{name} 재생성 필요')
        else:
            p.write_bytes(text.encode())
    print(data['revision'], data['counts'])


if __name__ == '__main__':
    try:
        main()
    except (KeyError, ValueError, OSError, TypeError, struct.error) as exc:
        raise SystemExit(str(exc))
