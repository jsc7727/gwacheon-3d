# 솔하임 A·B동의 통로와 돌출창

2026년 12월 17일에 카카오 로드뷰 **2026년 6월 촬영분**을 다시 확인했다. 두 동 모두 Blender 검수 대기 중이다. 새 사본을 만들기 위한 [후보 모듈](solheim_details.py)과 [입면별 판독 기록](solheim-review.json)을 분리했다. 공개 지도 반영 여부는 이 자료로 판단하지 않는다.

## 현장에서 보이는 부분

| 건물 | 이번에 확인한 차이 | 반영 범위와 한계 |
| --- | --- | --- |
| A동 B_8309 | [남측 2477](https://map.kakao.com/?panoid=1211802477&pan=24&tilt=-12&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)과 [반대 각도 2473](https://map.kakao.com/?panoid=1211802473&pan=321&tilt=1&zoom=1&map_type=TYPE_MAP&map_attribute=ROADVIEW)에서 현관이 같은 Sol·Heim 기둥의 왼쪽과 오른쪽에 번갈아 보인다. | 두 시점에서 본 현관은 기둥보다 깊이 들어가 있다. 기둥과 두 줄 표지는 고정하고 현관과 금색 A동 글자를 왼쪽 벽에 함께 투영했다. 실내와 필로티를 뚫지 않아 실제 후퇴 깊이는 재현되지 않는다. 외등, 손잡이, 세로 보관함과 흑백 모서리 무늬를 구분했다. |
| A동 B_8309 | [동쪽의 꺾인 면 2460](https://map.kakao.com/?panoid=1211802460&pan=305&tilt=-10&zoom=1&map_type=TYPE_MAP&map_attribute=ROADVIEW)에서 수직관 바로 뒤 2·3층에 짧은 창과 큰 두 칸 창이 나란히 보인다. | 첫 꺾임까지만 수정했다. 훨씬 깊은 창과 난간은 비스듬하게 보여 위치와 간격을 보류했다. [2465](https://map.kakao.com/?panoid=1211802465&pan=303&tilt=-14&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)의 나무 뒤를 새로 채우지 않았다. |
| B동 B_8308 | [동측 통로 2477](https://map.kakao.com/?panoid=1211802477&pan=345&tilt=-25&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)에서 앞쪽 무창면, 짧은 두 칸 창, 수평창과 높은 창, 짙은 수직관 두 개와 아래에서 꺾이는 밝은 배관 두 줄이 구분된다. [남면 2480](https://map.kakao.com/?panoid=1211802480&pan=21&tilt=-14&zoom=1&map_type=TYPE_MAP&map_attribute=ROADVIEW)에서는 흰 기둥과 외등을 볼 수 있다. | 동측 앞 12.118m와 남측 창·기둥을 보완했다. 가장 안쪽과 북측은 종전 표현을 유지했다. 창 크기, 석재 모듈과 배관 간격은 사진 비례 추정이다. |
| B동 B_8308 | [서면 2488](https://map.kakao.com/?panoid=1211802488&pan=79&tilt=-27&zoom=1&map_type=TYPE_MAP&map_attribute=ROADVIEW)에 큰 창 열 바로 위로 네 칸 돌출창이 올라온다. 2·3층 난간 뒤에는 밝은 상자와 둥근 그릴이 보인다. | 돌출창을 새로 배치하고 금속 측판과 덮개, 하부 두 층의 실외기 모양을 표현했다. 기존 지붕은 그대로다. [2493](https://map.kakao.com/?panoid=1211802493&pan=90&tilt=-19&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)은 수목에 가려 형상 판단에서 제외했다. |

[기존 조사](../solheim/README.md)의 계산 시점과 실제 판독을 구분했다. 두 근거표의 screenReview.frames를 URL로 합치면 고유 화면 11건이다. 촬영 방향·월·화면 해시는 보존했고 거리 영상은 복제하지 않았다. 가일로 26-14의 주소와 대장 층수를 바꾸지 않았다.

## 수치 대조와 이관 주의점

- [검사 결과](evidence.json)에 대장값·기단·후보 부품·카메라와 입력 해시를 남겼다. [기존 사본](../../r1/queue.json)의 좌표계를 사용한다. 원점은 EPSG:5186 동쪽 198450m, 북쪽 534750m이며 기준 표고는 55m다.
- **A동**의 지반 추정은 62.776m, 대장 높이는 14.8m다. 금색 A동 글자의 기준점이 기단 모서리 23→22의 2.227m에서 27→26의 1.887m로 이동한다. 동·북·상향 변위는 약 (−3.640867, −0.149498, 0)m이다. 기존 회전·치수·재질을 유지한다. Sol·Heim 글자와 해무리, B동 글자는 옮기지 않는다.
- **B동**의 지반 추정은 63.0449m, 대장 높이는 15m다. 큰 창 열에 맞춰 돌출창을 8→5 벽의 경사진 지붕 위에 얹었다. 덮개 최고점은 기단 기준 14.986m이며 아래쪽 네 모서리는 지붕 삼각면에 5.86~5.98mm 겹친다. 유효한 외관을 얻기 위한 추정치다.
- 비문자 후보 부품의 지표 매입을 A동 4,815점과 B동 5,895점에서 계산했다. 범위는 20.27~24.66mm다. 두 동의 수치 모의 조립에서 test_foothills_frontages의 입면·지표·근거 검사를 실행했다. 실제 Blender 글리프, 음영·가림과 보행 충돌은 별도 검수가 필요하다.
- 다른 제작 묶음에서 참조하는 [공통 solheim.py](../../../../solheim.py)를 보존한다. 제작용 모듈명은 solheim_details이며 근거 파일은 solheim-review.json이다. 글꼴 추가와 장애물 변경은 없다. 추천 구도 중 solheim-a-door를 새 현관에 맞췄고 solheim-a-return, solheim-b-passage, solheim-b-dormer를 추가했다.
