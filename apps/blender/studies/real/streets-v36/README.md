# 전체 지도에서 걷기와 버스 추적 · v36

[전체 지도](https://gwacheon-3d.gabialeo523.chatgpt.site/) · [8길 버스 따라가기](https://gwacheon-3d.gabialeo523.chatgpt.site/?follow=R1664-17) · [겨울밤 갈현고가교](https://gwacheon-3d.gabialeo523.chatgpt.site/?bridge=galhyeon&season=winter&time=23%3A07)

## 같은 지도에서 걷기

길을 화면 가운데 두고 **걸어보기**를 누르거나 3D 지도에서 보도가 보일 때까지 확대한다. 지면의 좌표와 시선 방향을 읽고 최대 30m 안의 보행 가능 지점에서 시작한다. 건물·기둥·차도·교량 상판·물길과 격자 모서리를 검사한다. 가까운 지면이 없으면 지도에 남는다. 건물이나 안내 지점을 선택한 경우 기존 출발점을 사용한다.

WASD로 걷고 드래그로 시선을 바꾼다. Shift는 달리기, Space는 점프, V는 시점, G는 길찾기다. 소리 버튼은 발걸음·착지와 가까운 모의 버스의 합성 주행음을 켠다. 기본은 꺼짐이다. 축소하거나 Esc를 누르면 걸어온 자리 위로 올라간다. 기존 출발 지점 선택과 미니맵을 갖춘 별도 화면은 [직접 주소](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=bridge)에서 열 수 있다.

입체 도시, 보행자 관절과 지형은 기존 공용 모델을 사용한다. 웹에서는 근거리 반사와 표면 질감, 고해상도 그림자, 거리별 수목, 실루엣을 적용한다. 계절과 시각은 거리로 내려갈 때 고정되고 복귀 후 자동 재생이 이어진다. 교통과 신호는 거리에서도 같은 시계를 쓴다. 카메라 전환에 따른 교량 상하부의 보행망 연결은 없다.

## 운행과 신호의 범위

움직이는 버스를 누르거나 **버스 → 가까운 버스 따라가기**를 사용한다. 추적 중에도 시점과 확대 배율을 조절할 수 있다. 표시되는 방향, 속도, 잔여 거리와 대기는 모형 안의 예시다. 경기버스정보의 노선·정류장 목록과 구분한다. 실제 배차·차량 위치를 표시하지 않는다.

- [왕복 검증 자료](../../../../../packages/gis/commute-paths.json)에서 지상 차로 ID 148개 중 전용 62쌍과 귀환 차로를 공유하는 7개를 연결했다. 왕복 131개 중 버스 18대가 모두 포함된다. 연결 도로가 확인되지 않은 종점에서는 대기 후 차체를 숨기고 맞은편으로 인계한다. 인계 간격은 최대 59.184m다. 나머지 17개는 종점 대기 후 기점으로 회송한다. 고가도로의 6개 통과 차로는 지상 신호와 분리한다.
- [신호 자료](../../../../../packages/gis/traffic-signals.json)와 원본 GLB의 지주 62개, 차량등 31개, 보행등 61개를 대응했다. 12개 제어 구역에서 215개 발광면을 바꾼다. 원본 경로와 정지표시가 맞는 63건 중 기종점에 충분한 여유가 있는 49건을 적용한다. 신호에 연계된 주행 구역은 10곳이다. 차량등이 없는 쪽의 모의 신호는 정지표시와 도로축을 활용한다. J07은 횡단면, J24 측면은 별도 모의 현시를 사용한다. 새 신호 지주는 만들지 않았다.
- [경찰청 2026 교통신호기 설치·운영 업무편람](https://www.police.go.kr/user/bbs/BD_selectBbs.do?q_bbsCode=1001&q_bbscttSn=20261130155612614) 114쪽의 일반 보행시간 계산을 참고했다. 횡단 거리 L(m)에 대해 총 7 + ceil(L / 1.0)초, 그중 점멸은 ceil(L / 1.3)초다. 원본 PDF SHA-256은 `b201cf8e7115a75830a150569f72046b986dbd6cd23c51dd68ea14878c455de9`이다.
- [도로교통법 시행규칙 별표 2](https://www.law.go.kr/LSW/flDownload.do?flSeq=168508747#page=1)의 등화 의미를 참조했다. 차량 직진은 남은 녹색과 정지거리를 보고 감속한다. 황색과 적색에는 새로 진입하지 않는다. 차량 녹색 24초 또는 32초, 황색 4초, 전적색 2초와 보행 전용 시간, 교차로마다 다른 시작 시점은 시연을 위한 설정이다. 실제 현시·신호 연동·좌회전 제어·보호구역 운영을 재현하지 않는다. 8길 버스는 모의 시각 약 5.24초에 J22에서 대기하고 31초에 출발한다.
- 320초 재생에서 지상 차량 479대가 모두 종점에 도달했고 버스 18대 모두 두 차례 이상 방향을 바꿨다. 정지선 진입 672건은 모두 녹색이었다. 적색에 대기한 버스는 5대, 같은 차로의 최소 차간 거리는 2.10m였다.

## 재검사

저장소 루트에서 아래 명령을 사용한다. 웹 전용 묶음이며 도시 원본과 공용 배포 모델은 그대로 유지했다.

```sh
packages/gis/.venv/bin/python -B packages/gis/traffic_signals.py --check
packages/gis/.venv/bin/python -B packages/gis/commute_paths.py --check
pnpm map:buses --check
pnpm --filter @gc/web build
node apps/web/bridge-ground-check.mjs
pnpm map:check
pnpm --filter @gc/web exec node walk/route-check.mjs --all
node --use-system-ca apps/web/verify-public.mjs --all
```

### 화면 대조

| 걸어보기 직후 | 같은 거리 1인칭 |
|---|---|
| ![보도와 행인](street1.png) | ![가로수와 버스](street2.png) |
| [이동한 자리에서 지도 복귀](street4.png) | [겨울밤 고가교 기존 보행 주소](legacy.png) |

![과천대로8길에서 신호 대기 중인 버스](stop.png)

[확대·이동·복귀 검사](checks/zoom.log) · [버스 선택과 정지](checks/direct.log) · [기존 보행 주소 검사](checks/legacy2.log) · [지도 검사](checks/map.log) · [보행 경로](checks/routes.log)

[가을 저녁 세로 화면](mobile-autumn.png) · [버스 추적 세로 화면](mobile-bus.png) · [393×852 이동 스틱 검사](checks/mobile.log)

거리 시점과 모바일 화면은 로컬 웹 빌드로 확인했다. 소리는 사용자 선택에 따른 상태 전환과 모의 오디오 노드를 검사했다. 실제 기기에서 음량과 음색을 판정하지 않았다.

## 공개 확인

[공개판 v36](checks/site.json) · [비로그인 다운로드 대조](checks/public.log) · [공개 화면 동작 검사](checks/public-ui.log) · [교량과 지표](checks/post-bridge.log) · [로컬 Workers와 지도 검사](checks/post-map.log) · [870개 보행 경로](checks/post-routes.log)

배포 직후 첫 응답에서는 변경 전 진입 파일이 확인됐다. 새 진입 파일이 반영된 뒤 다시 검사해 파일 493개, 도시 15조각과 건물별 Blender 다운로드 371개를 대조했다. 공용 도시 모델 SHA-256은 `7773ca631d0148752e06a49eb26c1b7a4ac1bc3009f84280cbd547747f9ec62a`이다.

[8길 신호 대기](public-stop.png) · [갈현고가교 아래에서 점프](public-bridge.png) · [이동 후 축소](public-back.png)

8길 버스 추적을 종료하고 갈현고가교를 검색해 단독 보기와 입체 레이어를 전환했다. J104 인근 보도에서 점프 후 (-222.50, -151.50)에서 (-222.34, -153.84)로 이동했다. 휠로 지도로 복귀했다. 이 시나리오에 브라우저 스크립트 오류가 없었다.
