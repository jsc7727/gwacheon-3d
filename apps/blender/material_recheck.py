"""One independent B_8805 review. create builds only a draft, record never promotes it."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from draft_queue import ROOT, GIS, QUEUE, sha, batches
from review_status import current, require

TAG = '20261216-gail-cafe'
PARENT = '20261216-gail'
KEY = 'B_8805'
BASE = QUEUE/PARENT
OLD = BASE/'r3'
TRIAL = BASE/'refinements/trial-cafe-01'
PATCH = BASE/'refinements'/KEY
BASELINE = BASE/'rechecks/baseline'
FOLDER = BASE/'rechecks/r4'
RECIPE = dict(sources=[['spring_village','spring-village',[KEY]]], keep=[], bankGrowth=False)
CODE = 'spring_village.py'
DOC = 'spring-village-review.json'
MASTER = 'Gwacheon-Real.blend'
RENDERS = Path('renders')/KEY
DECISION = Path('decisions')/(KEY+'.json')
FIELD = ROOT/'studies/real/gail-review/field/spring-evidence.json'
PINS = {
    TRIAL/'trial.json':'ba1d5a0ddb3d47f54928c6fc5b1bd7ba45307939d3f24c47d4414f64a0096637',
    TRIAL/'checks.json':'e101840609baeedb9f3cbde5b1e495ae778be6026b3d0ca0dd5526bf3c78ed6e',
    OLD/RENDERS/'cameras.json':'3662318708becce556eff3f5550e928c48449f1b8b8d4119f81b1be34694e946',
    FIELD:'dcc4146b826236795af932ef00ccfb9c21fc6930508bb094a52ed1b746581b0b',
}


def read(path):
    def unique(pairs):
        result = dict(pairs)
        require(len(result)==len(pairs),'중복 키 '+str(path))
        return result
    require(not path.is_symlink(), '참조 파일 경로 변경 '+str(path))
    return json.loads(path.read_text(encoding='utf8'),object_pairs_hook=unique)


def write(path, data):
    with path.open('x', encoding='utf8') as out:
        json.dump(data, out, ensure_ascii=False, indent=2)
        out.write('\n')


def evidence():
    trial = read(TRIAL/'trial.json')
    require(all(sha(p)==d for p,d in PINS.items()),'촬영 근거 또는 시험 기록 변경')
    require(trial['approved'] is False and trial['status']=='trial-only' and trial['ids']==[KEY]
            and sha(OLD/'queue.json')==trial['priorManifest']
            and sha(OLD/DECISION)==trial['priorDecisionSHA256']
            and sha(TRIAL/'copies/queue.json')==trial['manifest'], '이전 재질 시험 이력 변경')
    for name in (CODE,DOC):
        require(sha(PATCH/name)==trial['inputs'][KEY+'/'+name], '보완 원본 변경 '+name)
    for name,digest in read(TRIAL/'checks.json')['sha256'].items():
        require(sha(TRIAL/name)==digest, '시험 사본 변경 '+name)
    field = read(FIELD)['records'][KEY]
    old = read(OLD/'sources'/DOC)
    docs = read(PATCH/DOC)
    row = docs[KEY]
    require(docs.keys()==old.keys()=={KEY,'B_8804'} and docs['B_8804']==old['B_8804']
            and all(row[k]==v for k,v in old[KEY].items() if k not in ('note','limits'))
            and row['additionalStreetViews']==field['views']
            and all(photo.items()<=ref.items() for photo,ref in zip(row['photos'],field['photos'],strict=True)),
            '기존 촬영 자료 또는 옆 동 기록 변경')
    views = read(OLD/RENDERS/'cameras.json')
    close = read(TRIAL/RENDERS/'cameras.json')
    views.update({k:close[k] for k in ('leaves','tiles')})
    row['note'] = row['note'].replace('조절한 재질 시험 사본이다.', '조절했다.')
    row['reviewQueue']['views'] = [[name,*view] for name,view in views.items()]
    return {KEY:row}, views


def history(live):
    require(FOLDER.resolve()==BASE.resolve()/'rechecks/r4' and not BASELINE.is_symlink(),
            '전용 재검 폴더 경로 변경')
    prior = list(current(PARENT,batches()[PARENT],True))
    require(len(prior)==12 and all(x['folder']==OLD and x['status']=='approved' for x in prior),
            '가일로 r3 승인 상태 변경')
    baseline = read(BASELINE/'sha256.json')
    for name,digest in baseline.items():
        path = BASELINE/name
        require(path.resolve()==BASELINE.resolve()/name and path.resolve().is_relative_to(BASELINE.resolve())
                and sha(path)==digest, '보존 기준 변경 '+name)
    for name in (MASTER,'Gwacheon.blend','Gwacheon.glb','map.json','daylight.json','walk.json','walk-grid.bin','stops.json'):
        src = (ROOT if name.endswith('.blend') else GIS.parent/'assets')/name
        require(name in baseline and (not live or sha(src)==baseline[name]), '기준 지도 변경 '+name)
    tools = [ROOT/name for name in ('material_recheck.py','draft_queue.py','blender.mjs','review_views.py',
             'render_angles.py','street_render.py','studies/real/lanes-review/rebuild.py')]
    tools.append(GIS/'test_spring_materials.py')
    return dict(tag=TAG, parent=PARENT, revision='r4', id=KEY, priorManifest=sha(OLD/'queue.json'),
                decisions={x['id']:sha(OLD/'decisions'/(x['id']+'.json')) for x in prior},
                trialSHA256=sha(TRIAL/'trial.json'), fieldSHA256=sha(FIELD),
                baselineSHA256=sha(BASELINE/'sha256.json'), masterSHA256=baseline[MASTER],
                tools={str(p.relative_to(ROOT.parents[1])):sha(p) for p in tools})


def generate(work, docs):
    # Temporary project with the unmodified generator and only one assignment.
    from stage_reviewed import copy_verified
    tools, gis = work/'apps/blender', work/'packages/gis'
    scope = tools/'review-queue'/PARENT
    scope.mkdir(parents=True)
    gis.mkdir(parents=True)
    for src in [*ROOT.glob('*.py'),ROOT/MASTER,ROOT/'Gwacheon.blend',ROOT/'blender.mjs']:
        copy_verified(PATCH/CODE if src.name==CODE else src,tools/src.name)
    for src in [*GIS.glob('*.json'),*GIS.glob('*.py')]:
        if src.name!=DOC:
            copy_verified(src,gis/src.name)
    write(gis/DOC,docs)
    for src in (GIS/'generated',GIS/'source',GIS.parent/'assets/pbr'):
        shutil.copytree(src,work/src.relative_to(ROOT.parents[1]))
    copy_verified(BASE/'GwacheonSigns.ttf',scope/'GwacheonSigns.ttf')
    write(scope.parent/'batches.json',{PARENT:RECIPE})
    subprocess.run(['node','blender.mjs','drafts',PARENT,'r4'],cwd=tools,check=True,
                   env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    return scope/'r4'


def materials(folder):
    candidate = folder/(KEY+'.blend')
    proc = subprocess.run([GIS/'.venv/bin/python','-B',GIS/'test_spring_materials.py','--candidate',candidate],
                          cwd=GIS,check=True,stdout=subprocess.PIPE,text=True)
    report = json.loads(proc.stdout)
    require(report['id']==KEY and report['candidateProvenance']=='queue-and-sources'
            and report['candidateSHA256']==sha(candidate)
            and report['trialSHA256']==sha(TRIAL/'copies'/candidate.name)
            and report['referenceSHA256']==sha(OLD/candidate.name), '재질 검사 대상 불일치')
    del report['candidate']  # creation workspace is temporary
    return report


def inspect(folder, live):
    docs, views = evidence()
    data = history(live)
    manifest = read(folder/'queue.json')
    entry, = manifest['entries']
    require(manifest['recipe']==RECIPE and manifest['batch']==PARENT and entry['id']==KEY
            and entry['status']=='pending' and entry['file']==KEY+'.blend' and entry['source']=='spring_village'
            and read(folder/'sources'/DOC)==docs, '정식 재검 대상 변경')
    require(manifest['inputs'].keys()==read(TRIAL/'copies/queue.json')['inputs'].keys(), '제작 도구 목록 변경')
    for name,digest in manifest['inputs'].items():
        p = ROOT.parents[1]/name
        source = folder/'sources'/p.name
        if p.parent in (ROOT,GIS) and p.suffix in ('.py','.json') or p.suffix=='.ttf':
            require(sha(source)==digest, '보존 소스 변경 '+name)
        actual = {ROOT/CODE:PATCH/CODE,GIS/DOC:source,ROOT/MASTER:BASELINE/MASTER}.get(p,p)
        require(sha(actual)==digest, '제작 입력 변경 '+name)
    previous = read(OLD/DECISION)
    trial = read(TRIAL/'copies/queue.json')
    for name,digest,old_sha,trial_sha in (
            (entry['file'],entry['sha256'],previous['sha256'],trial['entries'][0]['sha256']),
            ('district.blend',manifest['districtSHA256'],previous['districtSHA256'],trial['districtSHA256'])):
        target = folder/name
        require(not target.is_symlink() and sha(target)==digest and
                digest not in (old_sha,trial_sha), '별도 제작 사본 필요 '+name)
    data.update(manifestSHA256=sha(folder/'queue.json'), districtSHA256=manifest['districtSHA256'],
                sha256=entry['sha256'], views=views, materials=materials(folder))
    return data


def create():
    require(not FOLDER.exists(), 'r4 이미 존재')
    docs,_ = evidence()
    before = history(True)
    with TemporaryDirectory(dir=FOLDER.parent) as temp:
        built = generate(Path(temp),docs)
        data = inspect(built,True)
        require(all(data[k]==v for k,v in before.items()), '제작 중 기준 변경')
        write(built/'recheck.json',data)
        require(not FOLDER.exists(), 'r4 이미 존재')
        built.rename(FOLDER)
    return 'pending'


def decision(data,result,note,paths):
    require(result in ('approved','held') and note.strip(), '검수 결과 및 근거 필요')
    out = FOLDER/RENDERS
    require(not out.is_symlink() and out.resolve()==FOLDER.resolve()/RENDERS, '다른 재검 폴더')
    old = set(read(OLD/DECISION)['renders'].values()) | set(read(TRIAL/'checks.json')['sha256'].values())
    images = {}
    for image in paths:
        require(not image.is_symlink() and image.resolve().parent==out.resolve()
                and image.suffix=='.png' and image.stem in data['views'], '재검 구도 불일치')
        with image.open('rb') as stream:
            require(stream.read(8)==b'\x89PNG\r\n\x1a\n','PNG 렌더 필요')
        digest = sha(image)
        require(digest not in old and digest not in images.values(), '이전 또는 중복 렌더 '+image.name)
        images[str(RENDERS/image.name)] = digest
    require(result=='held' or len(images)==len(data['views']), '승인에는 9개 구도 필요')
    camera = out/'cameras.json'
    if images:
        require(not camera.is_symlink() and read(camera)==data['views'], '재검 카메라 변경')
    return dict(id=KEY,result=result,note=note,sha256=data['sha256'],districtSHA256=data['districtSHA256'],
                manifestSHA256=data['manifestSHA256'],recheckSHA256=sha(FOLDER/'recheck.json'),
                cameraSHA256=sha(camera) if images else None,renders=images)


def checked(live):
    data = inspect(FOLDER,live)
    require(data==read(FOLDER/'recheck.json'), '재검 이력 또는 기준 변경')
    return data


def record(result,note,renders):
    data = checked(True)
    paths = [p for arg in renders for p in (sorted(arg.glob('*.png')) if arg.is_dir() else [arg])]
    doc = decision(data,result,note,paths)
    doc['recorded'] = datetime.now(timezone.utc).isoformat()
    dest = FOLDER/DECISION
    dest.parent.mkdir(exist_ok=True)
    require(not dest.parent.is_symlink(), '검수 폴더 변경')
    write(dest,doc)
    return result


def check(live=False):
    data = checked(live)
    dest = FOLDER/DECISION
    if not dest.exists():
        return 'pending'
    require(dest.resolve()==FOLDER.resolve()/DECISION, '검수 기록 경로 변경')
    doc = read(dest)
    datetime.fromisoformat(doc.pop('recorded'))
    expected = decision(data,doc['result'],doc['note'],[FOLDER/p for p in doc['renders']])
    require(expected==doc,'검수 근거 변경')
    return doc['result']


def approved_source(keys):
    require(set(keys)=={KEY} and len(keys)==1, '재검 이관은 B_8805 단독 지정')
    require(check(True)=='approved','미승인 재검')
    return FOLDER/'district.blend'


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest='command',required=True)
    commands.add_parser('create')
    commands.add_parser('check')
    rec = commands.add_parser('record')
    rec.add_argument('--result',required=True,choices=['approved','held'])
    rec.add_argument('--note',required=True)
    rec.add_argument('--renders',nargs='+',type=Path,default=[])
    args = cli.parse_args()
    print(FOLDER, record(args.result,args.note,args.renders) if args.command=='record'
          else create() if args.command=='create' else check())
