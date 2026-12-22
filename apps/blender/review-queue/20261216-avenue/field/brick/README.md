# 가일1로 29·30 입면 후보

2026년 12월 17일 조사 보완. 두 동 모두 제작 후보이며 아직 Blender로 검수하지 않았다. 원본 대기열과 판정, 공용 지도에는 반영하지 않았다.

[입면 모듈](gail1_brick.py)은 [근거표](gail1-brick-review.json)와 한 쌍이다. 근거표의 `fieldViews`는 2026년 6월 카카오 로드뷰 화면과 촬영점·방위·기울기를 포함한 링크다. `photos`는 사진 원본과 게시물 링크이며 촬영일이 불명확하면 `shotOn`을 비워 두었다. 원본 이미지와 게시물 파일은 포함하지 않았다. 네이버 거리뷰와 위성·스카이뷰 기록은 r1 조사에서 이어받았다.

## B_14192 · 가일1로 29

갈현동 416-1의 경량철골 단층 주택이다. 대장 높이는 4.9m이고 지표에서 계산한 기단 표고는 62.7298m다.

- [남동쪽 밭 너머에서 본 동측 박공](https://map.kakao.com/?panoid=1211805302&pan=232&tilt=-6&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)과 [정면에 가까운 동측 구도](https://map.kakao.com/?panoid=1211805308&pan=262&tilt=-4&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)에서 긴 적벽돌 벽의 큰 개구 한 곳, 차양과 우측 작은 원형 부품을 확인했다. 동쪽 4→3 구간의 추정 창을 이 형상으로 교체했다. 울타리에 가린 창 하단은 추정이며 출입문 여부와 원형 부품의 용도는 보류한다.
- [북측 처마와 주소 29](https://map.kakao.com/?panoid=1211805296&pan=174&tilt=-5&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)와 [11월 30일 매물 사진](https://blog.naver.com/gwacheon_city/224498050966)을 대조했다. 북동 모서리의 물받이와 수직 홈통을 붙이고 동서 양쪽 박공의 세로 판재와 하부 마감을 맞췄다. 담장·주차선·마당 물건은 제외했다.
- 양쪽 삼각면의 정점은 긴 북측 처마와 나란한 용마루를 시사한다. 현행 Roof_Zinc의 사선 용마루는 그대로 유지했다. 삼각면 높이 4.284m는 기존 본체 아래에 맞춘 외피의 국소 높이다. 실물 용마루 방향과 처마 높이는 별도 검수해야 한다. 남쪽 8→4는 기존 추정 표현이다.

## B_423 · 가일1로 30

갈현동 409의 2층 도형이다. 대장 높이는 7.4m이고 기단 표고는 63.5881m다. 대장의 슬래브와 방문 사진의 경사 외피를 구분한다.

- [남측 현관과 두 창](https://map.kakao.com/?panoid=1211805302&pan=353&tilt=-5&zoom=1&map_type=TYPE_MAP&map_attribute=ROADVIEW), [10월 방문기](https://blog.naver.com/bbok-s/224455218657), [11월 남측 사진](https://m.blog.naver.com/oishimsg/224465210215)을 대조했다. 주소 30의 둥근 기둥에 주두 세로 홈, 매단 등, 박공 상부 덮개와 계단 사선 격자를 추가했다. 우측 큰 창 두 곳은 가운데 살을 걷어 내고, 두 천창에 금속 테두리와 낮은 처마 마감을 붙였다.
- [서측 1층 유리 구조와 2층 창](https://map.kakao.com/?panoid=1211805290&pan=40&tilt=-8&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)과 [더 서쪽 구도](https://map.kakao.com/?panoid=1211805288&pan=51&tilt=-5&zoom=1&map_type=TYPE_MAP&map_attribute=ROADVIEW)에서 2층은 큰 창 둘과 가운데 좁은 창으로 보인다. 서측 2층의 추정 난간을 제거하고 창을 다시 나눴다. 1층 유리 구조는 깊이와 연결 관계가 불명확해 추가하지 않았다.
- **식당 현관 위치는 재검이 필요하다.** [11월 현판과 각기둥 사진](https://m.blog.naver.com/padakbubu/224464029053)에는 정면 난간이 보인다. 10월 사진에는 옆으로 오르는 계단도 보인다. [현판 뒷면 사진](https://m.blog.naver.com/su_yomi/224478192680)은 상호를 뒷받침하나 위치를 특정할 수 없다. r1 서쪽 문과 간판·계단·장애물을 유지한 이유는 기존 위치를 대조하기 위해서다. 측면 입구 방향과 간판이 같은 화면에서 확인되기 전에는 이 위치를 승인하거나 길 안내에 쓰지 않는다.

## 보존 범위와 재검

두 동 모두 Facade·Glazing·Trim·Entry의 지정 구간과 국소 Detail만 다룬다. 별도 지붕 메시는 수정하지 않는다. 경사·조명·마감 치수는 사진 비례 추정이다. 새 간판·글자·장애물은 없다. EPSG:5186 원점은 동쪽 198450m, 북쪽 534750m다.

루트에서 `packages/gis/.venv/bin/python -B apps/blender/review-queue/20261216-avenue/field/brick/check.py`를 실행하면 대장·원본 도형·지표 삼각망·공용 GLB와 각 후보의 계산 결과를 대조한다. [검사 기록](evidence.json)에 입력·후보 파일 해시와 수치 결과가 있다. 지표 호출점에서 12mm 묻힘을 가정해 비교했다. 근거표의 `groundFit`은 r1 검사 이력이다. 글자는 생성 함수에 넘기는 문자열과 위치·크기만 비교했다. 기존 추정 창의 실제 제거, 겹침·가림, 지붕과 측면 경계 및 글자 윤곽은 새 사본에서 한 동씩 확인해야 한다.
