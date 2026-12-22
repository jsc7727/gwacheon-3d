"""Bundle the survey subset with a clear separation between changed and held models."""
import csv
import io
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED,ZIP_STORED

root=Path(__file__).resolve().parents[2]
gis=root/'packages/gis'
reviews=json.loads((gis/'street-review.json').read_text())
docs={key for source in ('library','bori','idaegam')
      for key in json.loads((gis/f'{source}-review.json').read_text())}
groups=['01 도로면 반영','02 공개 사진·도면','03 식별 보류']
report=list(csv.reader((gis/'street-review.csv').open(encoding='utf-8-sig')))
assert {r[0] for r in report[1:]}==set(reviews) and len(report)==len(reviews)+1
assert all(not reviews[key]['apply'] for key in docs)
folder=root/'apps/blender/generated'
folder.mkdir(exist_ok=True)
bundle=folder/f'Gwacheon-Street-{len(reviews)}.zip'
with ZipFile(root/'packages/assets/Gwacheon-buildings.zip') as all_models,ZipFile(bundle,'w') as out:
    index={n.split(' ')[0]:n for n in all_models.namelist() if n.endswith('.blend')}
    textures=[n for n in all_models.namelist() if n.startswith('pbr/')]
    for group in groups:
        for n in textures:out.writestr(group+'/'+n,all_models.read(n))
    report[0].append('ZIP 내 경로')
    for row in report[1:]:
        key=row[0]
        rev=reviews[key]
        group=groups[0] if rev['apply'] else groups[1] if key in docs else groups[2]
        name=index[key]
        entry=group+'/'+name
        out.writestr(entry,all_models.read(name),compress_type=ZIP_STORED)
        row.append(entry)
    buf=io.StringIO()
    csv.writer(buf).writerows(report)
    out.writestr('거리 외관 대조표.csv',buf.getvalue().encode('utf-8-sig'),compress_type=ZIP_DEFLATED)
    out.writestr('읽어주세요.txt',('도로에서 관찰한 외장, 창 비례, 난간과 차양을 참고한 Blender 모형입니다. '
        '정확한 부품 치수와 창 개수, 가려진 면은 추정입니다.\n'
        '공개 사진·도면 폴더는 거리에서 판독되지 않은 건축물을 별도 자료로 모델링했습니다. 식별 보류 폴더에는 확인하지 못한 앞면이 포함됩니다. 별도 관찰로 확인된 외벽처럼 사용하지 마세요.\n'
        '거리 외관 대조표의 촬영월과 링크에서 관찰 기록을 확인할 수 있습니다.\n'
        '개별 모형은 로컬 원점에 두었습니다. 도시 좌표는 본체의 source_easting과 source_northing 속성으로 확인할 수 있습니다.\n').encode('utf-8-sig'))
with ZipFile(bundle) as check:
    assert len(check.namelist())==len(reviews)+2+len(groups)*len(textures) and check.testzip() is None
    for path in check.namelist():
        if path.endswith('.blend'):
            key=Path(path).name.split(' ')[0]
            assert check.read(path)==(root/f'packages/assets/dist/buildings/{key}.blend').read_bytes()
print('Verified', len(reviews), 'Blender files and street survey report in',bundle)
