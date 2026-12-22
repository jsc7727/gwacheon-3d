# 과천대로6나길 154·156 입면 후보

2026년 12월 17일 [r1](../../r1/queue.json)과 네이버 거리뷰 2026년 4월 화면 2개, 카카오 로드뷰 2026년 6월 화면 9개를 대조했다. **Blender 미검수·미승인, 공용 지도 미반영** 상태다. [입면 모듈](nagil_daon.py), [건물별 근거표](nagil-daon-review.json), [입력·판독 해시](evidence.json)를 함께 본다. 사진과 게시물 파일은 포함하지 않았다.

## 154 · B_13311 · 갈현동 837-9

[카카오 정면](https://map.kakao.com/?panoid=1211808038&pan=38&tilt=-12&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)과 [네이버 창·주소판](https://map.naver.com/p?c=16.00,0,0,0,adh&p=dE05TVRivQTGOpA-7I_djw,28,14,80,Float)을 비교했다. 창 윗선이 비슷하고 왼쪽 창턱이 높은 2·3층, 왼쪽이 좁은 4층 큰 창 2개를 구분했다. 미색 벽돌의 가는 수평 줄눈과 어긋난 끝줄, 깊은 창틀과 돌출 창턱, 기둥의 검은 모서리 띠를 반영했다. 명상공간의 황토색 현판과 흰 글자를 유지했다. 작은 직각판은 글자를 판독하지 못해 바탕만 표시했다.

[156호 앞에서 본 154호](https://map.kakao.com/?panoid=1211808036&pan=72&tilt=-21&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)의 왼쪽 금속 돌출창은 상부 처마 위까지 올라오고 측창이 보인다. 이 부분을 r1의 테라스 앞쪽에서 위쪽으로 옮겼다. [152호 앞 구도](https://map.kakao.com/?panoid=1211808039&pan=49&tilt=-14&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)의 왼쪽 끝은 154호 남동면의 선홈통 근거로만 사용했다. 양쪽 모서리 첫 창열 범위만 바꿨으며 가린 후면은 미확인이다.

[주소 대조](https://findby.co.kr/details/13824-412904860662-st-6757879426a40001018b7839)와 [대장 재게시](https://heyzip.kr/building/4129010300108370009)에서 2025년 준공, 4층 79.6㎡와 2·3층 각각 112.2㎡를 확인했다. 층별 면적으로 테라스 깊이나 실제 점포 폭을 결정하지 않았다.

## 156 · B_12678 · 갈현동 837-10

[카카오 상부](https://map.kakao.com/?panoid=1211808036&pan=28&tilt=-40&zoom=1&map_type=TYPE_MAP&map_attribute=ROADVIEW)와 [네이버 정면](https://map.naver.com/p?c=16.00,0,0,0,adh&p=eC658hJqoZ8zh1hxqA1mXQ,28,14,80,Float)을 대조했다. 백색 패널과 가운데가 넓은 세 칸 창, 아래 가로살과 낮은 창, 상층 끝의 가는 세로창을 구분했다. 흰 사각 외곽과 수평 난간·안쪽 음영으로 4층 테라스를 표현했다. [측면 틈](https://map.kakao.com/?panoid=1211808038&pan=344&tilt=-21&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)에서 보이는 10→9 앞쪽에 가로 줄눈과 작은 돌기를 두었다. 뒤쪽 창·설비와 테라스 관통 여부는 미확인이다.

[대장 재게시](https://heyzip.kr/building/4129010300108370010)와 [동명다온 주소](https://tenant.zaritalk.com/real-residence-review/residence/building/1358629)에서 지번과 도로명을 비교했다. 2024년 준공, 4층 92.1㎡, 3층 112.8㎡, 2층 110.6㎡다. 동명다온은 대장명으로만 남겼다. 사진에 보이는 모든 주차 멈춤턱의 위치는 확정할 수 없어 r1의 두 개와 충돌 경계를 유지했다.

## 기둥과 주소판 재검

둘 다 사진에서 기둥이 안쪽으로 물려 있다. 아래의 거리 추정은 정면 하단 외장 폭에 대한 화면상 수평 비율을 사용했다. 실제 후퇴와 원근을 보정하지 않아 기둥과 붙어 있는 주소판을 r1에서 옮기지 않았다. 이후 주차 틈·기둥·간판·충돌을 함께 재검한다.

| 정면 왼쪽 귀 기준 | r1 기둥 중심 | 화면 비례 추정 | 지상 외곽을 지킨 보완 후보 |
| --- | ---: | ---: | --- |
| [154 하부](https://map.kakao.com/?panoid=1211808038&pan=38&tilt=7&zoom=1&map_type=TYPE_MAP&map_attribute=ROADVIEW) | 0.23 / 10.25m | 2.16 / 8.28m | 저면 8점, 대장 15.515m |
| [156 하부](https://map.kakao.com/?panoid=1211808036&pan=28&tilt=6&zoom=1&map_type=TYPE_MAP&map_attribute=ROADVIEW) | 0.23 / 10.63m | 2.04 / 8.53m | 저면 12점, 대장 15.382m |

## 수치 검사

루트에서 `packages/gis/.venv/bin/python -B apps/blender/review-queue/20261216-nagil-east/field/daon/check.py`로 r1과 후보를 같은 GIS 바닥과 지표에서 비교한다. 두 본체의 정점·면, 테라스와 지붕 좌표·면, 글자 생성 인수, 156호 멈춤턱의 지면 접촉점과 장애물 좌표를 대조했다. 열린 본체 변은 0개다. 글자 외에 새로 생성한 부품은 154호 15,195개, 156호 3,449개 삼각형이다. 모의 계산에서 부품 전체 투영 볼록 껍질과 차도 사이 거리는 각각 0.445m, 0.349m다.

기존 도시 창의 실제 제거 여부, 글자 윤곽과 받침의 겹침, 테라스 측창·지붕 이음은 별도 Blender 사본에서 확인해야 한다. 실측 또는 실제 통행 검증 자료로 쓰지 않는다.
