# 솔하임 A·B동 조사 기록

2026년 12월 16일 보관. 가일로 26-14 두 동 모두 **Blender 검수 대기** 상태다. [r1의 기존 입면](../../r1/sources/solheim.py)과 대장 높이, 기단, 지붕은 유지했다. 이 자료로 검수 승인이나 지도 이관을 진행하지 않았다.

## 거리 영상에서 확인한 범위

[기존 판독 기록](../../r1/sources/solheim-review.json)은 2026년 4월 네이버 거리뷰와 6월 카카오 로드뷰를 근거로 한다. 이번에 계산한 시점은 영상 확인 전이다.

| 지도 ID | 기존 관찰 | 추가 확인이 필요한 부분 |
| --- | --- | --- |
| B_8309 · 동쪽 A동 | [남동 사선](https://map.kakao.com/?panoid=1211802469&pan=312&tilt=-14&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)의 회색 판석, 은색 난간과 빗물관, [남쪽 표지](https://map.naver.com/p?c=16.00,0,0,0,adh&p=rJYkPBfEmRbeeMfnLc57Bg,3,4,90,0,0,Float)의 Sol·Heim 및 A동 글자 | 북동쪽 꺾임, 서측 통로 안쪽, 옥탑 계단실의 위치·높이 |
| B_8308 · 서쪽 B동 | [서면](https://map.kakao.com/?panoid=1211802488&pan=79&tilt=-15&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)의 계단형 외벽, 전고창과 난간, [남쪽 입구](https://map.kakao.com/?panoid=1211802480&pan=57&tilt=-15&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)의 B동 글자, 외등과 기둥 | 북측 후면, 동쪽 통로 안쪽, 작은 돌출창과 실제 경사지붕의 접합 |

[헤이집 층별 정보](https://heyzip.kr/building/4129010300103820000)와 [집품 주소 자료](https://zippoom.com/부동산/경기-과천시-갈현동-솔하임/w6q5ca)를 대조했다. A동 1층 계단실 18.6㎡와 옥탑 계단실 11.8㎡는 별도 항목이다. 이 면적으로 옥탑 위치나 B동 구조를 정하지 않았다. 배치도는 종전 외곽 대조 범위를 유지했다. 이번에는 원문 그림을 다시 확인하지 못했다.

## 계산과 후속 검수

[출처 후보](solheim-review.json)의 `sightReview`에서 `previously reviewed`는 종전 판독, `proposed only`는 계산한 후보를 뜻한다. 카카오 1211802477에서 A동 쪽 24°와 B동 통로 쪽 345°는 높이별 21개 시선 모두 모델 수관을 피했다. 북쪽 1211802520에서는 두 동 모두 수관에 가렸다. 실제 나무와 촬영 높이는 다를 수 있다.

[후면 카메라](angles.json)는 각 건물 원점을 기준으로 한 좌표다. A동 24개와 B동 27개 표본 시선은 계산상 열려 있었다. 실제 렌더에서 가림과 판독 가능성을 다시 확인해야 한다. [근거표](evidence.json)에 원자료 해시, 기존 판독, 시점 후보와 접지 계산을 구분했다. [SHA-256 목록](sha256.json)은 이 폴더에 보관한 파일의 해시다.
