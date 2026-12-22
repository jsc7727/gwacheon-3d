"""Create a spreadsheet-readable audit trail, without storing any street photos."""
import csv
import json
from pathlib import Path

root = Path(__file__).resolve().parent
targets = json.loads((root/'survey.json').read_text())
reviews = json.loads((root/'street-review.json').read_text())
documents=json.loads((root/'idaegam-review.json').read_text())|json.loads((root/'library-review.json').read_text())|json.loads((root/'bori-review.json').read_text())
with (root/'street-review.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['지도 ID','주소','이름','층','대장 높이(m)','도로면 적용','근거','관찰 또는 보류 사유',
                     '네이버 촬영월','카카오 촬영월','네이버 거리뷰','카카오 로드뷰','추가 촬영점','추가 시선 적용',
                     '기타 네이버 촬영점','기타 카카오 촬영점','3D 개별 보기','보완 자료','공개 사진·도면','추가 촬영점 거리뷰','추가 촬영점 로드뷰'])
    for r in targets:
        key=r['id']
        obs=reviews[key]
        doc=documents.get(key,{})
        extra=obs.get('recheck',obs.get('timeConflict',{}))
        other=obs.get('primary',obs.get('alternative',{}))
        writer.writerow([key,r['address'],r['name'],r['floors'],r['height'],'반영' if obs['apply'] else '공개 사진·도면 반영' if doc else '보류',
                         obs['status'],obs['noteText'],obs['nd'],obs['kd'],obs['naver'],obs['kakao'],
                         '있음' if 'recheck' in obs or 'primary' in obs or 'alternative' in obs else '', '반영' if 'primary' in obs else '',
                         other.get('naver'),other.get('kakao'),f'http://localhost:5173/?building={key}',
                         doc.get('note') or extra.get('reason') or extra.get('note'),doc.get('url'),
                         extra.get('naver'),extra.get('kakao')])
