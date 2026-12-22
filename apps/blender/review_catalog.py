"""Index the current, hash-checked drafts and their evidence without opening Blender."""
from pathlib import Path
import json
from review_status import rows, read, QUEUE, sha
from review_views import suggested, evidence

TITLES={
 '20261216-nagil-east':'과천대로6나길 151·152·154·156·169·171',
 '20261216-nagil':'가일로 10-1·12와 과천대로6나길 78-7~162',
 '20261216-avenue':'이노스피어·과천대로·가일로의 상가와 주택',
 '20261216-north':'과천대로12나길·12다길의 주택과 상가',
 '20261216-foothills':'가일로와 가일1로의 근린시설·주택',
 '20261216-gail':'가일로·가일1로의 주택과 미술관',
 '20261216-lanes':'6마길·6나길·가일로·6라길의 주택과 상가',
 '20261216-south':'남측 상가와 펄어비스 광장',
 '20261216-next':'업무시설과 근린 상가',
 '20261216-street':'삼현로·가일로·찬우물로와 과천대로',
 '20261216-neighbourhood':'6라길·7바길·7다길과 인근 상가',
 '20261216-offices':'업무시설 저층부와 보행 진입부',
 '20261216-local':'6나길·6라길·7다길·7마길·가일로'
}
EXTRA_CHECKS={
 'B_11211':'기존 PEARL ABYSS 간판 폭과 돌출 두께, 광장 출입문, 사선 유리와 기둥',
 'B_11671':'단차와 베이지색 띠, 1층 어닝, 테라스와 항공 설비 간격',
 'B_11831':'입면·테라스 레벨과 계단, 옥상 구역의 수평 위치',
 'B_13131':'CU 코너와 외부 실외기, 옥상 패널 및 난간',
 'B_12235':'남북 방향 용마루, 경사면 돌출부와 과천검도관 간판',
 'B_13072':'벽돌 띠, 경사로부터 각 상가까지의 높이 차이',
 'B_12211':'모서리 유리 분할과 상층 프레임, 뒤편 차양 및 통로와 보행 장애물',
 'B_13671':'기둥 하단과 동쪽으로 꺾인 유리',
 'B_12456':'카페 좌석 주변 보행과 데크, 우측 실외기와 개폐창',
 'B_12551':'서측 아홉 칸, 남측 다섯 열, 옥상 여섯 구역 및 북측 PASCUCCI 위치',
 'B_13171':'동남 모서리 P 표지와 층별 루버, 상가 정면과 좌측 차량 진입로',
 'B_13454':'GF 및 주차 표지의 열 위치, 상층 금속 프레임',
 'B_12151':'동쪽 캐노피와 회전문, 북면 주차로와 남면 저층 유리',
 'B_12732':'세 부분의 상단과 가로 프레임, 서쪽 벽선과 유리문',
 'B_12872':'176 표지와 간판, 필로티 앞 볼라드와 맞배지붕',
 'B_14196':'상부 테라스, 간판 조명과 녹색 차양, 출입구 앞 데크',
}

def published_versions():
    """Match a publication to the exact reviewed assets and decisions."""
    published={}
    for f in sorted((QUEUE.parent/'studies/real').glob('*/verification.json')):
        info=read(f)
        batch=info.get('blender',{})
        if not all(k in batch for k in ('batch','revision','manifestSHA256','buildings')):continue
        for b in batch['buildings']:
            key=(batch['batch'],batch['revision'],batch['manifestSHA256'],b['id'],
                 b['individualSHA256'],b['reviewDecisionSHA256'])
            published[key]=max(info['version'],published.get(key,0))
    return published


def build():
    entries=list(rows(verify=True))
    cameras=[]
    published=published_versions()
    lines=['# 과천지식정보타운 건물별 검수 목록','',
           '각 링크는 미터 단위의 편집용 Blender 사본을 연다. 도시 사본은 해당 묶음의 주변 관계를 살필 때만 사용한다. 검수 전 사본은 공용 원본과 공개 지도에 반영되지 않는다.','',
           '장소와 상호는 관찰 당시의 표기다. 대장 높이는 기단의 추정 지반 표고와 구분하며, 확인된 면과 가려진 면은 각 근거 파일에서 확인할 수 있다.','',
           '[시점과 개별 확인 사항](views.json) · [지도 자료와 제작 절차](../../../AGENTS.md) · [후면 촬영점 대조](../../../packages/gis/rear-views.json) · [높이 보류 목록](../../../packages/gis/height-remaining.json)','']
    previous=None
    for n,row in enumerate(entries,1):
        folder=row['folder'].relative_to(QUEUE)
        key=row['id']
        if previous!=folder:
            previous=folder
            lines.extend([f"## {TITLES.get(row['batch'],row['batch'])}",'',
                          f"[주변 도시 사본]({folder}/district.blend) · [입력과 출력 해시]({folder}/queue.json)",'',
                          '| 순번 | 편집 사본 | 주소 | 확인할 부분 | 비교 자료 | 상태 |',
                          '| ---: | --- | --- | --- | --- | --- |'])
        proof,doc=evidence(row)
        state={'pending':'대기','held':'보류','approved':'검수 통과'}[row['status']]
        decision=folder/'decisions'/(key+'.json')
        release=None
        previews=[]
        if row['status']!='pending':
            result=read(QUEUE/decision)
            state=f'[{state}]({decision})'
            if row['status']=='approved':
                release=published.get((row['batch'],folder.name,result['manifestSHA256'],key,
                                       row['sha256'],sha(QUEUE/decision)))
                state+=f' · v{release} 반영' if release else ' · 통합 전'
            previews=[str(folder/name) for name in result['renders']]
        views=suggested(row)
        checks=doc.get('reviewQueue',{}).get('check') or [EXTRA_CHECKS.get(key,doc['view'])]
        if isinstance(checks,str):checks=[checks]
        link=f"[{key}]({folder}/{key}.blend)"
        note=doc['view'].replace('|','·').replace('\n',' ')
        if len(note)>72:note=note[:71]+'…'
        links=f"[근거]({proof.relative_to(QUEUE)}) · [원문]({doc['url']})"
        if previews:
            links+=' · '+' '.join(f'[{i}]({v})' for i,v in enumerate(previews,1))
        lines.append(f"| {n} | {link} | {row['address']} | {note} | {links} | {state} |")
        cameras.append(dict(order=n,id=key,status=row['status'],publishedVersion=release,renders=previews,batch=row['batch'],revision=folder.name,
            file=str(folder/row['file']),sha256=row['sha256'],districtSHA256=row['districtSHA256'],
            source=str(folder/'sources'/(row['source']+'.py')),evidence=str(proof.relative_to(QUEUE)),
            date=doc['date'],view=doc['view'],sign=doc['sign'],limits=doc['limits'],check=checks,cameras=views))
    total=sum(len(e['cameras']) for e in cameras)
    released=sum(bool(row['publishedVersion']) for row in cameras)
    approved=sum(row['status']=='approved' for row in cameras)
    waiting=sum(row['status']=='pending' for row in cameras)
    held=sum(row['status']=='held' for row in cameras)
    lines[2:2]=[f'개별 사본 {len(entries)}개 · 공개판 반영 {released}개 · 검수 통과 후 통합 전 {approved-released}개 · 대기 {waiting}개 · 보류 {held}개','',
                f'추천 구도는 {total}개다. 아래 비교 자료의 숫자를 누르면 실제 검수에 사용한 렌더가 열린다. 공개 이력은 사본과 판정 파일의 해시가 모두 일치하는 버전만 표시한다.','']
    lines.extend(['','## 나중에 한 동씩 확인하기','',
       '루트에서 `pnpm --filter @gc/blender queue --check`로 사본·근거 해시를 확인한다. `--next`는 대기 순번과 확인 한계를 보여준다. `--render-next`는 해당 동의 추천 구도만 별도 폴더에 렌더한다. 렌더만으로 승인되지 않는다.',
       '', '주변 장면은 각 사본 생성 당시 같은 묶음의 변경만 포함한다. 다른 묶음의 변경을 함께 볼 때는 승인한 부분을 별도 통합 사본으로 옮긴 뒤 다시 대조한다. 원점·표고와 후면, 옥상 및 보행면은 건물마다 별도로 확인한다.',''])
    (QUEUE/'README.md').write_text('\n'.join(lines))
    (QUEUE/'views.json').write_text(json.dumps(cameras,ensure_ascii=False,indent=2)+'\n')
    print(len(entries),'drafts',total,'proposed views')

if __name__=='__main__':build()
