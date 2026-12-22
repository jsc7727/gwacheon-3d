# v42 과천 입면·옥상 재질 대조

2026-12-21 웹 전용 표현이다. 기준은 공개용 `packages/assets/dist/city.glb` SHA-256 `7773ca631d0148752e06a49eb26c1b7a4ac1bc3009f84280cbd547747f9ec62a`와 `packages/assets/map.json` SHA-256 `ec9c7de09edf4b778456eee7f47309e281e6ce42f00ec71ba0a58713c9377707`이다. EPSG:5186 원점 (198450, 534750)m, GLB X 동·Y 위·Z 남, 기준 표고 55m다. 미승인 사본과 외부 사진 픽셀은 사용하지 않았다.

## 대조한 자료

- [해안건축의 가비아 앳 소개](https://www.haeahn.com/en/project/detail.do?prjctSeq=3198)에서 2024년 준공, 열린 저층 로비·식당·북카페와 세로 루버를 재확인했다. [공식 사진 2](https://www.haeahn.com/upload/prjctmain/20250904091221959572.jpg)의 검색 설명, [남측 검토표](gabia-front-review.json)와 [기존 모델 구도](../../apps/blender/studies/real/gabia.png)를 대조했다.
- [펄어비스 홈 원 공식 입주 발표](https://www.pearlabyss.com/ko-kr/Board/Detail?_boardNo=12798)에서 지상 15층의 물결 형상 설명을 확인했다. [2026-03-27 입구 보도 사진](https://v.daum.net/v/20260327093004656)의 검색 설명과 [한미글로벌 프로젝트](https://www.hanmiglobal.com/en/project/view.asp?seq=76), [북서쪽 입구 판독](pearl-lobby-review.json), [기존 외관](../../apps/blender/studies/real/pearl-road.png)을 대조했다. 출입문 작동 방식은 미확인으로 남겼다.
- [메가존 사옥 소개](https://career.megazone.com/newmegazone), [검토표](megazone-review.json)와 [기존 옥상 구도](../../apps/blender/studies/real/mega-roof.png)를 대조했다. B_12412의 이번 저층 유리 후보는 법선 17°이며 서쪽 출입구에 해당한다고 판단할 수 없어 건물별 효과에서 제외했다.
- 외부 사진 원본을 직접 열 수 없는 경우 공식 설명과 검색 설명, 기존 현장 판독을 구분했다. 사진을 다시 계측하거나 촬영일을 새로 확정하지 않았다. [기존 상가 판독](shop-review.json), [북측 상가 판독](north-shops-review.json), [애호 검수 구도](../../apps/blender/studies/real/aeho-detail.png), [JW](jw-review.json), [어반허브](urbanhub-review.json)의 원래 한계도 유지한다.

## 보행에서 적용한 범위

371동의 수직 사각 유리 186,134면을 GLB에서 검사했다. 33,032면은 유리막·반사만 적용한다. 실내 표현용 창 153,102면은 업무형 66,437면, 주거형 82,507면, 저층형 4,158면으로 나뉜다. 371동 전부를 개별 사진으로 재확인한 것은 아니다. 저층형은 모델 지면 대비 창 하단이 0.75m 미만이고 창 높이가 2.05m를 넘는 기존 창이다. 아래 방위는 북쪽부터 시계 방향으로 잰 창면 법선이며 기준과 2° 미만 차이만 사용했다. 촬영 방위와 구별한다.

| 공개 모델 ID | 방위 | 저층 창면 수 | 시각적 추정 |
| --- | --- | ---: | --- |
| B_13673 · B_3114 · B_12456 | 각각 118° · 122° · 208° | 13 | 상가의 얕은 안쪽 마감과 따뜻한 반사 |
| B_12873 | 197° | 13 | 긴 로비와 루버 천장 명암 |
| B_11211 · B_11711 | 328° · 211°와 220° | 73 | 높은 유리 입구의 안쪽 여유와 밝은 반사 |
| B_12292 | 159° · 165° · 170° · 75° · 255° | 188 | 저층 연속 유리의 푸른 반사 |
| 나머지 저층형 | 공통 | 3,871 | 창살 안쪽 음영, 바닥 반사와 조명 감쇠 |

실내 깊이와 조도·마감·사용 용도는 표현용이다. 내부 평면이나 실제 영업 정보로 쓸 수 없다. 14개 기존 Sign 재질 배치의 색·글자·발광을 유지하고 광택만 조정한다. 실측 상호나 간판을 새로 만들지 않았다.

## 3D 전체지도 확대

[옥상 근거](overview-roofs.json)와 [기존 설비 조립 기준](../../apps/blender/roof_parts.py)의 실제 GLB 대응 배치 15개를 확인했다. RoofStudy 96동과 기존 Plant·Aerial 별도 3동을 합쳐 99동이다. 이 중 Solar 78동 21,760사각면은 반쪽 패널·옆면 등을 포함하므로 발전 모듈 수로 해석하지 않는다. 위를 향한 기존 패널의 경계와 유리 반사, 옥탑·설비·금속 루버의 윗면과 하단 명암을 보강한다. 관찰되지 않은 지붕, 예시 Equipment, 별도 Detail_Solar와 용도가 불확실한 원형 부품을 물탱크로 분류하거나 설비를 새로 추가하지 않았다.

기존 재질 사본에만 적용하며 확대 비율은 화면 미분으로 구한다. 겨울·야간 유니폼을 공유하고 보행 창 데이터는 855,040바이트를 유지한다. 단독·2D·일반 보기의 원본과 공용 모델은 그대로 둔다. 수치 검사는 저장소 루트에서 `node apps/web/walk/street-facades-check.mjs`와 `node apps/web/overview-roofs-check.mjs`로 진행한다. 검사는 셰이더 문자열과 자료, 원복을 다루며 브라우저 컴파일·화면 확인과 공개 배포는 별도다.
