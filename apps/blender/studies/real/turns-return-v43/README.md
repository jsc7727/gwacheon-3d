# 지상 교차로와 6번 귀가 버스 · v43

[지상 교차로](https://gwacheon-3d.gabialeo523.chatgpt.site/?turn=J27-R) · [출근편](https://gwacheon-3d.gabialeo523.chatgpt.site/?citizen=minji&time=08%3A12) · [퇴근부터 보기](https://gwacheon-3d.gabialeo523.chatgpt.site/?citizen=minji&time=18%3A00) · [귀가편 승차](https://gwacheon-3d.gabialeo523.chatgpt.site/?citizen=minji&time=18%3A12)

## 하단 회전 메뉴

전체 지도의 **회전**을 누르고 도로를 선택한다. 파란 선은 선택한 차량의 예상 궤적이다. 정지선 앞에서 감속하고 멈춘 뒤 해당 방향 신호에 맞춰 출발한다. 방향지시등, 제동등, 바퀴 회전과 차체 기울기도 이 궤적을 따른다. **정지선**과 **회전 구간**으로 바로 이동하거나 막대를 끌어 멈춘다. Esc 또는 ×로 일반 교통으로 돌아간다. 브라우저에서 동작 줄이기가 설정된 경우 정지 상태로 열린다.

| 지점 | 시연 경로 | 일반 지도 |
| --- | --- | --- |
| [갈현초 근처 우회전](https://gwacheon-3d.gabialeo523.chatgpt.site/?turn=J27-R) | 과천대로2길 → 과천대로8길 | 진출 끝에서 14m 앞까지 약 70.25m |
| [갈현초 근처 좌회전](https://gwacheon-3d.gabialeo523.chatgpt.site/?turn=J27-L) | 과천대로8길 → 과천대로2길 | 별도 관찰 |
| [8가길 방면 좌회전](https://gwacheon-3d.gabialeo523.chatgpt.site/?turn=J27-L2) | 과천대로8길 → 과천대로8가길 | 별도 관찰 |
| [갈현고개사거리 좌회전](https://gwacheon-3d.gabialeo523.chatgpt.site/?turn=J06-L) | 과천대로 북행 → 과천대로7길 | 약 52.24m |

일반 지도의 두 경로는 이미 배차된 차량이 가속해 접근해도 안전 여유가 있고, 녹색 안에 차체가 빠져나갈 수 있을 때만 새 차량을 출발시킨다. 혼잡 시간에는 한 주기 이상 건너뛸 수 있다. J27의 다른 두 좌회전은 진출 도로에 일반 차량 출발점이 겹친다. **회전**에서는 일반 차량·보행자를 잠시 숨기고 네 경로를 한 대씩 별도 신호로 재생한다. 일반 지도에서는 J06 직진 녹색을 유지하면서 모의 좌회전 화살표를 함께 켠다. J22와 J24는 보류했다.

[실제 도로 대조](../../../../../packages/gis/roadview-v43.md) · [노선·교통과 자료](../../../../../packages/gis/turn-evidence-v43.md) · [회전 근거 및 차체 검사](../../../../../packages/gis/turn-paths-review.json)

## 귀갓길

지도에서 **버스 → 6번 · 귀가**를 누른다. 직장에서 나오는 장면부터 보려면 **시민 → 김민지 → 퇴근**을 선택한다. 가상 약사의 퇴근과 거주지를 설정한 사례이며, 시간과 승객 수는 연출이다.

| 모의 시각 | 동선 |
| --- | --- |
| 18시 | 직장 외부에서 114.10m 이동 후 J07 동측에서 대기 |
| 18시 1분경 | 기존 모델에 등록된 과천대로 횡단부 44.60m를 지나 정류장으로 14.42m 이동 |
| 18시 12분 | 과천지식정보타운 21001에서 승차 |
| 18시 13~20분 | 6번 버스로 378.25m 이동. 갈현고가교 밑에서는 관찰 지점만 열어 버스를 보여 준다. |
| 18시 20~21분 | 과천린파밀리에 21072에서 하차 |
| 18시 21~23분 | 정류장에서 69.46m 이동 후 J09 북측 46.87m 횡단 |
| 18시 24분경 | 83.00m 더 걸어 린파밀리에 805동 외부에 도착 |

경기버스정보 6번 220000012의 정류소 순서를 사용한다. 출근 21082 → 21002와 귀가 21001 → 21072는 다른 정류소다. 정류소 등록 좌표와 모델의 승·하차 대기점 차이는 각각 약 13.38m, 2.57m다. 보도와 버스 문 사이를 걸어가는 연출은 생략한다. 버스 운행과 두 횡단은 겹치는 일반 교통을 분리한다. 각 보행 대기는 20초, 횡단 마지막 7초는 점멸로 설정했다. J07의 실제 개방 여부와 J09의 도색 범위 및 현시가 불확실하다. J09의 흰색 표시는 해당 장면에서만 보이는 추정 범위다. 공용 격자·길 안내·도시 GLB·Blender 원본과 언리얼은 바꾸지 않았다.

[노선과 공사](../../../../../packages/gis/return-transit-notes.md) · [승차 대안](../../../../../packages/gis/return-alternatives-v43.md) · [정류소 및 지상 차도 검사](../../../../../packages/gis/transit-return-review.json) · [보행 연결 검사](../../../../../packages/gis/return-walk-review.json)

## 검증

- `packages/gis/.venv/bin/python -B packages/gis/turn_paths.py --check`와 `packages/gis/.venv/bin/python -B packages/gis/transit_return.py --check`로 경로의 근거·수치를 재검사했다.
- `pnpm --filter @gc/web check:junctions`는 회전 10,776개 자세와 신호·차체 기울기, 일반 교통 1,450초, 귀가 버스 10,801시점과 정류장 승객 5명, 보행 구간 중점 37,263개, 장면 전환과 복원을 확인한다. 일반 교통 검사에서 다른 차량과 최소 4.75m, 보행 궤적과 최소 3.51m의 여유가 있었다. 모델에서 가정한 차체와 표본 기준이다.
- [빌드](checks/build.log) · [지도 검사](checks/map.log) · [고가교 접지](checks/bridge.log) · [435개 목적지](checks/routes.log) · [직전 공개본](checks/before.log) · [배포본](checks/site.json) · [공개 브라우저](checks/public-ui.log) · [공개 다운로드](checks/public.log) · [공개 후 경로](checks/post-routes.log)
- [정지선](turn-stop.png) · [우회전](turn-r.png) · [좌회전](turn-J06-L.png) · [모바일](public-ride-mobile.png) · [고가교 통과](public-ride-bridge.png) · [하차 후 횡단](public-ride-walking.png)

