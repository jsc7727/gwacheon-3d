# 과천지식정보타운 3D 전체 지도 v31

[전체 지도](https://gwacheon-3d.gabialeo523.chatgpt.site/) · [산림](https://gwacheon-3d.gabialeo523.chatgpt.site/?overview=forest) · [옥상](https://gwacheon-3d.gabialeo523.chatgpt.site/?overview=roofs) · [단지](https://gwacheon-3d.gabialeo523.chatgpt.site/?overview=garden) · [거리](https://gwacheon-3d.gabialeo523.chatgpt.site/?overview=street) · [버스](https://gwacheon-3d.gabialeo523.chatgpt.site/?overview=bus)

v30과 같은 도시 GLB 위에 웹 전체 지도에서만 보이는 표현을 추가했다. 건물 435개의 식별자·외곽선·위치와 높이, 실제 도로 폭, 보행 데이터, 개별 Blender 다운로드는 유지했다. 2D와 건물 단독 보기, 보행에서는 조감도의 그림자 보정과 이동 예시를 끈다. 언리얼 작업은 보류했다.

![지구 전체](home.png)

## 버스 조회와 갱신

[경기버스정보](https://www.gbis.go.kr/) 첫 화면에서 제공하는 노선정보, 노선경유정보, 정류소정보 통합문서를 [갱신 도구](../../../../web/update-buses.py)가 읽는다. [출처와 해시](../../../../../packages/gis/overview-buses.json)에 생성일과 원본 WGS84 좌표를 남겼다. 지도 안의 경기도 자료만 사용하며 별도의 서울시 전체 운행 자료는 포함하지 않는다.

2026년 12월 21일 생성분에서 미정차 지점을 제외한 정류장 32곳과 노선 16개, 경유 순서 98건을 확인했다. 예를 들어 [7번](https://gwacheon-3d.gabialeo523.chatgpt.site/?overview=bus&route=220000024)은 원본 19~29번째의 11곳이다. 8842와 N8842는 경유 목록에서만 확인돼 기종점은 비웠다. 노선도를 직선으로 잇지 않는다. 버스 번호와 정류장 번호·이름을 검색하거나 지도 위 정류장 아이콘을 선택하면 경유 정보를 볼 수 있다.

저장소 루트에서 실행한다. 첫 명령이 공식 파일 3개를 내려받고 검사 후 로컬 자료를 교체한다. 두 번째는 네트워크 없이 자료와 지형을 검증한다. 내려받기나 파싱에 실패하면 기존 자료를 유지한다. 새로 바뀐 자료를 공개하려면 웹 검증 후 기존 Sites 프로젝트에 새 버전을 배포해야 한다. 정기 실행 및 자동 공개는 설정하지 않았다.

```sh
pnpm map:buses
pnpm map:buses --check
pnpm --filter @gc/web build
pnpm map:check
```

[버스 조회](bus.png) · [7번 경유 순서](bus7.png) · [모바일 목록](phone-bus.png) · [정류장 선택](phone-stop.png)

## 지형과 거리

- [산림 화면](forest.png)과 [근거](../../../../../packages/gis/overview-forest.json). 기존 5,165개 수관의 위치와 크기를 유지했다. 외곽은 [ESA WorldCover 2021 v200](https://doi.org/10.5281/zenodo.7254221) 수목 피복 셀과 [Sentinel-2 L2A](https://registry.opendata.aws/sentinel-2-l2a-cogs/)의 2026년 6월 15일과 10월 8일 식생 분류 및 식생지수를 대조했다. 기존 건물·도로·보도·교량·하천·수관·조경을 제외하고 남은 2,905개 셀에 군락의 입체감을 표현했다. 10m급 피복 표본이며 개별 나무의 위치·종류·높이는 미측량이다. © ESA WorldCover project 2021 ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Contains modified Copernicus Sentinel data (2021, 2026).
- [옥상 화면](roofs.png)과 [근거](../../../../../packages/gis/overview-roofs.json). 기존 지붕과 태양광 부품을 가진 99개 건물에서 마감 질감·줄눈·설비 음영·패널 반사를 보강했다. 면적 상위 20개 중 18개가 포함된다. 확인되지 않은 설비를 새로 배치하지 않았다.
- [단지 화면](garden.png)과 [근거](../../../../../packages/gis/overview-gardens.json). 기존 단지 계획과 관찰 자료에서 반영한 나무 135그루, 관목 70열, 놀이대 3곳과 연못 주변을 기준으로 잔디·석재·목재·수면의 색과 재질을 조정했다. 세부 포장과 식재는 추정이다.
- [거리 화면](street-a.png)과 [근거](../../../../../packages/gis/overview-streets.json). 과천시 차도면과 보도면을 기존 모델과 대조해 가장자리와 포장 차이를 표현했다. 8길에서 주변 도로 경계에 닿지 않는 100311·100080·100095 흰 횡단면과 부속 정지선 두 개를 조감도에서만 보류했다. J27의 노란 보완면과 실제 가로수 좌표는 유지했다. 실폭도로와 등록 차도면이 달라 보도임을 확정할 수 없는 곳은 남아 있다.

## 교통 예시

자동차는 [148개 구간](../../../../../packages/gis/overview-traffic.json), 보행자는 [180개 구간](../../../../../packages/gis/overview-pedestrians.json)을 따른다. 그중 128개 보행 경로는 도로변의 추정 포장, 25개는 단지 조경, 22개는 하천, 5개는 등록 보도에 있다. 차량과 보행 구간의 최소 이격은 모델 기준 1.82m다. 실제 통행량·신호·정차 시각·차량 GPS와 다르다. 차량은 검증 구간 끝에서 사라지고 다음 차가 같은 방향으로 들어온다. 정류장 21124 옆은 [오른쪽 문과 정류장의 근접 조건](../../../../web/overview-bus-stop.js)을 만족하는 기존 차로 한 곳에서 2.5초 정차 예시를 적용했다.

아래쪽 교통 예시 버튼으로 재생과 일시정지를 전환한다. 지도 레이어에서 차와 사람을 따로 켜고 끌 수 있다. 동작 줄이기 환경에서는 처음에 일시정지한다. 카메라가 멈추면 도시는 색상과 깊이 버퍼를 재사용해 교통만 다시 그린다. [이동 중 두 번째 화면](street-b.png)과 [일시정지 비교 해시](checks/screen-hashes.txt)를 확인할 수 있다.

[지도 검사](checks/map.log) · [교량](checks/bridge.log) · [전체 경로](checks/routes.log) · [GIS](checks/traffic-verify.log) · [버스](checks/bus.log) · [배포 용량](checks/expanded.log)

[비로그인 공개 검사](checks/public.log)에서 각 건물 371개를 포함한 491개 응답을 검증하고, [교량과 기존 보행면](checks/ground-after.log), [지도](checks/check-after.log), [경로](checks/routes-after.log)를 다시 확인했다. 공개판에서 [7번과 21002 검색, 재생과 정지](checks/browser-live.log)를 확인했다. 지도 표현은 웹 전용이며, [공개 당시 기록](checks/site.json)의 도시 GLB 해시는 v30과 같다.

## v32 표면 재질 지연 대응

[공개판 v32](checks32/site.json)는 첫 화면에서 고해상도 재질을 모두 받기 전에 지면에 하늘이 비치던 현상을 수정했다. [거칠기 맵 10개를 지연한 화면](checks32/delayed.png)과 [전송 완료 후](checks32/loaded.png)를 대조했다. 첫 확인에서 고가교 주소 하나가 이전 진입 파일을 가리켰고, 재확인 시 [9개 주소](checks32/entries.log)가 모두 같은 파일을 사용했다. [공개 화면](checks32/public-overview.png), [7번 경유 순서](checks32/public-start-bus.png), [전체 공개 파일](checks32/public.log), [배포 후 지도 검사](checks32/check-after.log), [경로 검사](checks32/routes-after.log).
