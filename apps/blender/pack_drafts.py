"""Local-only handoff of pending individual scenes. No city or deployment files."""
from pathlib import Path
from zipfile import ZipFile,ZIP_STORED,ZIP_DEFLATED
from tempfile import TemporaryDirectory
import argparse
import csv
import io
import json
import hashlib
import os

from draft_queue import ROOT,QUEUE,sha
from review_views import evidence,suggested
from review_status import rows,read

PBR=ROOT.parents[1]/'packages/assets/pbr'

def digest(stream):
    return hashlib.file_digest(stream,'sha256').hexdigest()

def select_pending(records,views,batches):
    active={r['batch'] for r in records}
    if not set(batches)<=active:
        raise ValueError('Unknown batch')
    included=[r for r in records if not batches or r['batch'] in batches]
    if not included or any(row['status']!='pending' for row in included):
        raise ValueError('Export only an unreleased draft set')
    ids={row['id'] for row in included}
    chosen=[v for v in views if v['id'] in ids]
    if ([r['id'] for r in included]!=[v['id'] for v in chosen] or
            len(ids)!=len(included) or any(v.get('status')!='pending' or v.get('publishedVersion') for v in chosen)):
        raise ValueError('Refresh the review catalog before packing')
    return included,chosen


def pack(batches=()):
    entries,info=select_pending(list(rows(verify=True)),read(QUEUE/'views.json'),batches)
    obstacles=read(QUEUE/'obstacles.json')
    if (obstacles['queueSha256']!=sha(QUEUE/'batches.json') or
        obstacles['citySha256']!=sha(PBR.parent/'Gwacheon.glb')):
        raise ValueError('Refresh the ground audit before packing')
    checked={x:obstacles[x] for x in ('source','citySha256','queueSha256','crs','origin','datumM','notes')}
    checked['buildings']={}
    data={}
    index=io.StringIO(newline='')
    writer=csv.writer(index)
    writer.writerow(['순번','지도 ID','과천시 주소','건물 표기','층수','대장 높이(m)','추정 지반 표고(m)','간판 판독','편집 사본','SHA-256','대조 자료','촬영 또는 공개 시점','대조 범위','추정·보류','상태'])
    city=read(ROOT.parents[1]/'packages/assets/map.json')['buildings']
    for i,row in enumerate(entries,1):
        src,doc=evidence(row)
        key=row['id']
        b=city[key]
        match=obstacles['buildings'][key]
        if (match['batch']!=row['batch'] or match['sourceSha256']!=sha(src) or
            any(ob['risks'] for ob in match['obstacles'])):
            raise ValueError('Unresolved or stale ground audit for '+key)
        checked['buildings'][key]=match
        source=row['folder']/'sources'/(row['source']+'.py')
        data[row['file']]=row['folder']/row['file']
        data['references/'+src.name]=src
        data['sources/'+source.name]=source
        writer.writerow([i,key,row['address'],doc.get('displayName') or b['name'],b['floors'],b['height'],b['groundM'],
            doc['sign'],row['file'],row['sha256'],doc['url'],doc['date'],doc['view'],doc['limits'],'검수 대기'])
    for p in PBR.iterdir():
        if p.is_file() and not p.name.startswith('.'):data['pbr/'+p.name]=p
    data['pbr.sha256']=PBR.parent/'pbr.sha256'
    data['font-OFL.txt']=ROOT/'fonts/OFL.txt'
    data['references/font-source.json']=ROOT/'fonts/source.json'
    if not batches:
        for filename in ('layers-identification.json','rear-views.json'):
            data['references/'+filename]=ROOT.parents[1]/'packages/gis'/filename
        data['obstacles.json']=QUEUE/'obstacles.json'
    for i,(v,row) in enumerate(zip(info,entries),1):
        v['order']=i
        if (v['id']!=row['id'] or v['sha256']!=row['sha256'] or
                v['districtSHA256']!=row['districtSHA256'] or
                v['cameras']!=json.loads(json.dumps(suggested(row)))):
            raise ValueError('Review catalog is not current')
        v['file']=row['file']
        v['source']='sources/'+Path(v['source']).name
        v['evidence']='references/'+Path(v['evidence']).name
    content={'목록.csv':index.getvalue().encode('utf-8-sig'),
             'views.json':(json.dumps(info,ensure_ascii=False,indent=2)+'\n').encode(),
             '읽어주세요.txt':('과천지식정보타운 개별 건물 제작 사본 · 검수 대기\n\n'
                '압축을 풀고 목록.csv에서 주소나 건물명을 찾아 해당 B_번호.blend를 여세요.\n'
                '1단위는 1m이며 각 파일은 개별 건물의 원점을 사용합니다. 동·북 좌표는 본체의 source_easting과 source_northing에 있습니다.\n'
                '도시 원점은 EPSG:5186 동쪽 198450m, 북쪽 534750m입니다. 추정 지반 표고와 건축물대장 높이는 다릅니다.\n'
                'views.json에 검토 시점과 확인할 부분이 있습니다. Ground 시점은 작업 폴더의 해당 묶음 district.blend에서 사용합니다.\n'
                'references/에 근거와 촬영 당시의 판독 범위를, sources/에 해당 건물 제작 코드를 두었습니다. 소스 실행에는 원래 모노레포가 필요합니다.\n'
                '간판은 당시 촬영 자료를 기준으로 했으며 영업 여부는 확인하지 않았습니다. 가려진 면과 세부 치수는 추정이 포함됩니다.\n'
                '검수 전 사본입니다. 공개판과 Unreal 프로젝트에 이관하기 전 실물 비교와 통합 검사가 남아 있습니다.\n'
                '표면 자료는 Poly Haven CC0입니다. 문자 형상은 Noto Sans KR에서 가져왔습니다.\n').encode()}
    if batches:
        content['obstacles.json']=(json.dumps(checked,ensure_ascii=False,indent=2)+'\n').encode()
    sums={k:sha(path) for k,path in data.items()}
    sums.update({k:hashlib.sha256(v).hexdigest() for k,v in content.items()})
    stamp=hashlib.sha256(json.dumps(sums,sort_keys=True).encode()).hexdigest()[:12]
    dest=QUEUE/f'Gwacheon-pending-{len(entries)}-{stamp}.zip'
    with TemporaryDirectory(dir=QUEUE) as stage:
        tmp=Path(stage)/dest.name
        if not dest.exists():
            with ZipFile(tmp,'x',ZIP_STORED) as z:
                for name,p in data.items():
                    z.write(p,name,compress_type=ZIP_STORED if name.endswith('.blend') else ZIP_DEFLATED)
                for name,v in content.items():z.writestr(name,v,compress_type=ZIP_DEFLATED)
        file=dest if dest.exists() else tmp
        with ZipFile(file) as z:
            if set(z.namelist())!=set(sums) or len(z.namelist())!=len(sums):raise ValueError('Missing or duplicate file')
            for key,value in sums.items():
                with z.open(key) as stream:
                    if digest(stream)!=value:raise ValueError(key)
        if file==tmp:os.replace(tmp,dest)
    print(dest, dest.stat().st_size, 'bytes',len(sums),'files',sha(dest))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--batch',action='append',default=[],help='Include one complete pending batch. Repeat for multiple batches.')
    pack(parser.parse_args().batch)
