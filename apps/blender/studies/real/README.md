# 과천지식정보타운 외관과 보행 화면

[이노스피어에서 RFHIC로 걷기](http://localhost:5173/?walk=B_13192&to=B_12307) · [건물별 근거표](../../../../packages/gis/building-details.csv) · [Blender 시점 설정](../../street_render.py)

웹 링크는 저장소 루트에서 `pnpm dev`를 실행한 뒤 연다. 사진과 비교할 때는 건물명 옆의 거리뷰·로드뷰·위성 링크를 사용한다. 거리 촬영월과 확인 범위는 근거표에 기록했다.

## v13 남측 입면과 하천

[편집 사본과 언리얼 실행 화면 비교](south-v13/README.md) · [검수 및 배포 기록](south-v13/verification.json)

[![펄어비스 홈 원 진입광장](south-v13/ue-B_11211.png)](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_11211&to=B_11671)

## 과천대로 저층 상가의 보도 접지

[자이엘라 근거](../../../../packages/gis/xiella-review.json) · [디센트로 근거](../../../../packages/gis/gwacheon-gate-review.json) · [렉서 근거](../../../../packages/gis/business-street-review.json) · [지표 대조](../../../../packages/gis/test_contacts.py)

건물 외곽선·대장 높이·기단과 옥상은 고정하고, 관찰한 1층 유리의 하단과 출입문·계단·경사로를 보도에 이었다. 자이엘라 문턱의 가장 높은 점과 지표의 차이는 92.5cm에서 1.9cm가 됐다. 모델에서 비교한 값이다. 실제 시공 높이나 계단 수는 미측량이다. 가려진 렉서 남서면의 추정 창은 보정하지 않았다.

### Unreal Engine의 보행 시점

아래에서 첫 번째 화면은 자이엘라 입구 보정 전 기록이다. 이 절 아래에 남긴 이전 버전의 이미지도 촬영 당시 상태다.

![자이엘라 입구 수정 전](unreal-view-B_14351.png)

아래 네 장은 보도 단차를 고친 공개판 v12에 해당하는 Unreal Engine Metal 실행 화면이다.

![자이엘라 입구 보정 후](unreal-paving-B_14351.png)

![디센트로 1차 출발](unreal-paving-B_14092.png)

![디센트로 2차 출발](unreal-paving-B_14091.png)

![렉서 출발](unreal-paving-B_13591.png)

### Blender 렌더와 위치

| 거리에서 본 모습 | 건물별 보기 |
|---|---|
| [![자이엘라 · ENTRANCE 아래의 문턱과 손잡이](xiella-threshold.png)](xiella-threshold.png) | [자이엘라 · ENTRANCE 아래의 문턱과 손잡이](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14351) |
| [![자이엘라 · 포장 경사에 맞춘 상가 유리](xiella-sidewalk.png)](xiella-sidewalk.png) | [자이엘라 · 포장 경사에 맞춘 상가 유리](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14351) |
| [![디센트로 1차 · TOP부동산과 상가 출입문](decentro-broker.png)](decentro-broker.png) | [디센트로 1차 · TOP부동산과 상가 출입문](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14092) |
| [![디센트로 1차 · 좌측 출차와 우측 입차](decentro-garage.png)](decentro-garage.png) | [디센트로 1차 · 좌측 출차와 우측 입차](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14092) |
| [![디센트로 2차 · 3단 계단과 유리난간 경사로](decentro-ramp.png)](decentro-ramp.png) | [디센트로 2차 · 3단 계단과 유리난간 경사로](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14091) |
| [![디센트로 2차 · 112번 기둥과 7단 계단](decentro-stair.png)](decentro-stair.png) | [디센트로 2차 · 112번 기둥과 7단 계단](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14091) |
| [![렉서 · 과천대로 쪽 상가 세 칸](rexor-paving.png)](rexor-paving.png) | [렉서 · 과천대로 쪽 상가 세 칸](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13591) |
| [![렉서 · 7길 병원 간판과 치아 모양 표지](rexor-office.png)](rexor-office.png) | [렉서 · 7길 병원 간판과 치아 모양 표지](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13591) |
| [![렉서 · 북서면 주차장과 자동문](rexor-parking.png)](rexor-parking.png) | [렉서 · 북서면 주차장과 자동문](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13591) |

## 업무동과 주거동, 사용승인 주택 21개 도형

[대장과 승인일](../../../../packages/gis/permit-review.json) · [외벽 근거와 판독 한계](https://gwacheon-3d.gabialeo523.chatgpt.site/survey.html) · [동별 높이와 지붕 검사](../../../../packages/gis/test_facade_round.py)

네이버·카카오의 거리 사진과 공개 자료에서 보이는 부분을 맞췄다. 6나길 163은 2026년 6월 외벽 사진이 10월 사용승인보다 앞선다. 이대감의 본체와 계단은 찬우물로 28의 B_3074에만 적용했다. SK VIEW 102·103동은 같은 단지 101동을 참고했고, 자이엘라 옥상 설비는 항공영상 촬영 당시 공사 중이어서 보류했다. 나무에 가린 상점·먼 후면 창과 가설 구조물은 개별 확인하지 못했다.

### Unreal Engine에서 걷기

[6나길 135에서 163까지](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_14332&to=B_14272)

![6나길 135에서 163까지](unreal-view-B_14332.png)

[휴온스에서 과천플랫폼까지](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_12971&to=B_14011)

![휴온스에서 과천플랫폼까지](unreal-view-B_12971.png)

[펜타원 A동에서 기숙사 101동까지](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_12392&to=B_12398)

![펜타원 A동에서 기숙사 101동까지](unreal-view-B_12392.png)

[자이엘라에서 르센토 506동까지](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_14351&to=B_11696)

![자이엘라에서 르센토 506동까지](unreal-view-B_14351.png)

### Blender 렌더와 건물별 3D 보기

| 지상과 상공 | 건물별 관찰 시점 |
|---|---|
| [![과천대로6나길 135 · 두 날개와 수직 통창, 목재 차고문](nagil-135.png)](nagil-135.png) | [과천대로6나길 135 · 두 날개와 수직 통창, 목재 차고문](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14332) |
| [![과천대로6나길 163 · 긴 측벽과 필로티, 2026년 6월 시점](nagil-163.png)](nagil-163.png) | [과천대로6나길 163 · 긴 측벽과 필로티, 2026년 6월 시점](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14272) |
| [![찬우물로 28 · 이대감 포치와 아치 벽감](idaegam-porch.png)](idaegam-porch.png) | [찬우물로 28 · 이대감 포치와 아치 벽감](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_3074) |
| [![이대감의 ㄱ자 출입부와 한자 상호](idaegam-door.png)](idaegam-door.png) | [이대감의 ㄱ자 출입부와 한자 상호](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_3074) |
| [![자이엘라 에디션의 상가 아치와 3층 병원](xiella-clinic.png)](xiella-clinic.png) | [자이엘라 에디션의 상가 아치와 3층 병원](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14351) |
| [![자이엘라 북쪽 계단실과 상가 표지](xiella-north.png)](xiella-north.png) | [자이엘라 북쪽 계단실과 상가 표지](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14351) |
| [![자이엘라 4층 정원과 상부 테두리](xiella-garden.png)](xiella-garden.png) | [자이엘라 4층 정원과 상부 테두리](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14351&view=roof) |
| [![휴온스 외곽 핀과 오른쪽 위 로고](huons-south.png)](huons-south.png) | [휴온스 외곽 핀과 오른쪽 위 로고](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12971) |
| [![휴온스 유리 입구와 화단](huons-entry.png)](huons-entry.png) | [휴온스 유리 입구와 화단](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12971) |
| [![과천플랫폼 동측 톱니형 금속판과 반사유리](platform-east.png)](platform-east.png) | [과천플랫폼 동측 톱니형 금속판과 반사유리](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14011) |
| [![과천플랫폼 남측 계단과 유리난간](platform-stairs.png)](platform-stairs.png) | [과천플랫폼 남측 계단과 유리난간](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14011) |
| [![펜타원 A동과 G동을 잇는 테라스와 유리 통로](penta-bridge.png)](penta-bridge.png) | [펜타원 A동과 G동을 잇는 테라스와 유리 통로](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12392) |
| [![A동 하부 원기둥과 출차 표지](penta-gate.png)](penta-gate.png) | [A동 하부 원기둥과 출차 표지](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12392) |
| [![E동 ITCEN 표기와 상부 돌출면](penta-e.png)](penta-e.png) | [E동 ITCEN 표기와 상부 돌출면](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12396) |
| [![펜타원 업무동 동쪽에서 본 외피 차이](penta-east.png)](penta-east.png) | [펜타원 업무동 동쪽에서 본 외피 차이](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12394) |
| [![SK VIEW 101동 북쪽 코어와 저층 금속판](pentaview-101.png)](pentaview-101.png) | [SK VIEW 101동 북쪽 코어와 저층 금속판](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12398) |
| [![기숙사 중정 쪽 유리와 흰색 프레임](pentaview-east.png)](pentaview-east.png) | [기숙사 중정 쪽 유리와 흰색 프레임](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12398) |
| [![벨라르테 601동 · 분홍색 상자와 세로창](bellarte-601.png)](bellarte-601.png) | [벨라르테 601동 · 분홍색 상자와 세로창](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11452) |
| [![605동 단부와 601동 방향](bellarte-gate.png)](bellarte-gate.png) | [605동 단부와 601동 방향](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11456) |
| [![북쪽에서 본 603동과 604동의 창과 코어](bellarte-north.png)](bellarte-north.png) | [북쪽에서 본 603동과 604동의 창과 코어](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11454) |
| [![높이가 다른 지붕과 기존 설비군](bellarte-roof.png)](bellarte-roof.png) | [높이가 다른 지붕과 기존 설비군](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11455&view=roof) |

## 그린프라자·그랑레브와 이용 경로

[르센토 배치도 정합](../../../../packages/gis/lecento-garden.json) · [그랑레브 주동 대조](../../../../packages/gis/grandrev-garden.json) · [놀이시설 실물 참고](../../../../packages/gis/garden-parts-review.json) · [LH 계획 경계](../../../../packages/gis/source/lh-open-space.json)

배치도를 지도 외곽선에 맞춘 뒤 기존 차도·보도와 하천을 제외했다. [입주 후 사진](https://thephilheim.tistory.com/90?category=1120707)에서 르센토 놀이기구 세 곳과 석가산을 대조했다. 시설 중심과 크기, 수위와 단지 안 수목은 추정했다. 그랑레브는 놀이 구역의 위치만 확인해 기구를 생략했다. 장면 속 출입구와 경로는 실내 접근이나 실제 통행을 보장하지 않는다.

### 단지에서 걷기

[501동 행성 놀이터에서 506동 방면](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=planet&to=B_11696)

![501동 행성 놀이터에서 506동 방면](unreal-planet.png)

[그랑레브 광장에서 현장 706동 방면](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=grandrev&to=B_11960)

![그랑레브 광장에서 현장 706동 방면](unreal-grandrev.png)

[그린프라자에서 505동 방면](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=greenplaza&to=B_11695)

![그린프라자에서 505동 방면](unreal-greenplaza.png)

### Blender 렌더와 위치

| 단지 내부와 상공 | 해당 장소로 이동 |
|---|---|
| [![르센토 단지 안의 보행축과 여섯 주동](green-terrace.png)](green-terrace.png) | [르센토 단지 안의 보행축과 여섯 주동](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=greenplaza) |
| [![그린프라자 원형 잔디와 주변 길](green-circle.png)](green-circle.png) | [그린프라자 원형 잔디와 주변 길](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=greenplaza) |
| [![석가산과 생태연못의 낮은 쪽 물가](green-pond.png)](green-pond.png) | [석가산과 생태연못의 낮은 쪽 물가](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=greenplaza) |
| [![어린이집 앞 꽃수레와 흔들놀이대](flower-cart.png)](flower-cart.png) | [어린이집 앞 꽃수레와 흔들놀이대](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=flowercart) |
| [![501동 방향의 우주 테마 놀이대와 튜브](planet-play.png)](planet-play.png) | [501동 방향의 우주 테마 놀이대와 튜브](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=planet) |
| [![505동 옆 집라인, 언덕과 목재 놀이대](timber-play.png)](timber-play.png) | [505동 옆 집라인, 언덕과 목재 놀이대](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=forestplay) |
| [![제비울천에서 본 그랑레브의 주동과 단지 보행로](s7-stream.png)](s7-stream.png) | [제비울천에서 본 그랑레브의 주동과 단지 보행로](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=jebiul) |
| [![커뮤니티 광장 옆 포장 구역과 수목](s7-court.png)](s7-court.png) | [커뮤니티 광장 옆 포장 구역과 수목](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=grandrev) |
| [![외곽 주동 사이 운동시설과 놀이 공간의 계획상 위치](s7-entry.png)](s7-entry.png) | [외곽 주동 사이 운동시설과 놀이 공간의 계획상 위치](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=grandrev) |
| [![제비울천과 테라스동 옆 보행로](s5-stream.png)](s5-stream.png) | [제비울천과 테라스동 옆 보행로](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=jebiul) |

## 하천 산책로와 주변 19개 도형

건물은 지도 위치와 대장 높이를 유지했다. 그랑레브 7개 주동은 LH 배치도와 지도 번호가 달라 글자가 판독된 세 동만 외벽에 표시했다. 503동 입면은 같은 단지의 502동을 참고했다. 조경, 저층의 가려진 면과 옥상 세부 배치는 추정이다. 하천 단면도 모델용으로 추정했다.

### Unreal Engine 5.8 보행

각 화면은 실제 Mac Metal 실행에서 캡처했다. 나무 5,938그루를 세 단계로 표시한다. 경로는 모의 보행용이다.

[갈현천에서 금강공업 사옥까지](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=galhyeon&to=B_12832)

![갈현천에서 금강공업 사옥까지](unreal-trees-galhyeon.png)

[제비울천에서 그랑레브까지 · 지도 702동, LH 배치도 703동](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=jebiul&to=B_11955)

![제비울천에서 그랑레브까지 · 지도 702동, LH 배치도 703동](unreal-trees-jebiul.png)

[과천대로8길에서 과천율목초중학교까지](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=J27&to=B_12454)

![과천대로8길에서 과천율목초중학교까지](unreal-trees-J27.png)

### Blender 렌더

| 거리와 상공에서 본 모습 | 건물별 대조 범위 |
|---|---|
| [![제비울천 남쪽에서 바라본 그랑레브](grand-stream.png)](grand-stream.png) | 제비울천 남쪽에서 바라본 그랑레브 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11955) |
| [![테라스동의 두 층과 난간, 얇은 외곽선은 지도 기준](grand-terrace.png)](grand-terrace.png) | 테라스동의 두 층과 난간, 얇은 외곽선은 지도 기준 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13031) |
| [![현장 701동과 지도 703동](grand-701.png)](grand-701.png) | 현장 701동과 지도 703동 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11956) |
| [![현장 706동과 지도 707동](grand-706.png)](grand-706.png) | 현장 706동과 지도 707동 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11960) |
| [![현장 707동과 지도 706동](grand-707.png)](grand-707.png) | 현장 707동과 지도 706동 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11959) |
| [![506동의 높이가 다른 세 부분](lecento-506.png)](lecento-506.png) | 506동의 높이가 다른 세 부분 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11696) |
| [![506동 옥상과 단지 쪽으로 이어지는 저층부](lecento-garden.png)](lecento-garden.png) | 506동 옥상과 단지 쪽으로 이어지는 저층부 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11696&view=roof) |
| [![505동의 장미색 패널과 어두운 가로 띠](lecento-505.png)](lecento-505.png) | 505동의 장미색 패널과 어두운 가로 띠 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11695) |
| [![501동의 발코니와 저층부](lecento-501.png)](lecento-501.png) | 501동의 발코니와 저층부 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11691) |
| [![디센트로 2차의 상가와 약국](decentro-avenue.png)](decentro-avenue.png) | 디센트로 2차의 상가와 약국 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14091) |
| [![디센트로 2차의 동쪽 중정과 옥상](decentro-roof.png)](decentro-roof.png) | 디센트로 2차의 동쪽 중정과 옥상 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14091&view=roof) |
| [![디센트로 1차의 상가와 주차장 입구](decentro-shops.png)](decentro-shops.png) | 디센트로 1차의 상가와 주차장 입구 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14092) |
| [![디센트로 1차의 네 코어와 옥상 루버](decentro-court.png)](decentro-court.png) | 디센트로 1차의 네 코어와 옥상 루버 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14092&view=roof) |
| [![과천대로 렉서 건물의 병의원 간판](rexor-7.png)](rexor-7.png) | 과천대로 렉서 건물의 병의원 간판 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13591) |
| [![렉서의 모서리 상가와 7길 쪽 간판](rexor-corner.png)](rexor-corner.png) | 렉서의 모서리 상가와 7길 쪽 간판 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13591) |
| [![금강공업과 광동 사옥의 상부 로고와 수직 부재](office-duo.png)](office-duo.png) | 금강공업과 광동 사옥의 상부 로고와 수직 부재 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12832) |
| [![금강공업 사옥의 저층부와 출입구](kumkang-7da.png)](kumkang-7da.png) | 금강공업 사옥의 저층부와 출입구 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12832) |
| [![광동과천타워 출입구와 세로 루버](kwangdong-7da.png)](kwangdong-7da.png) | 광동과천타워 출입구와 세로 루버 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12811) |

## 도로·신호등과 하천 정비 구간

[변경 전후 도로 점검 지도](https://gwacheon-3d.gabialeo523.chatgpt.site/road-review.html) · [모델에서 7다길 걷기](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=J14) · [제비울천 산책로](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=jebiul)

도로 도형과 표지·신호의 검증 범위는 다르다. 신호 기둥 62개 중 2개는 공공 좌표를 유지했고 60개는 교차부 위치와 횡단면에 맞춰 추정했다. 신호 색은 고정된 장면 연출이다. 하천은 [과천시 11월 현장 사진](https://www.gccity.go.kr/portal/newsList/view.do?idx=2581&mId=0301140000)과 지적도, 교량 위치, 항공사진에 근거해 하폭과 깊이를 추정했다.

### Unreal Engine 보행 화면

![제비울천에서 그랑레브 데시앙 지도 702동으로](unreal-jebiul.png)

![과천대로8길 교차로에서 학교 방향으로](unreal-J27.png)

### Blender 렌더

| 거리와 상공에서 본 모습 | 위치와 대조 범위 |
|---|---|
| [![제비울천의 모래색 산책로, 돌과 3단 난간](jebiul-walk.png)](jebiul-walk.png) | 제비울천의 모래색 산책로, 돌과 3단 난간 · [보기](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=jebiul) |
| [![갈현천의 낮은 수로와 블록 호안](galhyeon-walk.png)](galhyeon-walk.png) | 갈현천의 낮은 수로와 블록 호안 · [보기](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=galhyeon) |
| [![과천대로8길의 노란 신호 기둥과 횡단보도](yellow-junction.png)](yellow-junction.png) | 과천대로8길의 노란 신호 기둥과 횡단보도 · [보기](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=J27) |
| [![과천대로7다길 차량 신호와 보행자 신호](office-lights.png)](office-lights.png) | 과천대로7다길 차량 신호와 보행자 신호 · [보기](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=J14) |
| [![과천대로12가길 진입부와 차선](12ga-lights.png)](12ga-lights.png) | 과천대로12가길 진입부와 차선 · [보기](https://gwacheon-3d.gabialeo523.chatgpt.site/road-review.html) |
| [![과천대로와 7·8길의 교차부](arterial.png)](arterial.png) | 과천대로와 7·8길의 교차부 · [보기](https://gwacheon-3d.gabialeo523.chatgpt.site/road-review.html) |
| [![업무지구 경계를 따라 흐르는 갈현천](galhyeon-overlook.png)](galhyeon-overlook.png) | 업무지구 경계를 따라 흐르는 갈현천 · [보기](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=galhyeon) |
| [![공동주택과 숲 사이 제비울천의 굴곡](jebiul-overlook.png)](jebiul-overlook.png) | 공동주택과 숲 사이 제비울천의 굴곡 · [보기](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=jebiul) |
| [![가일로의 차도와 찬우물로 접속부](gail-asphalt.png)](gail-asphalt.png) | 가일로의 차도와 찬우물로 접속부 · [보기](https://gwacheon-3d.gabialeo523.chatgpt.site/road-review.html) |
| [![가일1로 35의 옛 거리 사진에 보이는 박공과 흰 외장 표현](gail35.png)](gail35.png) | 가일1로 35의 옛 거리 사진에 보이는 박공과 흰 외장 표현 · [보기](../../../../packages/gis/gail35-review.json) |
| [![같은 필지 두 도형의 지붕과 서쪽 돌출창](gail35-roofs.png)](gail35-roofs.png) | 같은 필지 두 도형의 지붕과 서쪽 돌출창 · [보기](../../../../packages/gis/gail35-review.json) |

가일1로 35의 두 동은 2017년 1월과 2020년 11월 거리 사진을 참고했다. 2026년에는 수목에 가려 현재 외벽을 개별 확인하지 못했다. 두 도형은 건축물대장 한 건을 공유하며 개별동 최고 높이는 미확인이다.

## 건축물대장과 재연계한 세 곳

[가일로 7에서 과천대로7마길 25로 걷기](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_494&to=B_13831) · [근거와 등록 정보](../../../../packages/gis/height-review.json)

### Unreal Engine 보행 화면

![가일로에서 출발한 뒤 경로를 표시한 모습](unreal-hall.png)

### Blender 렌더와 거리 자료

#### 갈현2통마을회관 · 가일로 7

새주소 지도에는 갈현2통마을회관으로, 건축물대장 110811189에는 가일마을회관으로 등록돼 있다. 가일로 7의 가일경로당과 율곡어린이집 주소를 확인했다. 북쪽에서 보이는 율곡어린이집 입구의 색 글자와 작은 맞배 차양, 반원 아치문과 팔각창, 녹색 계단, 2층 발코니와 세 칸 창을 반영했다. 동쪽은 줄무늬 차양과 아치창, 밝은 울타리를 표현했다. 남북으로 뻗은 용마루와 들린 팔작 처마에는 기와 골과 흰 서까래를 배치했다.

건축물대장의 지상 2층과 높이 13.9m, 지도 외곽선을 유지했다. 지하 1층은 표시하지 않는다. 가일경로당이나 마을회관의 별도 현판은 판독하지 못했다. 동쪽 일부와 후면·서쪽의 가려진 창, 기와 수·경사·처마 곡률, 기둥·차양·놀이마당의 치수와 울타리 범위는 추정이다. 북측 계단 아래 두 단과 동쪽 마당 옹벽은 모델의 삼각망 지표에 맞춘 추정 접지부다. 북동측 아치문 곁의 밝은 펜스 길이도 추정이다. 별도 건축설계도는 확인하지 못했다. 건축면적과 지도상 지붕 투영면적 수치는 다르다.

[네이버 거리뷰 2026년 4월](https://map.naver.com/p?c=19.00,0,0,1,adh&p=KVMRtkuKct0qo-DPBqzKWg,-167,14,80,Float) · [카카오 로드뷰 2026년 6월](https://map.kakao.com/?panoid=1211805544&pan=211&zoom=2&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [주소 대조](https://info.childcare.go.kr/info/pnis/search/preview/SummaryInfoSlPu.jsp?STCODE_POP=41290000035&flag=YJ)

| Blender에서 본 모습 | 관찰 지점과 웹 모델 |
|---|---|
| [![가일로의 율곡어린이집 간판과 팔작지붕](hall-road.png)](hall-road.png) | 가일로의 율곡어린이집 간판과 팔작지붕 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_494) |
| [![줄무늬 차양과 마당의 옹벽](hall-east.png)](hall-east.png) | 줄무늬 차양과 마당의 옹벽 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_494) |
| [![아치와 팔각창, 출입구 계단, 철제 울타리](hall-north.png)](hall-north.png) | 아치와 팔각창, 출입구 계단, 철제 울타리 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_494) |
| [![한식 기와의 용마루와 네 모서리의 곡선](hall-roof.png)](hall-roof.png) | 한식 기와의 용마루와 네 모서리의 곡선 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_494&view=roof) |

#### 과천대로7마길 25

갈현동 809-5의 지상 4층 다가구주택과 소매점 건물이다. 1층 필로티의 흰 기둥 뒤에 검은 25 주소판과 유리 출입문을 두었다. 주차면 안쪽의 어두운 유리벽, 붉은 바닥과 흰 구획선, 노란 띠가 있는 주차턱, 오른편 분리벽과 바깥쪽 열린 주차면을 구분했다. 2·3층은 연회색 긴 벽돌, 가운데 금색 띠와 좁은 세로창, 양쪽의 검은 미닫이창을 반영했다. 4층은 박공 안으로 물린 어두운 테라스 벽과 창 두 곳을 넣었다. 남측에는 층별 세로창, 아래쪽이 비스듬히 꺾인 홈통과 지붕 중간의 가로 다락창을 만들었다.

25는 주소판 숫자다. 확인되지 않은 상호는 넣지 않았다. 새주소건물 수평투영 면적 159.622㎡와 대장 건축면적 148.41㎡를 구분했다. 준공도면을 확보하지 못해 층고와 창 크기, 회백색 벽돌과 금속의 정확한 색·재질, 테라스 후퇴와 난간, 경사도와 다락창 치수, 주차선·기둥·출입문 위치는 사진을 참고한 추정이다. 북측과 뒤쪽 외벽, 필로티 깊은 곳은 직접 확인되지 않았다. 항공사진에서 완공 상태를 판독하지 못했다. 필로티 안쪽 보행은 기존 지도 외곽선에 따른 충돌 범위를 유지한다.

[네이버 거리뷰 2026년 4월](https://map.naver.com/p?c=19.00,0,0,1,adh&p=55r1xxdO0iwGRF0tCEFYug,-22,22,80,Float) · [카카오 로드뷰 2026년 6월](https://map.kakao.com/?panoid=1211803157&pan=290&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [주소 대조](https://findby.co.kr/details/13840-412904860656-st-6846fcb6f9a2aa18207390f7)

| Blender에서 본 모습 | 관찰 지점과 웹 모델 |
|---|---|
| [![밝은 벽돌, 좁은 창과 금속색 띠](magil25.png)](magil25.png) | 밝은 벽돌, 좁은 창과 금속색 띠 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13831) |
| [![남동쪽 박공 테라스와 남측의 꺾인 빗물관](magil25-south.png)](magil25-south.png) | 남동쪽 박공 테라스와 남측의 꺾인 빗물관 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13831) |
| [![25번 주소판, 필로티 주차선과 후퇴한 유리문](magil25-entry.png)](magil25-entry.png) | 25번 주소판, 필로티 주차선과 후퇴한 유리문 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13831) |
| [![돌출 다락과 지붕 경사 추정](magil25-roof.png)](magil25-roof.png) | 돌출 다락과 지붕 경사 추정 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13831&view=roof) |

#### 래미안 슈르 310동

별양로 12 래미안 슈르 310동. 흰 프레임과 옅은 옥색 유리, 발코니 은색 난간, 북서측 짙은 석재 기단과 세로로 이어지는 작은 창, 후면 중앙의 짙은 유리 띠와 가로창을 대조했다. 입구 양옆에 녹색 관목과 분홍·붉은 꽃을 반영했다. 두 날개 뒤쪽의 은백색 경사면과 양쪽 흰 옥탑, ㄴ자 밝은 패널을 표현했다. 인방의 금색 글자는 판독되지 않아 지도 동 번호 310만 추정 표기했다.

외곽과 높이 66.73m는 지도·대장 기준이다. 310동의 준공 입면도와 원본 평면도를 확보하지 못해 2~23층의 88세대를 각 층 네 구획으로 해석했다. 옅은 옥색과 회색·올리브색의 창, 밝은 블라인드는 관찰한 인상을 참고해 배치했다. 세대별 색과 개폐 방식, 난간 간격, 수목에 가린 1층, 동측 단부의 마감, 옥탑·경사면 치수와 설비 용도는 미확인이다. 흰 인방의 실제 문구와 브랜드 로고는 확인할 수 없었다.

[네이버 거리뷰 2026년 4월](https://map.naver.com/p?c=19.00,0,0,1,adh&p=__jKHek_T6mXzDYDz1n0dw,148,24,80,Float) · [카카오 로드뷰 2026년 6월](https://map.kakao.com/?panoid=1211729522&pan=353&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [주소 대조](https://juso.zzxxccvv.com/a/경기/과천시/별양로/12)

| Blender에서 본 모습 | 관찰 지점과 웹 모델 |
|---|---|
| [![과천대로에서 보이는 310동 남측 창과 양 날개](schur310.png)](schur310.png) | 과천대로에서 보이는 310동 남측 창과 양 날개 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_1952) |
| [![금색 동 번호와 입구 양옆의 낮은 관목](schur-entry.png)](schur-entry.png) | 금색 동 번호와 입구 양옆의 낮은 관목 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_1952&view=back) |
| [![북서측 석재, 흰 외벽과 중앙 유리 띠](schur-back.png)](schur-back.png) | 북서측 석재, 흰 외벽과 중앙 유리 띠 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_1952&view=back) |
| [![두 옥탑과 양쪽의 경사 금속 지붕](schur-roof.png)](schur-roof.png) | 두 옥탑과 양쪽의 경사 금속 지붕 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_1952&view=roof) |
| [![흰색 창틀과 세로 난간, 세대별 유리색 표현](schur-balcony.png)](schur-balcony.png) | 흰색 창틀과 세로 난간, 세대별 유리색 표현 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_1952) |

## 업무시설 5개 동과 중정

[공개 지도](https://gwacheon-3d.gabialeo523.chatgpt.site)에서 방향키로 이동하고 Q/E로 회전한다. R/F는 지도 기울기, Z/X는 확대·축소다. 아래 그림은 주변 건물을 포함해 Blender에서 렌더했다. 지하 깊이와 입면 세부 치수, 연결부의 높이, 일사 조건은 추정이다.

### Unreal Engine 보행 화면

![프리즘스퀘어에서 JW사옥으로 출발한 보행 화면](unreal-prism.png)

[프리즘스퀘어에서 JW사옥으로 걷기](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_12251&to=B_11711)

### 과천어반허브 · B_12292

희림건축의 낮·야간 외관과 중정 수직 사진, 건설스토리북의 내부 입면, 1층·지하 1~2층 분양 평면을 대조했다. 남측 모서리의 연속된 밝은 복합패널, 어두운 수평 통풍 그릴, 푸른 유리창과 중앙 후퇴부, 옥상 산책로를 표현했다. 중정은 1층 보행교 양쪽에 지하 2층까지 열리는 선큰과 원형 식재 3곳, 승강기와 계단을 두었다. 서쪽 주차장 입구와 지하 1층의 외곽 주차열 일부를 반영했다.

지도상 외곽과 건축물대장 최고 높이 30.95m를 유지한다. 동측 상가와 보도 사이의 경사는 30m 고도 자료에서 생긴 단차를 보완한 추정치다. 건설기사의 최고 높이 32.2m 및 건축면적 9,971.79㎡은 대장 높이나 지도 도형의 면적으로 대입하지 않았다. 창·그릴 수와 재질, 중정 좌표·계단·조경·지하 높이는 추정이다. 2022년 분양 평면은 현행 준공도와 다를 수 있다. 북측의 모든 점포와 주차면 수, 3개 지하층 전체 및 주차 동선의 통행 가능 여부는 확인하지 않았다. 1층과 지하 마당은 관찰용이다.

[입면 참고](https://heerim.com/en/project/project_view.php?idx=1022) · [네이버 위성지도](https://map.naver.com/p?c=14134803.949,4497511.159,18,0,0,1,dh) · [카카오 스카이뷰](https://map.kakao.com/?urlX=494490&urlY=1088468&map_type=TYPE_SKYVIEW&map_level=2) · [층별 평면도](https://remnant486.tistory.com/5624)

| Blender에서 본 모습 | 관찰 지점과 웹 모델 |
|---|---|
| [![남서 모서리의 밝은 수평 띠와 입면 굴곡](urbanhub.png)](urbanhub.png) | 남서 모서리의 밝은 수평 띠와 입면 굴곡 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12292) |
| [![지하 2층까지 열린 마당 두 곳과 연결 보행교](urbanhub-center.png)](urbanhub-center.png) | 지하 2층까지 열린 마당 두 곳과 연결 보행교 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12292&view=court) |
| [![계단, 지하 보행 공간, 원형 식재대](urbanhub-sunken.png)](urbanhub-sunken.png) | 계단, 지하 보행 공간, 원형 식재대 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12292&view=court) |
| [![중정의 1층 보행교와 상층 테라스](urbanhub-court.png)](urbanhub-court.png) | 중정의 1층 보행교와 상층 테라스 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12292&view=court) |
| [![동쪽 상가 창틀과 보도 접점](urbanhub-east.png)](urbanhub-east.png) | 동쪽 상가 창틀과 보도 접점 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12292) |

### JW사옥 · B_11711

과천대로7길 38의 11층 사옥을 JW 공식 전경과 정면 야간 사진으로 대조했다. 흰색 격자 17칸, 중앙 브리지 밑으로 들어간 공간과 차양을 단 유리 출입구, 흰 격자 위 긴 수평 틈, 상층 오른쪽의 파란 JW 글자, 동쪽 낮은 유리동을 구분했다. 북동쪽은 하층 스팬드럴 가로줄과 푸른 반사유리를 반영했다.

대장 최고 높이와 지도 바닥 외곽선을 보존했다. 돌처럼 보이는 밝은 격자의 정확한 재질, 저층 높이와 테라스 분리선, 후퇴 깊이, 유리 반사색, 간판 외곽·위치 및 부분적으로 가려진 뒤쪽의 창호 수는 추정이다. 2023년 게시 사진과 2026년 6월 로드뷰에 시차가 있다. 태양광 모듈 수는 보고서 기준이며 배열과 패널 치수는 항공영상에 맞춘 근사치다. 실내와 지하층, 실제 통행 여부는 확인하지 않았다.

[입면 참고](https://www.jw-pharma.co.kr/pharma/ko/prcenter/all_view.jsp?contentsCd=230612091027238DNMUR) · [네이버 위성지도](https://map.naver.com/p?c=14135121.470,4497068.430,18,0,0,1,dh) · [카카오 스카이뷰](https://map.kakao.com/?urlX=495121&urlY=1087591&map_type=TYPE_SKYVIEW&map_level=2) · [JW 연차보고서 18쪽](https://www.jw-bioscience.co.kr/download/2022%20JW%20Annual%20Report.pdf#page=18)

| Blender에서 본 모습 | 관찰 지점과 웹 모델 |
|---|---|
| [![JW 간판, 세로 격자, 주출입구와 동쪽 저층부](jw.png)](jw.png) | JW 간판, 세로 격자, 주출입구와 동쪽 저층부 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11711) |
| [![북동쪽 유리 입면과 테라스](jw-rear.png)](jw-rear.png) | 북동쪽 유리 입면과 테라스 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11711&view=back) |
| [![옥상 패널 252장, 실외기 두 줄과 낮은 동쪽 테라스](jw-array.png)](jw-array.png) | 옥상 패널 252장, 실외기 두 줄과 낮은 동쪽 테라스 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11711&view=roof) |

### 프리즘스퀘어1 · B_12251

프리즘스퀘어1. 북측에서 확인한 6층 두 동과 낮은 2층 유리 연결부를 분리했다. 서측의 밝은 반사 유리와 세로 핀, 검은 환기구, 1층 CU와 PARIS BAGUETTE를 반영했다. 북쪽에서 좌측은 2~3층 사이에, 우측은 4~5층 사이에 짙은 가로 띠가 보인다.

남동쪽 ㄱ자 부분은 항공영상상의 연속된 지붕 윤곽을 따랐다. 타워 사이의 간격 약 6.5m, 2층 연결부 높이와 창 모듈·환기구 간격, 상가 유리창 세부는 추정이다. 광장을 향한 면의 가려진 부분과 서측의 다른 검은 간판은 식별하지 못했다.

[입면 참고](https://map.kakao.com/?panoid=1211803609&pan=103&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [네이버 위성지도](https://map.naver.com/p?c=14135461.892,4497009.090,18,0,0,1,dh) · [카카오 스카이뷰](https://map.kakao.com/?urlX=495798&urlY=1087474&map_type=TYPE_SKYVIEW&map_level=2)

| Blender에서 본 모습 | 관찰 지점과 웹 모델 |
|---|---|
| [![프리즘스퀘어 1동 북쪽에서 본 두 타워와 저층 연결부](prism-one.png)](prism-one.png) | 프리즘스퀘어 1동 북쪽에서 본 두 타워와 저층 연결부 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12251) |
| [![1동 서쪽 CU와 파리바게뜨](prism-retail.png)](prism-retail.png) | 1동 서쪽 CU와 파리바게뜨 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12251) |

### 프리즘스퀘어2 · B_12252

프리즘스퀘어2. 남서쪽 두 14층 타워가 낮은 유리 로비에서 만난다. 3층 높이의 연결부, 세로 핀과 동측 검은 수평 띠 2개, 흰 원기둥을 반영했다. 잔디와 포장 광장의 흰 고리·서로 다른 높이의 아치, 하나은행·OLIVE YOUNG·STARBUCKS 표기와 서쪽 계단을 참고했다.

GIS 외곽의 북동쪽 꺾인 점을 따라 두 타워를 분리했다. 중앙 연결부와 후면 데크의 높이, 층별 띠와 세로 핀의 간격, 계단·상가 글자 크기, 조형물의 형태·위치·치수는 추정이다. 후면 창호는 관찰한 면을 참고했다. 2018년 설계 당선안의 15층과 준공 건물의 14층을 구분했다.

[입면 참고](https://map.kakao.com/?panoid=1211805019&pan=29&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [네이버 위성지도](https://map.naver.com/p?c=14135423.937,4496917.447,18,0,0,1,dh) · [카카오 스카이뷰](https://map.kakao.com/?urlX=495723&urlY=1087292&map_type=TYPE_SKYVIEW&map_level=2)

| Blender에서 본 모습 | 관찰 지점과 웹 모델 |
|---|---|
| [![2동 두 타워와 중앙 저층부](prism-two.png)](prism-two.png) | 2동 두 타워와 중앙 저층부 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12252) |
| [![2동 앞 광장과 조형물](prism-art.png)](prism-art.png) | 2동 앞 광장과 조형물 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12252) |
| [![2동 두 옥탑과 설비·녹지 구획](prism-two-roof.png)](prism-two-roof.png) | 2동 두 옥탑과 설비·녹지 구획 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12252&view=roof) |

### 메가존산학연센터 · B_12412

과천대로7길 74의 지상 6층 건물이다. 회사가 공개한 준공 후 사진에서 남측의 흰 MEGAZONE 글자와 검은 바탕의 산학연센터, 남서 모서리에서 높이가 엇갈리는 은색 세로 차양, AC 출입구의 회전문·유리 차양·계단을 확인했다. 서측에서 중정으로 이어지는 통로를 열고, 중정 쪽으로 물러난 최상층과 길쭉한 옥상 잔디를 구분했다. 남측의 긴 태양광 배열 뒤로 짧은 배열 두 곳을 각각 옥탑 위에 올렸다.

건축물대장 높이 36.62m와 지상 6층을 유지했다. 사전협의 자료의 계획 높이 47.5m는 적용하지 않았다. 상층 후퇴 위치와 높이, 통로 폭·천장고, AC 정문의 정확한 위치, 창호 반복 수와 색, 간판 폭·문자체, 옥탑 높이와 출입문·환기구·사다리 및 지붕 구역은 사진 기반 추정이다. 동쪽은 수목에 가리고 북면 전체는 확인하지 못해 인접한 모서리의 유리와 수평 띠를 이어 표현했다. 통로는 외관에서만 열리며 보행 충돌은 지도상 건물 외곽을 따른다.

[입면 참고](https://career.megazone.com/newmegazone) · [네이버 위성지도](https://map.naver.com/p?c=14135086.073,4497460.246,18,0,0,1,dh) · [카카오 스카이뷰](https://map.kakao.com/?urlX=495051&urlY=1088367&map_type=TYPE_SKYVIEW&map_level=2)

| Blender에서 본 모습 | 관찰 지점과 웹 모델 |
|---|---|
| [![남서쪽 상단 글자와 흰 차양](mega-front.png)](mega-front.png) | 남서쪽 상단 글자와 흰 차양 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12412) |
| [![서쪽 연결통로와 중정](mega-west.png)](mega-west.png) | 서쪽 연결통로와 중정 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12412) |
| [![AC 출입구의 유리문과 계단](mega-ac.png)](mega-ac.png) | AC 출입구의 유리문과 계단 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12412) |
| [![서측 잔디와 높이가 다른 남측 패널](mega-roof.png)](mega-roof.png) | 서측 잔디와 높이가 다른 남측 패널 · [열기](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12412&view=roof) |

## 이전에 보완한 21개 도형

[공개 3D 지도](https://gwacheon-3d.gabialeo523.chatgpt.site) · [스마트케이부터 걷기](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_11272&to=B_11853) · [영상 시점과 판독 기록](https://gwacheon-3d.gabialeo523.chatgpt.site/survey.html)

### Unreal Engine 보행 검증

![스마트케이에서 상상자이타워 방향으로 이동한 직후](unreal-smartk.png)

위 실행 화면은 스마트케이 맞은편 보도에서 건물을 향해 이동과 점프를 실행한 뒤의 시점이다. 표기된 경로는 시뮬레이션용이다.

### Blender 렌더 16장

[해안건축 준공 사진](https://www.haeahn.com/ko/project/detail.do?prjctSeq=3082)과 [공개된 층별 도면](https://petty987.tistory.com/210)을 참고해 한 도형 안의 A동과 B동, 저층 정원을 분리했다. [스마트케이](../../../../packages/gis/smartk-review.json) 저층부, [보리촌](../../../../packages/gis/bori-review.json)의 지붕 높이와 창 크기는 추정이다. 정크갤러리는 2026년 6월 카카오에 보인 북면을 반영했다. 샛말로 다섯 곳의 기존 건물은 현존 여부가 불분명하다.

| 렌더 | 관찰 대상과 비교 자료 |
| --- | --- |
| [![상상자이타워의 서로 다른 지붕 높이와 중앙 유리 채광부](sangsang-roofs.png)](sangsang-roofs.png) | 상상자이타워의 서로 다른 지붕 높이와 중앙 유리 채광부 · [모델](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11853&view=roof) · [네이버 위성](https://map.naver.com/p?c=14134897.992,4497348.721,18,0,0,1,dh) · [카카오 스카이뷰](https://map.kakao.com/?urlX=494677&urlY=1088146&map_type=TYPE_SKYVIEW&map_level=2) |
| [![서쪽 테라스와 곡선 계단](sangsang-terrace.png)](sangsang-terrace.png) | 서쪽 테라스와 곡선 계단 · [모델](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11853) · [외관 자료](https://m.haeahn.com/ko/project/detail.do?prjctSeq=3082) |
| [![남쪽 상부 간판과 사각 개구부](sangsang.png)](sangsang.png) | 남쪽 상부 간판과 사각 개구부 · [모델](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11853) · [외관 자료](https://m.haeahn.com/ko/project/detail.do?prjctSeq=3082) |
| [![스마트케이 A동의 베이지색 격자와 저층 유리벽](smartk.png)](smartk.png) | 스마트케이 A동의 베이지색 격자와 저층 유리벽 · [모델](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11272) · [외관 자료](https://map.kakao.com/?panoid=1211805063&pan=29&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) |
| [![입구 차양과 흰 두 줄 표기](smartk-entry.png)](smartk-entry.png) | 입구 차양과 흰 두 줄 표기 · [모델](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11272) · [외관 자료](https://map.kakao.com/?panoid=1211805063&pan=29&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) |
| [![파란 유리 후면과 낮은 동쪽 날개](smartk-rear.png)](smartk-rear.png) | 파란 유리 후면과 낮은 동쪽 날개 · [모델](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11272) · [외관 자료](https://map.kakao.com/?panoid=1211805063&pan=29&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) |
| [![가일로 10의 곡선 처마와 기둥 네 개](curve.png)](curve.png) | 가일로 10의 곡선 처마와 기둥 네 개 · [모델](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_445) · [네이버 거리뷰](https://map.naver.com/p?c=16.00,0,0,0,adh&p=KVMRtkuKct0qo-DPBqzKWg,13,1,90,0,0,Float) · [카카오 로드뷰](https://map.kakao.com/?panoid=1211805541&pan=15&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) |
| [![보리촌의 북서쪽 출입구와 꺾인 벽돌 입면](bori.png)](bori.png) | 보리촌의 북서쪽 출입구와 꺾인 벽돌 입면 · [모델](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_3550) · [외관 자료](https://breezehu.tistory.com/945) |
| [![보리촌 경사 지붕의 도머와 낮은 평지붕](bori-roof.png)](bori-roof.png) | 보리촌 경사 지붕의 도머와 낮은 평지붕 · [모델](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_3550&view=roof) · [네이버 위성](https://map.naver.com/p?c=14134560.015,4497332.938,18,0,0,1,dh) · [카카오 스카이뷰](https://map.kakao.com/?urlX=494005&urlY=1088115&map_type=TYPE_SKYVIEW&map_level=2) |
| [![가일1로 33-1 검은 반원형 음반과 접이문](junk-gallery.png)](junk-gallery.png) | 가일1로 33-1 검은 반원형 음반과 접이문 · [모델](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_10651) · [네이버 거리뷰](https://map.naver.com/p?c=16.00,0,0,0,adh&p=zmf-K9a3mF5ophpMETj6gw,180,1,90,0,0,Float) · [카카오 로드뷰](https://map.kakao.com/?panoid=1211805285&pan=184&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) |
| [![찬우물로 6-6 A동의 상호와 목재색 문](notting.png)](notting.png) | 찬우물로 6-6 A동의 상호와 목재색 문 · [모델](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11251) · [네이버 거리뷰](https://map.naver.com/p?c=16.00,0,0,0,adh&p=dXk0edhPRM6FS_j_qucOeA,32,14,90,0,0,Float) · [카카오 로드뷰](https://map.kakao.com/?panoid=1211801796&pan=22&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) |
| [![노팅힐 B동의 천창 다섯 쌍과 테라스](notting-roof.png)](notting-roof.png) | 노팅힐 B동의 천창 다섯 쌍과 테라스 · [모델](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11252&view=roof) · [네이버 위성](https://map.naver.com/p?c=14135990.729,4497578.410,18,0,0,1,dh) · [카카오 스카이뷰](https://map.kakao.com/?urlX=496850&urlY=1088601&map_type=TYPE_SKYVIEW&map_level=2) |
| [![가일1로 26·26-10 지붕 경사와 격자형 패널](west-roofs.png)](west-roofs.png) | 가일1로 26·26-10 지붕 경사와 격자형 패널 · [모델](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_419&view=roof) · [네이버 위성](https://map.naver.com/p?c=14135323.126,4497634.577,18,0,0,1,dh) · [카카오 스카이뷰](https://map.kakao.com/?urlX=495523&urlY=1088712&map_type=TYPE_SKYVIEW&map_level=2) |
| [![삼현로 53-85 패널 구역과 흰 옥탑](toll-roof.png)](toll-roof.png) | 삼현로 53-85 패널 구역과 흰 옥탑 · [모델](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_8144&view=roof) · [네이버 위성](https://map.naver.com/p?c=14134698.101,4497100.927,18,0,0,1,dh) · [카카오 스카이뷰](https://map.kakao.com/?urlX=494280&urlY=1087656&map_type=TYPE_SKYVIEW&map_level=2) |
| [![찬우물로 지붕 마감과 밝은 개구부 추정](chan-roof.png)](chan-roof.png) | 찬우물로 지붕 마감과 밝은 개구부 추정 · [모델](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_8125&view=roof) · [네이버 위성](https://map.naver.com/p?c=14135852.461,4497436.195,18,0,0,1,dh) · [카카오 스카이뷰](https://map.kakao.com/?urlX=496575&urlY=1088319&map_type=TYPE_SKYVIEW&map_level=2) |
| [![고속도로 덮개와 남은 수관의 경계](expressway.png)](expressway.png) | 고속도로 덮개와 남은 수관의 경계 · [모델](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11552) · [네이버 위성](https://map.naver.com/p?c=14135082.853,4496797.287,18,0,0,1,dh) · [카카오 스카이뷰](https://map.kakao.com/?urlX=495045&urlY=1087054&map_type=TYPE_SKYVIEW&map_level=2) |

## 이전 Unreal Engine 실행 화면 4장

![다원에서 과천시정보과학도서관으로 길 안내](unreal-aeho.png)

[웹에서 같은 구간 걷기](http://localhost:5173/?walk=B_13673&to=B_3171) · 첫 화면은 출발 지점에서 걸음 테스트를 진행한 뒤의 위치다. 아래 세 장은 이전 실행에서 확인한 장면이다.

![이노스피어 앞에서 펄어비스 방향을 안내하는 3인칭 화면](unreal-walk.png)

위 화면의 목적지는 펄어비스 홈 원이다. 상단 웹 링크는 가까운 RFHIC 사옥까지 시험하는 별도 경로다. 길 안내는 모형 내 이동용이며 실제 통행 가능 여부와 출입구는 확인하지 않았다.

| 도시 전체 | 이노스피어 앞 1인칭 |
| --- | --- |
| ![도시 전체](unreal-city.png) | ![이노스피어 앞 1인칭](unreal-eye.png) |

## Blender 추가 렌더 20장

네이버·카카오 영상은 해당 화면으로 연결한다. 식생과 기단의 일부는 지형 모델에서 추정했으며, 촬영점과 렌더 카메라는 서로 다르다. 아래 시점은 24개 도형을 추가로 검토하면서 만들었다.

### 과천시정보과학도서관

[AURUM 건축 사진·평면·단면](https://www.aurum.re.kr/Bits/BuildingDoc.aspx?mm=4&num=616&ss=1)과 [도서관 안내도](https://www.gclib.go.kr/lib/menu/10087/contents/40047/contents.do)를 대조했다. 거리에서 가려진 부분은 건축 도면과 공개 사진을 참고했다. 건축물대장 높이 28.2m 중 본채 지붕 20.8m는 추정이다. 북쪽 정원과 외부 계단 주변은 고도 격자의 끝에 있어 주변 도로와 건물이 생략된다.

| 렌더 | 대조할 부분과 관찰 자료 |
| --- | --- |
| [![전면 유리와 가로 관명, 옥상 보행로](library.png)](library.png) | 전면 유리와 가로 관명, 옥상 보행로 · [웹 모델](http://localhost:5173/?building=B_3171) · [위성지도](https://map.naver.com/p?c=14136430.665,4497636.144,18,0,0,1,dh) · [스카이뷰](https://map.kakao.com/?urlX=497724&urlY=1088715&map_type=TYPE_SKYVIEW&map_level=2) |
| [![북서쪽 계단과 세로 관명](library-stair.png)](library-stair.png) | 북서쪽 계단과 세로 관명 · [웹 모델](http://localhost:5173/?building=B_3171) · [위성지도](https://map.naver.com/p?c=14136430.665,4497636.144,18,0,0,1,dh) · [스카이뷰](https://map.kakao.com/?urlX=497724&urlY=1088715&map_type=TYPE_SKYVIEW&map_level=2) |
| [![북동쪽 개폐창과 둥근 저층 벽](library-rear.png)](library-rear.png) | 북동쪽 개폐창과 둥근 저층 벽 · [웹 모델](http://localhost:5173/?building=B_3171) · [위성지도](https://map.naver.com/p?c=14136430.665,4497636.144,18,0,0,1,dh) · [스카이뷰](https://map.kakao.com/?urlX=497724&urlY=1088715&map_type=TYPE_SKYVIEW&map_level=2) |
| [![큰 원형 채광부와 작은 관측 돔](library-roof.png)](library-roof.png) | 큰 원형 채광부와 작은 관측 돔 · [웹 모델](http://localhost:5173/?building=B_3171&view=roof) · [위성지도](https://map.naver.com/p?c=14136430.665,4497636.144,18,0,0,1,dh) · [스카이뷰](https://map.kakao.com/?urlX=497724&urlY=1088715&map_type=TYPE_SKYVIEW&map_level=2) |

### 상가와 업무시설

다원 1층은 [애호의 주소](https://aeho.imweb.me/about)를 대조했다. 만보성은 두 촬영월의 간판이 달라 2026년 6월 기준으로 표시한다. [디테크타워](https://www.dlenc.co.kr/m/acpt/constructionView.do?projectcode=180051)는 2층 테라스 높이를 9.2m로 추정했다. 실제 지하 1층인 [스퀘어가든](https://www.welfarehello.com/community/hometownNews/f756084f-fb22-431b-a33e-03a7afb96f7e)의 모형 바닥은 지형을 피해 지반에서 0.4m 위에 있다.

| 렌더 | 대조할 부분과 관찰 자료 |
| --- | --- |
| [![다원의 곡면 모서리, 밝은 벽돌과 적갈색 수직선](aeho.png)](aeho.png) | 다원의 곡면 모서리, 밝은 벽돌과 적갈색 수직선 · [웹 모델](http://localhost:5173/?building=B_13673) · [거리뷰 2026-04](https://map.naver.com/p?c=16.00,0,0,0,adh&p=EyZAfFSKX3ek5VgSc7zyRg,297,14,90,0,0,Float) · [로드뷰 2026-06](https://map.kakao.com/?panoid=1211807988&pan=290&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) |
| [![애호 두 줄 글자, 26번 표지, 유리블록과 출입문](aeho-detail.png)](aeho-detail.png) | 애호 두 줄 글자, 26번 표지, 유리블록과 출입문 · [웹 모델](http://localhost:5173/?building=B_13673) · [거리뷰 2026-04](https://map.naver.com/p?c=16.00,0,0,0,adh&p=EyZAfFSKX3ek5VgSc7zyRg,297,14,90,0,0,Float) · [로드뷰 2026-06](https://map.kakao.com/?panoid=1211807988&pan=290&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) |
| [![과천대로 155의 회색 벽과 만보성 상호](manbo.png)](manbo.png) | 과천대로 155의 회색 벽과 만보성 상호 · [웹 모델](http://localhost:5173/?building=B_3114) · [거리뷰 2026-04](https://map.naver.com/p?c=16.00,0,0,0,adh&p=AF472ArqMGX7zoWTaExxQg,313,2,90,0,0,Float) · [로드뷰 2026-06](https://map.kakao.com/?panoid=1211729315&pan=314&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) |
| [![디테크타워 두 주동과 낮은 수변 테라스](dtech-roof.png)](dtech-roof.png) | 디테크타워 두 주동과 낮은 수변 테라스 · [웹 모델](http://localhost:5173/?building=B_11551&view=roof) · [위성지도](https://map.naver.com/p?c=14135022.890,4496939.881,18,0,0,1,dh) · [스카이뷰](https://map.kakao.com/?urlX=494925&urlY=1087337&map_type=TYPE_SKYVIEW&map_level=2) |
| [![KOTITI 스퀘어가든과 서측 옥상 패널](kotiti-court.png)](kotiti-court.png) | KOTITI 스퀘어가든과 서측 옥상 패널 · [웹 모델](http://localhost:5173/?building=B_12091&view=roof) · [위성지도](https://map.naver.com/p?c=14134947.065,4497487.991,18,0,0,1,dh) · [스카이뷰](https://map.kakao.com/?urlX=494775&urlY=1088422&map_type=TYPE_SKYVIEW&map_level=2) |
| [![메가존 옥상의 ㄴ자 설비와 남측 패널 구역](mega-roof.png)](mega-roof.png) | 메가존 옥상의 ㄴ자 설비와 남측 패널 구역 · [웹 모델](http://localhost:5173/?building=B_12412&view=roof) · [위성지도](https://map.naver.com/p?c=14135086.073,4497460.246,18,0,0,1,dh) · [스카이뷰](https://map.kakao.com/?urlX=495051&urlY=1088367&map_type=TYPE_SKYVIEW&map_level=2) |
| [![상상자이타워의 꺾인 흰 격자와 남측 배열](retail-roof.png)](retail-roof.png) | 상상자이타워의 꺾인 흰 격자와 남측 배열 · [웹 모델](http://localhost:5173/?building=B_11853&view=roof) · [위성지도](https://map.naver.com/p?c=14134897.992,4497348.721,18,0,0,1,dh) · [스카이뷰](https://map.kakao.com/?urlX=494677&urlY=1088146&map_type=TYPE_SKYVIEW&map_level=2) |

### 학교·유치원

[학교별 공개 사진과 판독 한계](../../../../packages/gis/campus-review.json)를 확인할 수 있다. 지붕 설비 치수, 보이지 않는 벽의 반복 창과 색 순서는 추정이다.

| 렌더 | 대조할 부분과 관찰 자료 |
| --- | --- |
| [![과천토리유치원의 색 타일과 상부 명칭](tory.png)](tory.png) | 과천토리유치원의 색 타일과 상부 명칭 · [웹 모델](http://localhost:5173/?building=B_11751&view=recorded) · [로드뷰 2024-07](https://map.kakao.com/?panoid=1182604920&pan=116&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) |
| [![율목초중학교 남측 녹색 수직 핀과 양 날개](yulmok.png)](yulmok.png) | 율목초중학교 남측 녹색 수직 핀과 양 날개 · [웹 모델](http://localhost:5173/?building=B_12454&view=recorded) · [로드뷰 2026-06](https://map.kakao.com/?panoid=1211808692&pan=12&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) |
| [![율목초중학교의 두 중앙 배열과 동서쪽 별도 패널](yulmok-roof.png)](yulmok-roof.png) | 율목초중학교의 두 중앙 배열과 동서쪽 별도 패널 · [웹 모델](http://localhost:5173/?building=B_12454&view=roof) · [위성지도](https://map.naver.com/p?c=14135646.596,4496070.641,18,0,0,1,dh) · [스카이뷰](https://map.kakao.com/?urlX=496165&urlY=1085616&map_type=TYPE_SKYVIEW&map_level=2) |
| [![갈현초등학교 상층 벽돌과 창틀](galhyeon.png)](galhyeon.png) | 갈현초등학교 상층 벽돌과 창틀 · [웹 모델](http://localhost:5173/?building=B_11411&view=recorded) · [로드뷰 2026-06](https://map.kakao.com/?panoid=1211804817&pan=24&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) |

### 추가로 관찰한 거리

| 렌더 | 대조할 부분과 관찰 자료 |
| --- | --- |
| [![가일1로 26-8의 두 박공과 차고 위 난간](gail26.png)](gail26.png) | 가일1로 26-8의 두 박공과 차고 위 난간 · [웹 모델](http://localhost:5173/?building=B_3531) · [거리뷰 2026-04](https://map.naver.com/p?c=17.00,0,0,0,adh&p=HHqi6qszPIE9ez6fDeyl6w,167,8,90,0,0,Float) · [로드뷰 2026-06](https://map.kakao.com/?panoid=1211802564&pan=171&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) |
| [![가일로 15-17의 밝은 판재와 청록 박공](gail15.png)](gail15.png) | 가일로 15-17의 밝은 판재와 청록 박공 · [웹 모델](http://localhost:5173/?building=B_9854) · [거리뷰 2026-04](https://map.naver.com/p?c=17.00,0,0,0,adh&p=BFyvfN9OYfxDfIwhd8SR6w,90,8,90,0,0,Float) · [로드뷰 2026-06](https://map.kakao.com/?panoid=1211803236&pan=85&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) |
| [![가일1로 22의 돌출 유리 베란다](gail22.png)](gail22.png) | 가일1로 22의 돌출 유리 베란다 · [웹 모델](http://localhost:5173/?building=B_417) · [거리뷰 2026-04](https://map.naver.com/p?c=17.00,0,0,0,adh&p=uei5hNlzRSeaiTk_CRmpWg,115,8,90,0,0,Float) · [로드뷰 2026-06](https://map.kakao.com/?panoid=1211802544&pan=119&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) |
| [![찬우물로 34 하트스톤의 코너 창과 상부 테라스](heartstone.png)](heartstone.png) | 찬우물로 34 하트스톤의 코너 창과 상부 테라스 · [웹 모델](http://localhost:5173/?building=B_11052) · [거리뷰 2026-04](https://map.naver.com/p?c=17.00,0,0,0,adh&p=z3z8br-fT8PbIvKknDcJ-w,251,8,90,0,0,Float) · [로드뷰 2026-06](https://map.kakao.com/?panoid=1211801609&pan=256&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) |
| [![과천대로 163 A동의 파란색 후면 처마](roof-163.png)](roof-163.png) | 과천대로 163 A동의 파란색 후면 처마 · [웹 모델](http://localhost:5173/?building=B_3108&view=roof) · [위성지도](https://map.naver.com/p?c=14135849.834,4497304.333,18,0,0,1,dh) · [스카이뷰](https://map.kakao.com/?urlX=496570&urlY=1088058&map_type=TYPE_SKYVIEW&map_level=2) |

## Blender 기존 렌더 29장

촬영 당시 보이는 외벽과 지붕을 참고했다. 항공사진의 패널 수와 설비 높이, 그늘이나 이웃 건물에 가린 면, 수목과 간판 치수는 추정이다. 장면마다 조명과 제작 시점이 달라 최신 편집본과 일부 차이가 있다.

### 이노스피어와 RFHIC

RFHIC 본관의 대장 높이는 60.95m다. 서쪽 상가동과 연결부 높이 12.4m는 준공 사진을 참고해 추정했다.

| 장면 | 대조할 부분 |
| --- | --- |
| [![이노스피어 동쪽 흰색 차양과 상층 세로 핀](inno.png)](inno.png) | [이노스피어](http://localhost:5173/?building=B_13192) · [거리뷰](https://map.naver.com/p?c=16.00,0,0,0,adh&p=UbAcHAmYfDVb33qWP2d34g,268,25,90,0,0,Float) · [로드뷰](https://map.kakao.com/?panoid=1211805799&pan=263&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)<br>동쪽 흰색 차양과 상층 세로 핀 |
| [![이노스피어 경사 기둥, 입체 문자와 화단](entrance.png)](entrance.png) | [이노스피어](http://localhost:5173/?building=B_13192) · [거리뷰](https://map.naver.com/p?c=16.00,0,0,0,adh&p=UbAcHAmYfDVb33qWP2d34g,268,25,90,0,0,Float)<br>경사 기둥, 입체 문자와 화단 |
| [![이노스피어 남동쪽 H 표시와 서편 테라스](inno-roof.png)](inno-roof.png) | [이노스피어](http://localhost:5173/?building=B_13192&view=roof) · [위성](https://map.naver.com/p?c=14136525.084,4497009.517,18,0,0,1,dh) · [스카이뷰](https://map.kakao.com/?urlX=497912&urlY=1087474&map_type=TYPE_SKYVIEW&map_level=2)<br>남동쪽 H 표시와 서편 테라스 |
| [![RFHIC 과천사옥 본관의 접힌 창틀과 서쪽 저층동](rfhic-west.png)](rfhic-west.png) | [RFHIC 과천사옥](http://localhost:5173/?building=B_12307) · [설계사](https://www.nowarch.com/works/view?cate_id=2&idx=199&return_url=%2Fworks%2Flist%2F2) · [위성](https://map.naver.com/p?c=14136518.055,4497090.548,18,0,0,1,dh)<br>본관의 접힌 창틀과 서쪽 저층동 |
| [![RFHIC 과천사옥 옥상 화단과 설비 사이 통로](rfhic-garden.png)](rfhic-garden.png) | [RFHIC 과천사옥](http://localhost:5173/?building=B_12307&view=roof) · [설계사](https://www.nowarch.com/works/view?cate_id=2&idx=199&return_url=%2Fworks%2Flist%2F2) · [스카이뷰](https://map.kakao.com/?urlX=497898&urlY=1087635&map_type=TYPE_SKYVIEW&map_level=2)<br>옥상 화단과 설비 사이 통로 |
| [![RFHIC 과천사옥 북측 유리 로비와 GS25 간판](rfhic.png)](rfhic.png) | [RFHIC 과천사옥](http://localhost:5173/?building=B_12307&view=recorded) · [로드뷰](https://map.kakao.com/?panoid=1211805753&pan=182&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)<br>북측 유리 로비와 GS25 간판 |

### 업무·연구시설

| 장면 | 대조할 부분 |
| --- | --- |
| [![가비아 앳 남측 물결형 차양과 글자](gabia.png)](gabia.png) | [가비아 앳](http://localhost:5173/?building=B_12873) · [설계사](https://www.haeahn.com/en/project/detail.do?prjctSeq=3198)<br>남측 물결형 차양과 글자 |
| [![가비아 앳 북쪽 별동 세로 패널과 동쪽 환기구](gabia-rear.png)](gabia-rear.png) | [가비아 앳](http://localhost:5173/?building=B_12873&view=back) · [북측](https://map.kakao.com/?panoid=1211805308&pan=203&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [동측](https://map.kakao.com/?panoid=1211805326&pan=226&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)<br>북쪽 별동 세로 패널과 동쪽 환기구 |
| [![펄어비스 홈 원 북서측 물결 모양의 세로 차양](pearl-road.png)](pearl-road.png) | [펄어비스 홈 원](http://localhost:5173/?building=B_11211&view=recorded) · [로드뷰](https://map.kakao.com/?panoid=1211808668&pan=187&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [공식 사진](https://www.pearlabyss.com/ko-kr/Board/Detail?_boardNo=12798)<br>북서측 물결 모양의 세로 차양 |
| [![펄어비스 홈 원 중앙 옥탑과 팬 네 묶음](pearl.png)](pearl.png) | [펄어비스 홈 원](http://localhost:5173/?building=B_11211&view=roof) · [위성](https://map.naver.com/p?c=14135750.456,4495914.508,18,0,0,1,dh) · [스카이뷰](https://map.kakao.com/?urlX=496372&urlY=1085306&map_type=TYPE_SKYVIEW&map_level=2)<br>중앙 옥탑과 팬 네 묶음 |
| [![KOTITI 오로라스퀘어 북쪽 흰색 차양과 청록색 안쪽 면](kotiti.png)](kotiti.png) | [KOTITI 오로라스퀘어](http://localhost:5173/?building=B_12091&view=recorded) · [로드뷰](https://map.kakao.com/?panoid=1211802621&pan=185&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)<br>북쪽 흰색 차양과 청록색 안쪽 면 |
| [![지에프알앤디 주변 북서 업무지구의 지붕별 패널 배치](northwest.png)](northwest.png) | [지에프알앤디 주변](http://localhost:5173/?building=B_13454&view=roof) · [위성](https://map.naver.com/p?c=14135136.254,4497317.199,18,0,0,1,dh) · [스카이뷰](https://map.kakao.com/?urlX=495151&urlY=1088084&map_type=TYPE_SKYVIEW&map_level=2)<br>북서 업무지구의 지붕별 패널 배치 |
| [![펜타원 C동 주변 업무동의 팬과 서쪽 주거동의 패널](penta.png)](penta.png) | [펜타원 C동 주변](http://localhost:5173/?building=B_12394&view=roof) · [위성](https://map.naver.com/p?c=14136558.583,4497307.504,18,0,0,1,dh) · [스카이뷰](https://map.kakao.com/?urlX=497979&urlY=1088064&map_type=TYPE_SKYVIEW&map_level=2) · [설계사](https://www.kunwon.com/board/perform.read.php?BBS_GUBUN=1&BBS_IDX=535&SC_LOCAL=&SC_LP=&SC_SUPPLY=&SC_YEAR=&SC_word=&page=1)<br>업무동의 팬과 서쪽 주거동의 패널 |

### 근린시설과 상가

| 장면 | 대조할 부분 |
| --- | --- |
| [![과천행복어울림센터 백색 판재와 긴 환기창, 벽면의 시설명](community.png)](community.png) | [과천행복어울림센터](http://localhost:5173/?building=B_12095&view=recorded) · [로드뷰](https://map.kakao.com/?panoid=1211808766&pan=207&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)<br>백색 판재와 긴 환기창, 벽면의 시설명 |
| [![디엠 THE M 글자와 CU, 등촌샤브칼국수](the-m.png)](the-m.png) | [디엠](http://localhost:5173/?building=B_12651&view=recorded) · [로드뷰](https://map.kakao.com/?panoid=1211803450&pan=170&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)<br>THE M 글자와 CU, 등촌샤브칼국수 |
| [![DX타워 흰 격자와 거북재한의원 간판](dx.png)](dx.png) | [DX타워](http://localhost:5173/?building=B_12851&view=recorded) · [로드뷰](https://map.kakao.com/?panoid=1211802847&pan=178&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)<br>흰 격자와 거북재한의원 간판 |
| [![과천 아이플렉스 막힌 판재 벽과 유색 세로선](iplex.png)](iplex.png) | [과천 아이플렉스](http://localhost:5173/?building=B_13171&view=recorded) · [로드뷰](https://map.kakao.com/?panoid=1211803997&pan=146&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)<br>막힌 판재 벽과 유색 세로선 |
| [![제이드자이 근린생활시설 1층 점포 간판과 차양](jade-road.png)](jade-road.png) | [제이드자이 근린생활시설](http://localhost:5173/?building=B_10879&view=recorded) · [로드뷰](https://map.kakao.com/?panoid=1211808699&pan=173&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)<br>1층 점포 간판과 차양 |
| [![갈현파크뷰 벽돌 배색과 금색 표찰](park.png)](park.png) | [갈현파크뷰](http://localhost:5173/?building=B_12096) · [거리뷰](https://map.naver.com/p?c=16.00,0,0,0,adh&p=Y9ciGq964KeEcTpuHTqaAg,201,15,90,0,0,Float) · [로드뷰](https://map.kakao.com/?panoid=1211808112&pan=198&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)<br>벽돌 배색과 금색 표찰 |
| [![목하 1층 보라색 간판과 창호](shop.png)](shop.png) | [목하](http://localhost:5173/?building=B_12473) · [거리뷰](https://map.naver.com/p?c=16.00,0,0,0,adh&p=wVIlip070frnnSxd3hlhvg,208,12,90,0,0,Float) · [로드뷰](https://map.kakao.com/?panoid=1211808043&pan=221&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)<br>1층 보라색 간판과 창호 |
| [![돈우리가든 구리안로 149의 열린 2층 테라스와 난간](terrace.png)](terrace.png) | [돈우리가든](http://localhost:5173/?building=B_6359) · [거리뷰](https://map.naver.com/p?c=16.00,0,0,0,adh&p=YIeg3mw2wy3PpYY-mE6f8g,90,2,90,0,0,Float) · [로드뷰](https://map.kakao.com/?panoid=1211805842&pan=95&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)<br>구리안로 149의 열린 2층 테라스와 난간 |

### 주거동과 지구 조망

리오포레 306동과 린파밀리에 803동은 지붕을 항공사진으로 대조했다. 외벽은 각각 같은 단지의 307동과 804동을 참고했다.

| 장면 | 대조할 부분 |
| --- | --- |
| [![오르투스 102동 주변 대각선 방향으로 나뉜 패널 구역](ortus.png)](ortus.png) | [오르투스 102동 주변](http://localhost:5173/?building=B_11934&view=roof) · [위성](https://map.naver.com/p?c=14136124.945,4497385.776,18,0,0,1,dh) · [스카이뷰](https://map.kakao.com/?urlX=497117&urlY=1088219&map_type=TYPE_SKYVIEW&map_level=2)<br>대각선 방향으로 나뉜 패널 구역 |
| [![리오포레 306동 주변 남쪽 가로 띠와 서쪽 날개의 짧은 패널](rio.png)](rio.png) | [리오포레 306동 주변](http://localhost:5173/?building=B_12462&view=roof) · [위성](https://map.naver.com/p?c=14136364.653,4497003.891,18,0,0,1,dh) · [스카이뷰](https://map.kakao.com/?urlX=497593&urlY=1087463&map_type=TYPE_SKYVIEW&map_level=2)<br>남쪽 가로 띠와 서쪽 날개의 짧은 패널 |
| [![리오포레 307동 북측 코어와 흰색 벽의 동 번호](rio-road.png)](rio-road.png) | [리오포레 307동](http://localhost:5173/?building=B_12463&view=recorded) · [로드뷰](https://map.kakao.com/?panoid=1211805710&pan=181&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)<br>북측 코어와 흰색 벽의 동 번호 |
| [![라비엔오 405동 주변 ㄴ자 지붕 양쪽의 흰 격자 구조](lav.png)](lav.png) | [라비엔오 405동 주변](http://localhost:5173/?building=B_10817&view=roof) · [위성](https://map.naver.com/p?c=14135674.358,4496902.384,18,0,0,1,dh) · [스카이뷰](https://map.kakao.com/?urlX=496221&urlY=1087262&map_type=TYPE_SKYVIEW&map_level=2)<br>ㄴ자 지붕 양쪽의 흰 격자 구조 |
| [![라비엔오 406동 엇갈린 중간 테라스와 난간](lav-road.png)](lav-road.png) | [라비엔오 406동](http://localhost:5173/?building=B_10821&view=recorded) · [로드뷰](https://map.kakao.com/?panoid=1211728400&pan=154&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)<br>엇갈린 중간 테라스와 난간 |
| [![린파밀리에 803동 주변 서쪽 날개의 패널 두 묶음](lin.png)](lin.png) | [린파밀리에 803동 주변](http://localhost:5173/?building=B_12674&view=roof) · [위성](https://map.naver.com/p?c=14135494.712,4496257.017,18,0,0,1,dh) · [스카이뷰](https://map.kakao.com/?urlX=495863&urlY=1085985&map_type=TYPE_SKYVIEW&map_level=2)<br>서쪽 날개의 패널 두 묶음 |
| [![린파밀리에 804동 진회색 계단실과 백색 세로 프레임](lin-road.png)](lin-road.png) | [린파밀리에 804동](http://localhost:5173/?building=B_12675&view=recorded) · [로드뷰](https://map.kakao.com/?panoid=1211729090&pan=148&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)<br>진회색 계단실과 백색 세로 프레임 |
| [![지구 일부 조망 주거동, 업무지구와 도로의 상대적 위치](district.png)](district.png) | [도시 일부](http://localhost:5173/) · [과천시 건물 외곽선](https://www.data.go.kr/data/15146680/fileData.do)<br>주거동, 업무지구와 도로의 상대적 위치 |
