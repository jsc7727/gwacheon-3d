# 가일로 24·26 · 입면 보완 후보

**2026년 12월 17일 · 두 동 모두 Blender 검수 대기 · 공용 지도 미반영**

[전용 모듈](gail_blue_details.py) · [촬영점과 근거](gail-blue-review.json) · [거리 화면 투영](projection.json) · [사본 수치와 해시](candidate.json) · [이전 대조](../blue/README.md)

## 6월 거리 화면에서 바꾼 부분

| 대상 | 확인한 부분 | 치수와 범위의 한계 |
| --- | --- | --- |
| 가일로 24 · B_458 | [정면](https://map.kakao.com/?panoid=1211805491&pan=76&tilt=-10&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)과 [오른쪽 사선](https://map.kakao.com/?panoid=1211805494&pan=33&tilt=-6&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)에서 밝은 판재, 3층의 진한 양옆 패널과 중앙 2×2 유리, 아래쪽 덧틀을 대조했다. 2층에는 양 끝보다 가운데가 넓은 창과 짙은 난간 받침이 보인다. 1층 유리의 가로대와 현관 코어의 회색 띠도 분리했다. | 15열 16단은 사진에 맞춘 근사다. 차도에 닿지 않도록 남동쪽 끝 197mm의 바탕 두께는 9mm로 두고 난간과 차양의 돌출을 줄였다. 이전 Gien과 24 글자 위치를 보존했다. 넓은 차양의 작은 문구와 별도 표지판은 보류했다. |
| 가일로 26 · B_456 | [정면](https://map.kakao.com/?panoid=1211805491&pan=15&tilt=-12&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)과 [서쪽](https://map.kakao.com/?panoid=1211805488&pan=35&tilt=-8&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)을 대조해 높은 박공과 반원 계단창을 서쪽에 맞췄다. 우측에 3분할창과 흰 2분할창을 두고 기와 아래 밝은 두 줄의 띠를 만들었다. [측면 격자창과 처마](https://map.kakao.com/?panoid=1211805485&pan=60&tilt=-8&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW), [북서쪽 벽돌과 작은 가로창](https://map.kakao.com/?panoid=1211802066&pan=122&tilt=-8&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)도 대조했다. | [북쪽 수목](https://map.kakao.com/?panoid=1211802070&pan=155&tilt=-8&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)이 나머지 창을 가린다. 전면과 서쪽 일부 창은 담장 위로 보이는 윗부분을 근거로 하단을 추정했다. 같은 26번지의 B_455와 외부 대문·숫자는 제외했다. 지붕 전체 경사와 계단실 후퇴량은 미확정이다. |

도로 좌표는 카카오 연결 응답에서 계산한 0.4m 단위 근사다. 두 방향에서 공통으로 보이는 경계 11곳의 각도 차를 줄이는 투영값을 구했다. 오차와 사용한 픽셀은 [투영 기록](projection.json)에 남겼다. 실제 촬영 장비나 측량 성과를 뜻하지 않는다.

- 24호의 양쪽 짙은 띠에서 유리가 차지하는 가로 폭은 두 촬영점에서 36~40%로 읽혔다. 사본은 37%로 잡았다. 9.244m 주벽의 8열 15단 회색 판재를 약 616×612mm의 밝은 판재로 바꾸고 8mm 이음과 접힌 테두리를 뒀다.
- 26호의 7→5 벽에서 반원창 중심을 두 촬영점으로 투영한 값은 1.876m와 1.053m다. r1의 중앙 6.462m에서 서측 1.486m로 조정했다. 건물 자체의 위치·높이·외곽은 유지했다.

## 통합 전 검토

- 전용 모듈은 다른 묶음에서 참조하는 [기존 모듈](../../r1/sources/gail_blue.py)의 함수만 가져온다. 레시피는 `["gail_blue_details","gail-blue",["B_458","B_456"]]`다. 새 글자, keep, 장애물과 별도 출발점은 없다.
- 원래 지형의 위쪽 삼각면에 12mm 묻는 방식을 모의 계산했다. 24호의 주벽과 출입부 675점은 11.89~12.54mm, 26호 정면과 서측 1,899점은 11.64~12.56mm 묻혔다. 24호 옆면 꺾임의 바탕 네 모서리는 r1에서도 단차 아래로 최대 89mm 들어갔다. 후속 검수에서 이 경계와 난간 아래를 대조한다.
- 새 부재별 투영 볼록껍질과 GLB 차도 사이의 최소 거리는 각각 약 11mm, 937mm다. 수치 모의검사에는 글자 호출의 외접 사각형을 썼다. 실제 글자와 UV, 기단과 옥상 설비를 사본에서 재검한다.
- 18개 제안 시점의 수평 시선은 다른 건물 도형을 지나지 않았다. 24호의 `blue24-bands`와 26호의 `blue26-stair`는 같은 지점에서 다른 건물을 겨냥한다. 수목과 차량, 이웃 동에 가려지는 부분은 실제 렌더에서 따로 확인한다.
