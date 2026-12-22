"""Read the isolated Blender review queue and record one inspected copy at a time.

This CLI never starts Blender, exports a model or changes the editable city.
"""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import re
from draft_queue import ROOT, QUEUE, GIS, batches, sha

def require(ok,message):
    if not ok:raise ValueError(message)

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def current(name,spec,verify=False):
    # A failed/interrupted run may leave a district file but no final manifest.
    revisions=[p for p in (QUEUE/name).glob('r*/queue.json') if re.fullmatch('r[1-9][0-9]*',p.parent.name)]
    require(revisions, f'{name} 제작 대기')
    manifest=max(revisions,key=lambda p:int(p.parent.name[1:]))
    doc=read(manifest)
    folder=manifest.parent
    require(doc['batch']==name and doc.get('recipe')==spec,f'{name} 제작 목록 변경')
    keys=[k for _,_,ids in spec['sources'] for k in ids]
    require(keys==[r['id'] for r in doc['entries']],f'{name} 대상 변경')
    require(len(set(keys))==len(keys),f'{name} ID 중복')
    if verify:
        for path,digest in doc['inputs'].items():
            src=ROOT.parents[1]/path
            # The old generator imported bank_growth on every draft but
            # called it only for bankGrowth batches. Check its archived file
            # for all drafts and the running code only where it is used.
            used=path!='apps/blender/bank_growth.py' or spec['bankGrowth']
            if path=='apps/blender/Gwacheon-Real.blend' and sha(src)!=digest:
                # A reviewed import can legitimately advance the city master.
                # Keep requiring the exact prior parent in the local archive.
                parent=QUEUE/'baselines'/digest/'Gwacheon-Real.blend'
                require(parent.is_file() and sha(parent)==digest,'제작 기준 원본 누락')
            elif used:
                require(sha(src)==digest,f'제작 입력 변경 {path}')
            if (src.parent==ROOT and src.suffix=='.py') or src.parent==GIS or src.suffix=='.ttf':
                require(sha(folder/'sources'/src.name)==digest,f'사본 불일치 {path}')
        require(sha(folder/'district.blend')==doc['districtSHA256'],f'{name} 도시 사본 변경')
    for item in doc['entries']:
        key=item['id']
        require(item['file']==key+'.blend' and item['status']=='pending',key+' 제작 기록 오류')
        file=folder/item['file']
        if verify:require(sha(file)==item['sha256'],key+' 개별 사본 변경')
        path=folder/'decisions'/(key+'.json')
        status='pending'
        if path.exists():
            result=read(path)
            status=result['result']
            require(result['id']==key and status in ('approved','held') and result['note'].strip(),key+' 검수 기록 오류')
            require(result['sha256']==item['sha256'] and result['districtSHA256']==doc['districtSHA256']
                    and result['manifestSHA256']==sha(manifest),key+' 검수 대상 변경')
            require(status=='held' or result['renders'],key+' 검수 렌더 누락')
            if verify:
                for image,digest in result['renders'].items():
                    require((folder/image).resolve().is_relative_to((folder/'renders'/key).resolve()),key+' 렌더 경로 불일치')
                    require(sha(folder/image)==digest,key+' 검수 렌더 변경')
        yield {**item,'status':status,'folder':folder,'batch':name,'districtSHA256':doc['districtSHA256']}

def rows(verify=False):
    for name,spec in batches().items():
        yield from current(name,spec,verify)

def inspect_first(key,entries):
    first=next((entry for entry in entries if entry['status']=='pending'),None)
    require(first is not None and first['id']==key,'현재 대기 순번부터 검수해야 합니다.')
    return first

def record(key,result,note,renders):
    entry=inspect_first(key,rows(verify=True))
    require(note and note.strip(),'검수 결과와 확인 범위를 남겨 주세요.')
    folder=entry['folder']
    images={}
    for image in renders:
        image=image.resolve()
        require(image.is_relative_to((folder/'renders'/key).resolve()) and image.is_file()
                and image.suffix.lower()=='.png',f'{key} 전용 검수 폴더의 PNG를 사용하세요.')
        images[str(image.relative_to(folder.resolve()))]=sha(image)
    require(result=='held' or images,'승인 기록에는 해당 버전의 실물 대조 렌더가 필요합니다.')
    data=dict(id=key,result=result,note=note,sha256=entry['sha256'],districtSHA256=entry['districtSHA256'],
              manifestSHA256=sha(folder/'queue.json'),renders=images,recorded=datetime.now(timezone.utc).isoformat())
    dest=folder/'decisions'
    dest.mkdir(exist_ok=True)
    with (dest/(key+'.json')).open('x',encoding='utf-8') as out:
        json.dump(data,out,indent=2,ensure_ascii=False)
        out.write('\n')

def approved_source(batch,keys):
    """Return the approved source only for matching, still-current IDs."""
    if batch=='20261216-gail-cafe':
        from material_recheck import approved_source as approved_material
        return approved_material(keys)
    spec=batches()[batch]
    approved={r['id']:r for r in current(batch,spec,True) if r['status']=='approved'}
    require(keys and keys<=approved.keys(),'미검수 또는 다른 묶음의 건물 포함')
    return approved[next(iter(keys))]['folder']/'district.blend'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true',help='Check files and hashes, without rendering')
    actions=parser.add_mutually_exclusive_group()
    actions.add_argument('--next',action='store_true')
    actions.add_argument('--record',metavar='B_ID')
    actions.add_argument('--render-next',action='store_true',help='Render only the first pending building for later inspection')
    parser.add_argument('--result',choices=['approved','held'])
    parser.add_argument('--note')
    parser.add_argument('--renders',nargs='+',type=Path,default=[])
    args=parser.parse_args()
    if args.record:
        if not args.result:parser.error('--result required')
        record(args.record,args.result,args.note,args.renders)
        return
    if args.render_next:
        from review_views import render_next
        item=next((row for row in rows(True) if row['status']=='pending'),None)
        if item:render_next(item)
        return
    for n,item in enumerate(rows(args.check),start=1):
        if args.next and item['status']!='pending':continue
        print(n,item['id'],item['status'],item['address'],item['name'],item['folder']/item['file'])
        if args.next:
            print(item['limits'])
            return

if __name__=='__main__':main()
