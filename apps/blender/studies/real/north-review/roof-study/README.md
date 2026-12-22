# 과천대로12다길 16 · 박공 지붕 검토 사본

[미래하우징 현장 사진](https://miraehousing.co.kr/index/view/5299099)과 [촬영 파일별 기록](../../../../review-queue/20261216-north/field/south-gallery.json)을 참고해 금속 박공과 두 칸 돌출창을 [단독 GLB](B_13531-roof.glb)로 만들었다. 사진 메타데이터의 2025년 3월 17일은 촬영일이다. [추정 치수와 충돌 결과](inspection.json)에 비율을 남겼다.

본체에서 분리한 지붕 후보로, Blender 이관과 공개 지도 반영을 보류한다. 원점은 EPSG:5186 (198450, 534750), GLB는 Y-up, 단위는 m다. 지반 추정 65.9566m와 기준 55m의 차를 적용했고 용마루 상한을 대장 높이 14.86m에 맞췄다. 처마와 돌출창 깊이는 실측하지 않았다.

- 투영면 165.832492㎡가 건물 도형과 일치한다. 삼각형 536개이며 짝이 없는 모서리는 없다.
- r2 기준 남측 4층의 기존 창 상단이 새 처마 위로 약 49~53cm 올라온다. 3·4층 간격, 동·북면 창과 기존 처마, 옥상 설비를 별도 사본에서 함께 조정해야 한다. v25에는 입면만 반영했다.
- 원본 지도에서 추출한 비교 자료는 old.npz에 보존했다. 루트에서 아래 명령으로 수치와 보관 GLB를 다시 대조한다.

```sh
packages/gis/.venv/bin/python -B apps/blender/studies/real/north-review/roof-study/south_roof.py --check
```
