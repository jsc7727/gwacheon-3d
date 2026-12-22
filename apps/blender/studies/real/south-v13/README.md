# 과천지식정보타운 v13 · 다섯 동과 두 하천

[공개 지도](https://gwacheon-3d.gabialeo523.chatgpt.site/) · [검증 수치와 이미지 해시](verification.json) · [건물별 관찰 기록](../../../../../packages/gis/building-details.csv)

2026년 12월 16일 검수한 Blender 이미지 25장과 언리얼 Metal 보행 화면 8장이다. 이미지를 누르면 원본이 열린다. 지도 링크는 최신 공개판을 연다.

## 보행 시점 비교

각 출발점에서 짧게 이동한 뒤 점프와 착지, 경로선과 수목 표시를 확인했다. 남은 거리는 시험 종료 시의 모형값이며 목적지까지 전 구간을 걸어 측정한 거리가 아니다.

| 모형에서 걷기 | 이동 | 점프 정점 | 남은 거리 | 경로점 |
| --- | ---: | ---: | ---: | ---: |
| [펄어비스 홈 원 → 과천 테라스 원](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_11211&to=B_11671) | 3.235m | 1.136m | 315.241m | 14 |
| [과천 테라스 원 → M타워 과천](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_11671&to=B_11831) | 3.156m | 1.089m | 45.532m | 3 |
| [M타워 과천 → 펄어비스 홈 원](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_11831&to=B_11211) | 3.221m | 1.018m | 271.795m | 11 |
| [H7팰리스 → EG빌딩](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_13131&to=B_12235) | 3.240m | 1.235m | 86.260m | 6 |
| [EG빌딩 → H7팰리스](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_12235&to=B_13131) | 3.207m | 1.057m | 85.749m | 7 |
| [갈현천 산책로 → 가비아 앳](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=galhyeon&to=B_12873) | 3.230m | 1.170m | 1294.567m | 74 |
| [제비울천 산책로 → 이노스피어](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=jebiul&to=B_13192) | 3.272m | 1.174m | 825.215m | 38 |
| [과천대로8길 교차로 → 가비아 앳](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=J27&to=B_12873) | 3.281m | 1.153m | 1194.303m | 90 |

## 지형과 외관

지도 도형 435개의 위치와 대장값을 유지했다. 변경 대상 밖 9,703개 노드가 이전판과 일치했다. 저층 유리 하단 1,373개 선분의 12,357점은 모형 지표 아래 6.4~30.0mm에 맞물렸다. 기준 표고는 55m다. 각 기단의 추정 지반 표고, 실제 입구와 보도 단차는 현장에서 측량하지 않았다.

### 펄어비스 홈 원

[B_11211 · 과천대로2길 48](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11211) · 대장 높이 78.4m · 추정 지반 표고 58.08m · [대조 근거](../../../../../packages/gis/pearl-lobby-review.json)

북서쪽 광장, 물결 차양, 캐노피와 돌출 유리 사이의 관계를 확인했다. 원래 간판과 옥상 설비를 유지했다. 방음벽과 수목에 가린 후면 저층은 미확인이고 화단과 기둥 치수는 추정이다.

첫 화면은 언리얼이고 나머지는 Blender 렌더다.

| [![언리얼 · 펄어비스 홈 원](ue-B_11211.png)](ue-B_11211.png) | [![Blender · 두 쌍의 유리문과 포장](../../../review-queue/20261216-south/r5/renders/B_11211/homeone-doors.png)](../../../review-queue/20261216-south/r5/renders/B_11211/homeone-doors.png) |
| --- | --- |

| [![Blender · 캐노피와 기둥](../../../review-queue/20261216-south/r5/renders/B_11211/homeone-entry.png)](../../../review-queue/20261216-south/r5/renders/B_11211/homeone-entry.png) | [![Blender · 물결 차양 세 구간](../../../review-queue/20261216-south/r5/renders/B_11211/homeone-fin.png)](../../../review-queue/20261216-south/r5/renders/B_11211/homeone-fin.png) |
| --- | --- |

| [![Blender · 광장과 화단](../../../review-queue/20261216-south/r5/renders/B_11211/homeone-plaza.png)](../../../review-queue/20261216-south/r5/renders/B_11211/homeone-plaza.png) | [![Blender · 후면 유리](../../../review-queue/20261216-south/r5/renders/B_11211/homeone-rear.png)](../../../review-queue/20261216-south/r5/renders/B_11211/homeone-rear.png) |
| --- | --- |

[![Blender · 기존 옥상 설비](../../../review-queue/20261216-south/r5/renders/B_11211/homeone-roof.png)](../../../review-queue/20261216-south/r5/renders/B_11211/homeone-roof.png)

### 과천 테라스 원

[B_11671 · 과천대로2길 6](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11671) · 대장 높이 28.1m · 추정 지반 표고 48.03m · [대조 근거](../../../../../packages/gis/south-retail-review.json)

5월과 6월 영상에서 약국 옆 출입문과 쇼윈도, 미용실과 상층 학원 표지를 대조했다. 뒤쪽 창과 테라스 단차는 추정이다.

첫 화면은 언리얼이고 나머지는 Blender 렌더다.

| [![언리얼 · 과천 테라스 원](ue-B_11671.png)](ue-B_11671.png) | [![Blender · 과천대로2길의 두 옥상](../../../review-queue/20261216-south/r5/renders/B_11671/south-roofs.png)](../../../review-queue/20261216-south/r5/renders/B_11671/south-roofs.png) |
| --- | --- |

| [![Blender · 점포의 문과 차양](../../../review-queue/20261216-south/r5/renders/B_11671/terrace-door.png)](../../../review-queue/20261216-south/r5/renders/B_11671/terrace-door.png) | [![Blender · 후면과 식재](../../../review-queue/20261216-south/r5/renders/B_11671/terrace-rear.png)](../../../review-queue/20261216-south/r5/renders/B_11671/terrace-rear.png) |
| --- | --- |

[![Blender · 상가와 상층 표지](../../../review-queue/20261216-south/r5/renders/B_11671/terrace-shops.png)](../../../review-queue/20261216-south/r5/renders/B_11671/terrace-shops.png)

### M타워 과천

[B_11831 · 과천대로2길 12](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11831) · 대장 높이 27.25m · 추정 지반 표고 50.03m · [대조 근거](../../../../../packages/gis/south-retail-review.json)

상가별 단문·양문과 유리 필름을 구분했다. 뒤쪽 벽의 꺾임은 지도와 분양 도면에 근거하며 서비스 창은 미확인이다. 두 상가의 옥상 이미지는 같은 구도를 각각의 검수 단계에서 렌더했다.

첫 화면은 언리얼이고 나머지는 Blender 렌더다.

| [![언리얼 · M타워 과천](ue-B_11831.png)](ue-B_11831.png) | [![Blender · 청색 유리와 검은 격자](../../../review-queue/20261216-south/r5/renders/B_11831/m-curtain.png)](../../../review-queue/20261216-south/r5/renders/B_11831/m-curtain.png) |
| --- | --- |

| [![Blender · 저층 매장과 차양](../../../review-queue/20261216-south/r5/renders/B_11831/m-storefront.png)](../../../review-queue/20261216-south/r5/renders/B_11831/m-storefront.png) | [![Blender · 후면 꺾임](../../../review-queue/20261216-south/r5/renders/B_11831/mtower-rear.png)](../../../review-queue/20261216-south/r5/renders/B_11831/mtower-rear.png) |
| --- | --- |

[![Blender · 과천대로2길의 두 옥상](../../../review-queue/20261216-south/r5/renders/B_11831/south-roofs.png)](../../../review-queue/20261216-south/r5/renders/B_11831/south-roofs.png)

### H7팰리스

[B_13131 · 과천대로12다길 7](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13131) · 대장 높이 18.205m · 추정 지반 표고 64.51m · [대조 근거](../../../../../packages/gis/neighbourhood-shops-review.json)

서면 계단실과 편의점, 동면의 세 구간 차양과 남쪽 띠를 확인했다. 도로 경계에 가까운 진열대는 얇게 표현했다. 북면과 옥상 설비의 정확한 치수는 미확인이다.

첫 화면은 언리얼이고 나머지는 Blender 렌더다.

| [![언리얼 · H7팰리스](ue-B_13131.png)](ue-B_13131.png) | [![Blender · 동측 6열 창과 차양](../../../review-queue/20261216-south/r5/renders/B_13131/B_13131-4.png)](../../../review-queue/20261216-south/r5/renders/B_13131/B_13131-4.png) |
| --- | --- |

| [![Blender · 남측 편의점 띠](../../../review-queue/20261216-south/r5/renders/B_13131/B_13131-5.png)](../../../review-queue/20261216-south/r5/renders/B_13131/B_13131-5.png) | [![Blender · 편의점과 실외기](../../../review-queue/20261216-south/r5/renders/B_13131/h7-cu.png)](../../../review-queue/20261216-south/r5/renders/B_13131/h7-cu.png) |
| --- | --- |

| [![Blender · 옥상 패널](../../../review-queue/20261216-south/r5/renders/B_13131/h7-solar.png)](../../../review-queue/20261216-south/r5/renders/B_13131/h7-solar.png) | [![Blender · 서쪽 계단실](../../../review-queue/20261216-south/r5/renders/B_13131/h7-west.png)](../../../review-queue/20261216-south/r5/renders/B_13131/h7-west.png) |
| --- | --- |

### EG빌딩

[B_12235 · 과천대로12나길 11](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12235) · 대장 높이 16.3m · 추정 지반 표고 64.62m · [대조 근거](../../../../../packages/gis/neighbourhood-shops-review.json)

과천검도관 표지와 난간, 위성영상의 남북 용마루와 서쪽 돌출부 두 곳을 대조했다. 공사장에 가린 옆면과 뒤쪽 창은 추정이다.

첫 화면은 언리얼이고 나머지는 Blender 렌더다.

| [![언리얼 · EG빌딩](ue-B_12235.png)](ue-B_12235.png) | [![Blender · 검도관 표지와 난간](../../../review-queue/20261216-south/r5/renders/B_12235/eg-front.png)](../../../review-queue/20261216-south/r5/renders/B_12235/eg-front.png) |
| --- | --- |

| [![Blender · 남서쪽에서 본 후면](../../../review-queue/20261216-south/r5/renders/B_12235/eg-rear-oblique.png)](../../../review-queue/20261216-south/r5/renders/B_12235/eg-rear-oblique.png) | [![Blender · 남북 용마루와 돌출부](../../../review-queue/20261216-south/r5/renders/B_12235/eg-ridge.png)](../../../review-queue/20261216-south/r5/renders/B_12235/eg-ridge.png) |
| --- | --- |

### 갈현천 산책로

[과천시 8월 말 현황 사진](https://www.gccity.go.kr/portal/bbs/view.do?bIdx=195007&mId=0301010000&ptIdx=111)과 [시기별 기록](../../../../../packages/gis/river-review.json)을 참고했다. 식생의 위치와 높이는 추정이다. 물길·산책로·교량·차도와 연석이 식생에 가려지는지 평면 투영으로 검사해 네 구역 모두 겹침 면적 0㎡를 확인했다.

첫 화면은 언리얼이고 나머지는 Blender 렌더다.

| [![언리얼 · 갈현천 산책로](ue-galhyeon.png)](ue-galhyeon.png) | [![Blender · 갈현천 식생과 난간](../../../review-queue/20261216-south/r5/renders/banks/galhyeon-august.png)](../../../review-queue/20261216-south/r5/renders/banks/galhyeon-august.png) |
| --- | --- |

[![Blender · 갈현천 주변 조감](../../../review-queue/20261216-south/r5/renders/banks/galhyeon-bridge.png)](../../../review-queue/20261216-south/r5/renders/banks/galhyeon-bridge.png)

### 제비울천 산책로

첫 화면은 언리얼이고 나머지는 Blender 렌더다.

| [![언리얼 · 제비울천 산책로](ue-jebiul.png)](ue-jebiul.png) | [![Blender · 제비울천 자연석 사이 식생](../../../review-queue/20261216-south/r5/renders/banks/jebiul-august.png)](../../../review-queue/20261216-south/r5/renders/banks/jebiul-august.png) |
| --- | --- |

### 과천대로8길 교차로

과천대로8길 J27에서 가비아 앳까지 안내를 켠 언리얼 화면이다.

[![언리얼 · 과천대로8길 교차로](ue-J27.png)](ue-J27.png)

## 검증 이력

- Unreal Engine 5.8.4 임포트 중 Zen 로컬 캐시에서 저장 공간 부족 경고가 10건 발생했다. 이후 도시 패키지 저장과 재로딩이 완료됐고 최종 MapCheck는 오류와 경고 모두 0건이었다. Metal 실행 시험 8건 모두 점프·착지와 안내선, 나무 6,073개 인스턴스 구성을 확인했다.
- 도시 메시 정점 14,818,977개, 삼각형 5,475,844개를 집계했다. 영벡터인 노멀·탄젠트·바이노멀은 각각 0건이었다.
- 하천 풀잎 95,648개의 밑점 191,296개가 목표 매입 깊이 15mm에서 1mm 이내였다. 둑 이음부의 미세한 경계 이탈 37면은 0.1mm 허용 범위에 들었다.
- 공개판에서 로그인 없이 430개 파일을 대조했다. 이 중 371개가 개별 Blender 파일이다. 분할 모델 12개를 197,882,152바이트로 복원하고 SHA-256을 확인했다.
- Sites v13 소스 커밋은 `79a2730b6b9eef4aa312acd02470a66274aa8e4b`이다.
