# 과천 전체 지도 사계절과 낮밤

[전체 지도](https://gwacheon-3d.gabialeo523.chatgpt.site/)에서 오른쪽 위 해나 달 버튼을 눌러 계절과 시각을 바꾼다. 기본값은 여름 13시다. 네 개의 시각 버튼으로 새벽 6시, 낮 13시, 노을 18시, 밤 22시를 선택하거나 슬라이더로 분 단위 시각을 정한다. 좁은 화면에는 아이콘만 표시한다.

| [봄](https://gwacheon-3d.gabialeo523.chatgpt.site/?season=spring) | [여름](https://gwacheon-3d.gabialeo523.chatgpt.site/?season=summer) |
|---|---|
| ![봄](spring.png) | ![여름](summer.png) |
| [가을](https://gwacheon-3d.gabialeo523.chatgpt.site/?season=autumn) | [겨울](https://gwacheon-3d.gabialeo523.chatgpt.site/?season=winter) |
| ![가을](autumn.png) | ![겨울](winter.png) |

| [겨울 새벽](https://gwacheon-3d.gabialeo523.chatgpt.site/?season=winter&time=dawn) | [겨울 노을](https://gwacheon-3d.gabialeo523.chatgpt.site/?season=winter&time=sunset) |
|---|---|
| ![새벽](dawn.png) | ![노을](sunset.png) |
| [겨울 밤](https://gwacheon-3d.gabialeo523.chatgpt.site/?season=winter&time=night) | [야간 거리](https://gwacheon-3d.gabialeo523.chatgpt.site/?overview=street&season=winter&time=night) |
| ![밤](night.png) | ![도로](night-road.png) |

## 자동 전환

[설정 화면](panel.png)에서 계절과 시간 자동 전환을 독립적으로 켜고 끈다. 계절은 12초당 한 계절, 시간은 1분당 하루를 기준으로 순환한다. 화면이 보이지 않거나 보행·건물 단독·평면 보기를 사용하면 진행을 멈춘다. 시각을 직접 정하면 시간 자동 전환만 꺼지고, 계절을 직접 정하면 계절 자동 전환만 꺼진다. 정지한 시각과 계절은 주소에 남지만 자동 재생 자체는 새로 열면 꺼진다. 거리의 교통 예시 정지는 계절과 시간에 영향을 주지 않는다.

## 표현과 검증 범위

- 계절별 꽃과 단풍, 적설량·제설, 태양과 달 방향, 조명의 밝기와 점등 패턴은 모의 풍경이다. 실제 기상이나 천문·거주·교통 기록을 나타내지 않는다.
- 기존 식생과 지붕·지표를 조감도에서만 계절에 맞게 표현한다. 보도·연석과 차도에 남은 눈을 구분하고, 기존 횡단보도와 태양광 패널은 보존한다.
- 기존 가로등 181곳과 GLB의 유리 표면을 사용한다. 유리 사각면을 기준으로 삼은 값은 창문 수나 실제 재실 인원이 아니다. 기존 보류 등주 12개를 되살리지 않았다. [레이어 켬](checks/on.png) · [끄기](checks/off.png).
- 새 조명은 웹 전체 3D 지도 전용이다. [단독 보기](checks/solo.png)와 [보행](checks/walker.png)은 기존 낮 상태를 사용한다. [전체 지도 복귀](checks/restore.png) 후 설정을 복원한다. 공용 도시 및 언리얼은 변경하지 않았다.
- [실제 화면 전환](checks/states.log) · [자동 전환](checks/auto.log) · [검색과 보행 복귀](checks/regression.log) · [지도 검사](checks/map.log) · [경로](checks/routes.log) · [배포 파일 크기](checks/expanded.log).

[공개판](checks/site.json)의 [겨울 밤](live-night.png), [가을 노을](live-dusk.png), [기본값](live-reset.png)을 실제 브라우저로 확인했다. [자동 전환 확인](checks/live.log)에서 13시 여름을 시작으로 가을 노을에 도달했고 기본값으로 복귀했다. 브라우저와 기기 부하에 따라 화면 전환 간격은 달라질 수 있다. [지도 주소 10개](checks/entries.log), [공개 파일 491개](checks/public.log), [지도 검사](checks/check-after.log)와 [전체 870개 경로](checks/routes-after.log)를 확인했다.
