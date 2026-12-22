# 업무시설과 상가 8개 동의 통합 사본

2026년 12월 16일에 확인한 로컬 작업본이다. [공개판 v13](https://gwacheon-3d.gabialeo523.chatgpt.site/)의 도시 사본에 검수를 통과한 8개 동만 옮겼다. 보류한 두 동의 수정 사본과 다른 제작 대기 건물은 여기에 포함되지 않는다.

[통합 Blender 사본](../../../generated/20261216-next-r6-8/reviewed.blend) · [도시 GLB](../../../generated/20261216-next-r6-8/packages/assets/Gwacheon.glb) · [언리얼용 FBX](../../../generated/20261216-next-r6-8/packages/assets/Gwacheon.fbx) · [371개 개별 편집 파일과 재질](../../../generated/20261216-next-r6-8/preview-01/packages/assets/Gwacheon-buildings.zip)

## 통합 검증

- [지도·건물·보행 대조](../../../generated/20261216-next-r6-8/recheck-01/compare.log)에서 435개 도형의 위치와 높이, 비대상 9,742개 노드의 삼각형 5,665,481개를 확인했다. 보행 장애물 19개를 반영했다.
- [첫 검사](../../../generated/20261216-next-r6-8/05-compare.log)는 다온빌리지 4층 수직벽도 지붕 경사면에 포함해 중단됐다. 위로 향한 면의 수평 투영과 경사를 함께 검사하도록 고친 뒤 [동일 파일의 재검사](../../../generated/20261216-next-r6-8/recheck-01/manifest.json)를 통과했다. 최초 로그와 판정은 그대로 보관했다.
- [371개 사본](../../../generated/20261216-next-r6-8/preview-01/02-blender-check.log)을 Blender에서 다시 열었다. [로컬 Workers](../../../generated/20261216-next-r6-8/preview-01/06-worker.log)에서 압축한 격자를 2,635,000바이트로 복원하고 13개 도시 파일을 합쳐 SHA-256을 검증했다. [경로 검사](../../../generated/20261216-next-r6-8/preview-01/08-routes.log)는 435개 목적지와 참조 위치 4,225쌍을 다뤘다.
- [Unreal 입력 검사](../../../generated/20261216-next-r6-8/preview-01/unreal-stage.json)에서 FBX·표면 재질·수목·보행 자료를 대조했다. 편집기 재임포트와 Metal 실행은 남아 있다. [이전 임포트의 디스크 사용 기록](../south-v13/ue-storage.md)을 참고한다.
- 출발 화면에서 보인 거리는 모형의 안내값이다. 전 구간을 걸어 잰 실측 거리가 아니다. 아래 링크는 이 컴퓨터에서 해당 미리보기 서버가 실행 중일 때 열린다.

| 출발점 | 도착점 | 출발 직후 안내 | 사본 |
| --- | --- | ---: | --- |
| [소호프라자](http://127.0.0.1:4286/?walk=B_13072&to=B_13671) | 과천대로12길 55 | 937m | [편집용](../../../review-queue/20261216-next/r6/B_13072.blend) |
| [과천 어반프라자](http://127.0.0.1:4286/?walk=B_12211&to=B_13072) | 소호프라자 | 171m | [편집용](../../../review-queue/20261216-next/r6/B_12211.blend) |
| [과천대로12길 55](http://127.0.0.1:4286/?walk=B_13671&to=B_12456) | 다온빌리지 | 952m | [편집용](../../../review-queue/20261216-next/r6/B_13671.blend) |
| [다온빌리지](http://127.0.0.1:4286/?walk=B_12456&to=B_12211) | 과천 어반프라자 | 118m | [편집용](../../../review-queue/20261216-next/r6/B_12456.blend) |
| [비상교육 ground V](http://127.0.0.1:4286/?walk=B_12092&to=B_12551) | 크리에이션타워 | 1.65km | [편집용](../../../review-queue/20261216-next/r6/B_12092.blend) |
| [크리에이션타워](http://127.0.0.1:4286/?walk=B_12551&to=B_13171) | 과천 아이플렉스 | 577m | [편집용](../../../review-queue/20261216-next/r6/B_12551.blend) |
| [과천 아이플렉스](http://127.0.0.1:4286/?walk=B_13171&to=B_12151) | 케이사인 | 583m | [편집용](../../../review-queue/20261216-next/r6/B_13171.blend) |
| [케이사인](http://127.0.0.1:4286/?walk=B_12151&to=B_12456) | 다온빌리지 | 854m | [편집용](../../../review-queue/20261216-next/r6/B_12151.blend) |

## Blender 대조 화면

건물별 검수에 사용한 대표 구도다. 아래 번호로 다른 방향과 보행 눈높이, 가려진 부분을 확인할 수 있다. 케이사인 간판의 근접 구도에서는 카메라에 닿은 수관을 제외했다. 보행 화면에서는 가로수가 간판 일부를 가린다.

### 소호프라자

![소호프라자 외관](../../../review-queue/20261216-next/r6/renders/B_13072/soho-rear-sign.png)

r6 사본으로 정면의 2층 연속창·상부 금속 핀, 동면 3층 오른쪽 창, 후면 부동산 상호·진입 차단봉과 계단, 옥상을 6구도로 재검했다. 네이버 4월 및 카카오 6월 1211808212·1211808010 관찰 기록에 맞고 앞쪽 간판의 판독 불가 글자와 임시 광고 및 식별 불가 옥상 설비는 보류했다. 경사로와 실내 진입은 미구현이다.

전체 구도  [1](../../../review-queue/20261216-next/r6/renders/B_13072/soho-bar.png) · [2](../../../review-queue/20261216-next/r6/renders/B_13072/soho-east.png) · [3](../../../review-queue/20261216-next/r6/renders/B_13072/soho-glass.png) · [4](../../../review-queue/20261216-next/r6/renders/B_13072/soho-rear-sign.png) · [5](../../../review-queue/20261216-next/r6/renders/B_13072/soho-roof.png) · [6](../../../review-queue/20261216-next/r6/renders/B_13072/soho-upper.png)

### 과천 어반프라자

![과천 어반프라자 외관](../../../review-queue/20261216-next/r6/renders/B_12211/urban-corner.png)

r6 코너와 상단, 약국 출입구와 건너편 신호등, 동쪽 통로·후면 금속틀·차양과 옥상을 7구도에서 재검했다. 카카오 6월 1211808242·1211808136의 고정창 필름, 모서리 돌출부, 뒷면 매장 유리와 11월 3일 공개 사진의 REON FIT PT·파워점핑줄넘기 표기를 대조했다. 임대·미판독 상호 및 가려진 설비는 보류하고 내부 진입은 제외한다.

전체 구도  [1](../../../review-queue/20261216-next/r6/renders/B_12211/urban-corner.png) · [2](../../../review-queue/20261216-next/r6/renders/B_12211/urban-rear-high.png) · [3](../../../review-queue/20261216-next/r6/renders/B_12211/urban-roof.png) · [4](../../../review-queue/20261216-next/r6/renders/B_12211/urban-shop-east.png) · [5](../../../review-queue/20261216-next/r6/renders/B_12211/urban-shop-passage.png) · [6](../../../review-queue/20261216-next/r6/renders/B_12211/urban-shop-pink.png) · [7](../../../review-queue/20261216-next/r6/renders/B_12211/urban-shop.png)

### 과천대로12길 55

![과천대로12길 55 외관](../../../review-queue/20261216-next/r6/renders/B_13671/lane55-street.png)

r6 정면·문턱·오른쪽 상층·후면·옥상 등 6구도에서 수정 확인. 2026년 4월 네이버 3K5H_dQeJeSIBTKwzJTP-g와 6월 카카오 1211805679 352°에서 보이는 가로틀, 문 두 곳과 오른쪽 넓은 기둥, 막음판·테라스 유리를 대조했다. 배수관이 창에서 분리됐다. 간판 문구는 보류하고, 위성에서 확인하기 어려운 평지붕과 측후면·배관은 추정이다. 기단 높이와 경사면 접지는 이관 수치검사를 별도로 한다.

전체 구도  [1](../../../review-queue/20261216-next/r6/renders/B_13671/lane12-55.png) · [2](../../../review-queue/20261216-next/r6/renders/B_13671/lane55-doors.png) · [3](../../../review-queue/20261216-next/r6/renders/B_13671/lane55-rear.png) · [4](../../../review-queue/20261216-next/r6/renders/B_13671/lane55-roof.png) · [5](../../../review-queue/20261216-next/r6/renders/B_13671/lane55-street.png) · [6](../../../review-queue/20261216-next/r6/renders/B_13671/lane55-terrace.png)

### 다온빌리지

![다온빌리지 외관](../../../review-queue/20261216-next/r6/renders/B_12456/daon-cafe.png)

r6 7개 구도에서 과천대로6마길 9의 남측 열린 창 3개, 차양, 원형등, 카페 영문 간판, 좌석과 데크, 중앙 장식 난간을 4월 네이버와 6월 카카오 1211807790에 대조했다. 1211807792의 우측 검정 출입부와 긴 무창벽·배관·돌출창·실외기, 위성의 장축 방향을 확인했다. 북측 창과 지붕 단차·토대 높이·가구 위치는 추정이다. 테이블 범위는 통합 때 보행을 재검한다.

전체 구도  [1](../../../review-queue/20261216-next/r6/renders/B_12456/daon-cafe.png) · [2](../../../review-queue/20261216-next/r6/renders/B_12456/daon-entrance.png) · [3](../../../review-queue/20261216-next/r6/renders/B_12456/daon-rear.png) · [4](../../../review-queue/20261216-next/r6/renders/B_12456/daon-roof.png) · [5](../../../review-queue/20261216-next/r6/renders/B_12456/daon-service.png) · [6](../../../review-queue/20261216-next/r6/renders/B_12456/daon-side.png) · [7](../../../review-queue/20261216-next/r6/renders/B_12456/daon-walk.png)

### 비상교육 ground V

![비상교육 ground V 외관](../../../review-queue/20261216-next/r6/renders/B_12092/ground-v-front.png)

r6 과천대로2길 54의 전경·경사 구조·기둥과 출입구·옆면·후면·옥상을 7구도로 대조했다. 5월 네이버 nAK4fUzXevphZSumlpMGhQ 134°·152°·138°의 수직판과 휜 상단 Visang, 6월 카카오 1211808668 94°의 하부 ground V와 난간·계단·금색 하부를 확인했다. 옥상 기존 일곱 구역을 유지했다. 선큰·경사로·층높이와 뒤쪽 창 및 금색 격자의 간격은 추정이며 외부 계단 위로 길을 안내하지 않는다.

전체 구도  [1](../../../review-queue/20261216-next/r6/renders/B_12092/ground-v-back.png) · [2](../../../review-queue/20261216-next/r6/renders/B_12092/ground-v-entrance.png) · [3](../../../review-queue/20261216-next/r6/renders/B_12092/ground-v-front.png) · [4](../../../review-queue/20261216-next/r6/renders/B_12092/ground-v-roof.png) · [5](../../../review-queue/20261216-next/r6/renders/B_12092/ground-v-round.png) · [6](../../../review-queue/20261216-next/r6/renders/B_12092/ground-v-soffit.png) · [7](../../../review-queue/20261216-next/r6/renders/B_12092/ground-v-wing.png)

### 크리에이션타워

![크리에이션타워 외관](../../../review-queue/20261216-next/r6/renders/B_12551/creation-west.png)

r6 서측 곡면 9칸과 상단 CREATION TOWER, 주차 입출구의 OUT·P·IN, 측면·후면·옥상과 북쪽 PASCUCCI를 7개 유효 구도로 확인했다. 에이스건설 의뢰 준공 사진의 상단 띠와 프레임을 비교했다. 북쪽 간판은 기존 6월 거리 판독 메시를 유지한다. 위성지도의 패널 배치와 기존 6개 구역은 세부 열수가 다르므로 이번 승인은 서측과 남측 입면에 한한다. 옥상 구획·동측 추정 면의 추가 세부는 보류한다.

전체 구도  [1](../../../review-queue/20261216-next/r6/renders/B_12551/creation-back.png) · [2](../../../review-queue/20261216-next/r6/renders/B_12551/creation-coffee.png) · [3](../../../review-queue/20261216-next/r6/renders/B_12551/creation-door.png) · [4](../../../review-queue/20261216-next/r6/renders/B_12551/creation-garage.png) · [5](../../../review-queue/20261216-next/r6/renders/B_12551/creation-roof.png) · [6](../../../review-queue/20261216-next/r6/renders/B_12551/creation-south.png) · [7](../../../review-queue/20261216-next/r6/renders/B_12551/creation-west.png)

### 과천 아이플렉스

![과천 아이플렉스 외관](../../../review-queue/20261216-next/r6/renders/B_13171/iplex-mark.png)

r6 남동 모서리 P·상층 영문·상가 및 주차장·북측과 후면·옥상 7개 구도 대조. 2026년 6월 카카오 1211729125, 1211729140, 1211803794, 1211803997에서 4개 층의 세로판 및 색 띠와 환기구, 상층의 파란 띠창, 입구와 진료 항목을 확인했다. 수관에 가리는 문 일부와 보강대·환기구의 정확한 깊이, 북측 개구부와 현재 영업 중인 상호는 미확인이다. 내부 통행은 제외한다.

전체 구도  [1](../../../review-queue/20261216-next/r6/renders/B_13171/iplex-back.png) · [2](../../../review-queue/20261216-next/r6/renders/B_13171/iplex-corner.png) · [3](../../../review-queue/20261216-next/r6/renders/B_13171/iplex-doors.png) · [4](../../../review-queue/20261216-next/r6/renders/B_13171/iplex-east.png) · [5](../../../review-queue/20261216-next/r6/renders/B_13171/iplex-mark.png) · [6](../../../review-queue/20261216-next/r6/renders/B_13171/iplex-roof.png) · [7](../../../review-queue/20261216-next/r6/renders/B_13171/iplex-south.png)

### 케이사인

![케이사인 외관](../../../review-queue/20261216-next/r6/renders/B_12151/ksign-detail.png)

r6 동·북·남측과 옥상, 캐노피·회전문·표지 등 12구도에서 6월 카카오 1211805385, 1211803413, 1211802855 대조. 북측 흰 주차구와 난간, 남쪽의 어두운 사각 유리, 동쪽의 장식과 입구를 확인했다. 가로수 104785를 유지해 여러 각도에서 글자가 가린다. ksign-detail은 카메라에 걸친 수관 한 개를 주시선에서 제외한 검사용 근접 컷이다. 수관 접촉, 부지 서측, 실내와 회전문 통과 여부는 미확인이다.

전체 구도  [1](../../../review-queue/20261216-next/r6/renders/B_12151/B_12151-1.png) · [2](../../../review-queue/20261216-next/r6/renders/B_12151/B_12151-2.png) · [3](../../../review-queue/20261216-next/r6/renders/B_12151/B_12151-3.png) · [4](../../../review-queue/20261216-next/r6/renders/B_12151/B_12151-4.png) · [5](../../../review-queue/20261216-next/r6/renders/B_12151/ksign-canopy.png) · [6](../../../review-queue/20261216-next/r6/renders/B_12151/ksign-close.png) · [7](../../../review-queue/20261216-next/r6/renders/B_12151/ksign-detail.png) · [8](../../../review-queue/20261216-next/r6/renders/B_12151/ksign-entry.png) · [9](../../../review-queue/20261216-next/r6/renders/B_12151/ksign-letters.png) · [10](../../../review-queue/20261216-next/r6/renders/B_12151/ksign-north.png) · [11](../../../review-queue/20261216-next/r6/renders/B_12151/ksign-roof.png) · [12](../../../review-queue/20261216-next/r6/renders/B_12151/ksign-tower.png)

## 수정 후 재검할 두 동

아래는 기존 판정과 분리한 부분 수정 사본이다. 다음 정식 검수 버전에서 기단·간판·전체 시점·보행 영향을 재검한다.

### [지에프알앤디 수정 사본](../../../review-queue/20261216-next/refinements/trial-01/copies/B_13454.blend)

주차장 위 석판을 6칸 유리와 얇은 금속 프레임으로 교체했다.

![지에프알앤디 보완 외관](../../../review-queue/20261216-next/refinements/trial-01/copies/renders/B_13454/gf-garage.png)

[1](../../../review-queue/20261216-next/refinements/trial-01/copies/renders/B_13454/gf-entry.png) · [2](../../../review-queue/20261216-next/refinements/trial-01/copies/renders/B_13454/gf-garage.png) · [3](../../../review-queue/20261216-next/refinements/trial-01/copies/renders/B_13454/gf-tower.png)

### [과천E타워 수정 사본](../../../review-queue/20261216-next/refinements/trial-01/copies/B_12732.blend)

현장 사진에서 확인한 102호의 흰색 minimale 양면 간판과 검은 격자창을 추가했다. 차량 출구 위치와 서측 입구의 글자 대비는 추가 대조가 필요하다.

![과천E타워 보완 외관](../../../review-queue/20261216-next/refinements/trial-01/copies/renders/B_12732/etower-102-corner.png)

[1](../../../review-queue/20261216-next/refinements/trial-01/copies/renders/B_12732/B_12732-1.png) · [2](../../../review-queue/20261216-next/refinements/trial-01/copies/renders/B_12732/etower-102-corner.png) · [3](../../../review-queue/20261216-next/refinements/trial-01/copies/renders/B_12732/etower-102-north.png) · [4](../../../review-queue/20261216-next/refinements/trial-01/copies/renders/B_12732/etower-102-west.png)

[자료와 해시](candidate.json) · [전체 대기열](../../../review-queue/README.md) · [후속 현장 판독](../../../../../packages/gis/office-followup-review.json)
