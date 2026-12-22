# 과천대로6나길 80·78-7

2026-12-17 재대조한 20261216-nagil 후속 검수용 소스다. 이전 판은 r1이다. 후보 nagil_parkview.py와 nagil-parkview-review.json은 이 폴더에만 둔다. 프로젝트 원점은 EPSG:5186 동쪽 198450m·북쪽 534750m이고 높이는 각 건물 기단에서 잰 모형값이다. 사진·지도 원본, 개인 연락처 및 실내 이미지를 소스에 넣지 않았다.

## 갈현파크뷰 B_12096

갈현동 831, 지상 4층, 대장 18.75m, 추정 기준 표고 53.4924m다. [과천시 위생등급우수 음식점 자료](https://www.gccity.go.kr/dept/saeolRstrntHRank/list.do?mId=0808050000)에서 갈현파크뷰의 bhc과천지식정보타운점 주소를 대조했다. 외부 표기의 철자와 위치는 다음 거리 영상을 기준으로 했다.

- [6월 카카오 정면](https://map.kakao.com/?panoid=1211808112&pan=198&tilt=-14&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)과 [4월 네이버](https://map.naver.com/p?c=16.00,0,0,0,adh&p=Y9ciGq964KeEcTpuHTqaAg,-159,15,80,Float)에서 계단실 네 수평창, 왼쪽의 흰 배수관 두 곳, 양 끝의 세 층 조적 난간과 단차, 상부 처마와 오른편 표지를 대조했다. 세로 글자 전자담배와 둥근 bhc CHICKEN은 별도 표지다.
- [6월 카카오 서측](https://map.kakao.com/?panoid=1211807958&pan=96&tilt=-7&zoom=2&map_type=TYPE_MAP&map_attribute=ROADVIEW)의 과천전자담배와 bhc CHICKEN, 노란 차양 끝의 작은 bhc 두 곳을 20→16→15에 배치했다. [사선 시점](https://map.kakao.com/?panoid=1211807960&pan=56&tilt=-26&zoom=1&map_type=TYPE_MAP&map_attribute=ROADVIEW)에서 짧은 최상층 창과 수직 난간, [옆 건물과의 경계](https://map.kakao.com/?panoid=1211807960&pan=77&tilt=-13&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)를 구분했다. 시야 오른쪽의 큰 흰색 패널 면은 인접 동이다.
- B_12096_Sign_Brass, B_12096_Trim_Frame, B_12096_Trim_Crimson, B_12096_Trim_Brass는 기존 keep으로 유지한다. 검정 바탕은 Trim_Obsidian의 원래 12개 삼각형을 보존한다. 새 글자는 원본과 분리했으며 r1 글꼴에 필요한 문자가 모두 있다.
- 서측 야외 테이블과 낮은 통행 난간은 설치 좌표·통행 폭이 확인되지 않아 보류했다. 기존 현관 장애물 외에는 새로 내리지 않는다. 11→4의 상부 조적, 옥상 가장자리는 확인되는 범위 안에서 단면을 근사했다. 남측과 동측의 가려진 창, 주차부 안쪽 통행과 옥상 설비는 확정하지 않았다.

## MOYEORA B_12734

[갈현동 831-6 주소](https://juso.zzxxccvv.com/a/%EA%B2%BD%EA%B8%B0/%EA%B3%BC%EC%B2%9C%EC%8B%9C/%EA%B3%BC%EC%B2%9C%EB%8C%80%EB%A1%9C6%EB%82%98%EA%B8%B8/78-7)와 지상 4층, 대장 20.65m, 추정 기준 표고 52.7929m를 대조했다. 대장 건물명 MOYEORA와 동 표기 MOYERA는 외부에 추가하지 않았다.

- [6월 북서측](https://map.kakao.com/?panoid=1211807962&pan=134&tilt=-2&zoom=1&map_type=TYPE_MAP&map_attribute=ROADVIEW)과 [4월 네이버](https://map.naver.com/p?c=16.00,0,0,0,adh&p=lcHstvM7BZe_pytRFoLtpA,117,15,80,Float)에서 78-7 표지의 노란 바탕과 어두운 숫자, 안쪽으로 들어간 두 기둥, 검정 슬랫과 유리창을 확인했다. 창 아래 유리가 벽에서 크게 돌출된 근거가 약해 얇은 가로 분할로 바꿨다. 2·3층 통창의 왼쪽 작은 환기부와 4층 유리블록을 분리했다.
- [남서쪽 틈새](https://map.kakao.com/?panoid=1211807964&pan=96&tilt=-11&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)와 [길 건너 시점](https://map.kakao.com/?panoid=1211807966&pan=73&tilt=-15&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)에서 배수관과 두 곳의 짧은 수평창 및 높은 모서리의 유리블록 띠를 확인했다. 19→15 상층은 모서리에서 약 2.56m까지 수정했다. 나머지 측면과 후면은 이전 추정을 유지했다.

## 수치 검사와 다음 순차 검수

저장소 루트에서 아래 명령으로 확인한다.

```sh
packages/gis/.venv/bin/python -B apps/blender/review-queue/20261216-nagil/field/park/check.py
```

| 항목 | 80 | 78-7 |
|---|---:|---:|
| 새 부품 삼각형 수, 문자 제외 | 47,534 | 17,686 |
| 새 정점과 지적 경계 최소 여유 | 0.1331m | 0.2163m |
| 가장 높은 새 부품의 상대 높이 | 18.744m | 20.573m |
| 기둥과 프레임 끝의 최대 지표 매입 | 0.0389m | 0.0391m |

기존 공용 GLB의 지표와 셸에 대입했다. 서측 노란 차양 끝 네 모서리의 지표 이격 최솟값은 3.7205m다. 입면 하단은 기본 22mm를 지표에 묻고, 기둥과 문틀 등 끝마감의 매입은 별도 측정했다. 수치 검사는 사진 실측 및 렌더 판정과 구분한다. 기존 충돌·지붕·설비·기단은 유지한다.

근거 JSON에서 fieldObservations는 촬영월, 실제 조회 시점·방향과 화면 SHA-256, publicCrossCheck는 대장 재게시와 추가 주소자료 5건의 조회일·원문 SHA-256이다. 이전 addressRecord는 r1 조회 시점의 해시다. 헤이집 두 페이지는 이번 조회 바이트의 해시가 달라져 두 기록을 분리했다.

새 사본에서는 parkview-west-signs, parkview-west-grilles, parkview-blade에서 실제 문자 방향·지지대 간섭과 난간 및 차양을 확인한다. moy-base, moy-glass, moy-side에서는 78-7, 환기창과 상단 유리블록·측면 두 창을 확인한다. 제안 구도는 실제 카메라와 별개이며 가림 여부와 접지는 새 사본에서 검수해야 한다. 아직 Blender 검수·승인·지도 이관은 하지 않았다.
