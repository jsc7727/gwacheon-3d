# 갈현고가교 양쪽 연장과 차량 · v35

[지구 전체](https://gwacheon-3d.gabialeo523.chatgpt.site/) · [고가교와 양쪽 본선](https://gwacheon-3d.gabialeo523.chatgpt.site/?bridge=galhyeon) · [안양 쪽](https://gwacheon-3d.gabialeo523.chatgpt.site/?bridge=galhyeon&section=A1) · [성남 쪽](https://gwacheon-3d.gabialeo523.chatgpt.site/?bridge=galhyeon&section=A2) · [차로 확대](https://gwacheon-3d.gabialeo523.chatgpt.site/?bridge=galhyeon&section=lanes&roof=off) · [야간 주행](https://gwacheon-3d.gabialeo523.chatgpt.site/?bridge=galhyeon&section=lanes&roof=off&time=night) · [도로만 보기](https://gwacheon-3d.gabialeo523.chatgpt.site/?bridge=galhyeon&only=1)

![전체 선형](all.png)

| 안양 방면 A1 | 성남 방면 A2 |
|---|---|
| ![안양](A1.png) | ![성남](A2.png) |
| [지붕을 연 차로](lanes.png) | [밤](night.png) |
| ![차로](lanes.png) | ![전조등](night.png) |

**교량 자체는 기존 13경간이다.** 25m씩의 기존 접속부 바깥으로 안양 쪽 약 432m와 성남 쪽 약 353m를 더해 지도에 표시하는 본선의 길이가 약 1.37km가 됐다. [기존 단독 원본](https://gwacheon-3d.gabialeo523.chatgpt.site/galhyeon)은 교량과 양끝 25m를 보존한다. 새 도로만 보려면 전체 지도의 갈현고가교에서 **도로만 보기**를 선택한다.

## 근거와 한계

- [단면과 입력 자료](../../../../../packages/gis/galhyeon-extensions.json)와 [거리 영상 대조](../../../../../packages/gis/galhyeon-extensions-evidence.json). 과천시 실폭도로 581과 도로명 축 1591, 서로 다른 양방향의 촬영 궤적과 방음터널 복구 자료를 대조했다. 원래 평면 덮개는 실제 노면 경계로 사용할 수 없다. 양 끝의 차로와 중앙분리대가 같은 폭으로 계속된다고 가정하지 않았다.
- 기존 25m 경계부터 225개 단면으로 양방향을 이어 놓았다. A1은 안양행과 성남행이 크게 벌어진다. 방음 지붕과 측벽은 판독 구간까지만 표현했다. 표시가 끝난 지점은 실제 터널 출입구로 확정한 위치가 아니다. 안양행 영업소 진입부, 부스별 동선과 램프, A2 오른쪽 사면은 미확인이다.
- 수직 종단과 도로 가장자리는 추정이다. 위성 반사체와 수관의 높이를 포장 높이로 치환하지 않았다. [지표 표시 검사](../../../../../packages/gis/galhyeon-clearance.json)에서는 차도 안쪽에서 지형이 추정 포장보다 높아지는 구간을 확인했다. 연장부가 표시될 때에만 해당 지면을 잘라 보이고 겹치는 근사 수관 85개와 위성 표본 9개를 보류한다. 측벽 아래 경계의 잔여 오차와 미측량 높이는 실제 시공 단면을 보증하지 않는다.
- [차량 기록](../../../../../packages/gis/galhyeon-traffic.json). 6개 차로에 138대의 예시 차량을 배치했다. 도로 양끝과 교량 사이를 끊김 없이 같은 방향으로 움직이며 양끝의 조사 범위에서 서서히 나타나거나 사라진다. 교량의 교통량이나 요금소 통행 기록은 모의 표현이다. 지상 길 안내와 고가도로를 연결하지 않는다.
- 웹과 Blender의 동일 연장 자산을 기준으로 검사했다. 공용 도시 원본, 지상 충돌·보행 데이터와 언리얼 프로젝트를 바꾸지 않았다. 2D는 기존 덮개를 사용한다. 지붕 열기는 차로 확인용으로 지도 표시에서만 상부 골조와 지붕판을 감춘다.

## 편집과 검증

[수치 원본](../../../review-queue/infrastructure/galhyeon-extensions/r1/geometry.json) · [Blender 사본](../../../review-queue/infrastructure/galhyeon-extensions/r1/city/Galhyeon-extensions.blend) · [웹과 동일한 GLB](../../../review-queue/infrastructure/galhyeon-extensions/r1/city/Galhyeon-extensions.glb) · [해시](../../../review-queue/infrastructure/galhyeon-extensions/r1/city/export.json)

[안양 이음부](../../../review-queue/infrastructure/galhyeon-extensions/r1/city/renders/A1-seam.png) · [성남 이음부](../../../review-queue/infrastructure/galhyeon-extensions/r1/city/renders/A2-seam.png) · [GLB 대조](checks/viaduct-model.log) · [교통 및 야간](checks/viaduct-motion.log) · [지면 가림](checks/galhyeon_clearance.log) · [지도](checks/map.log) · [경로](checks/routes.log) · [공개 용량](checks/expanded.log)

## 처음 들어올 때 조작 안내 · v34

[PC](keys-v34/intro.png)와 [세로 화면](keys-v34/intro-phone.png)에서 QWER·ASDF가 두 줄로 표시된다. Q와 E는 각각 지도를 시계·반시계 방향으로 회전한다. WASD는 화면 이동, R과 F는 3D 시점 높이기·낮추기다. 키를 누르면 키캡이 강조된다. H나 물음표 키로 안내를 다시 열고 Esc로 닫는다. 건물·보행·교량 등 특정 목적지로 바로 들어가는 링크에서는 해당 화면을 우선한다. [키 및 검색 검사](keys-v34/live.log)

## 공개판 검사

[배포 이력](checks/site.json) · [비로그인 파일 대조](checks/public.log) · [브라우저](checks/live-browser.log) · [지도](checks/check-after.log) · [경로](checks/routes-after.log)

일반 첫 화면의 키 8개와 교량 양단 이동, 차로 확대, 지붕 전환, 도로만 보기, 차량 정지·재생, 하부에서 걷기·점프·복귀를 브라우저에서 확인했다. [이동 전](checks/live-lanes.png)과 [이동 후](checks/live-move.png) 화면이 다르고, 정지한 상태에서 두 화면이 일치했다. 기존 지도와 개별 파일 371개를 포함한 응답 493개를 검사했다. 검증한 435개 건물 도형의 좌표와 높이 및 지상 왕복 경로 870개는 유지된다.
