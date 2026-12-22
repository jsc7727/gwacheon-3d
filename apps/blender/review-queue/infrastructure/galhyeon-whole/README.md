# 갈현고가교 · A1에서 A2까지

**이 사본은 [공개 지도 v19](../../../studies/real/local-v19/README.md) 시점의 교량 원본이다.** 두 교대 사이에 상판을 연결했고 양쪽 단면은 열려 있다. 이후 [접속부와 사면](../galhyeon-approach/README.md)을 추가하고 [v21에서 도시와 함께 공개](../../../studies/real/bridge-v21/README.md)했다. 상판 위 길 안내는 제공하지 않는다.

[도시 안에서 보기 · Blender](r1/city/Galhyeon-city.blend) · [교량만 편집 · Blender](r1/Galhyeon-A1-A2.blend) · [교량 단독 3D 뷰어 · HTML](r1/Galhyeon-review.html) · [GLB](r1/Galhyeon-A1-A2.glb)

![갈현고가교와 과천대로·하천의 상대 위치](r1/city/renders/full-line.png)

## 무엇을 확인했나

| 항목 | 재현한 범위 | 남은 대조 |
| --- | --- | --- |
| 평면 선형 | 양쪽 차로의 신축이음과 교각 중심을 이어 13경간, 수평 거리 합 약 532.77m | 조서상 흉벽 기준 530m와 2.77m 차이가 난다. 양쪽 기준점을 측량하지 않아 축척 보정을 하지 않았다. |
| 지상 | P1~P12 기둥 24개, 거더 158개, 받침 접점 316곳 | 촬영 시선과 지형에 맞춘 근사다. 기초 깊이와 부재 실측 치수는 미확인이다. |
| 상판 | 두 방향 각 3차로, 양측 표찰 A1·A2, 중앙분리대, 방음 골조와 투광판 | 판넬 폭·골조 간격·색은 추정이다. 2024년 상판 사진은 이음 위치를 판독하는 데 사용했다. |
| 교대 | A1 오른쪽 비탈 상단, A2 왼쪽 옹벽과 상단 무늬, 상부 지지턱 | 교대 하단과 흙쌓기, 접근로는 생략했다. 표본상 기존 지형과의 최소 간격은 A1 약 8.55m, A2 약 10.58m다. 실제 통행 높이로 해석할 수 없다. |
| 높이 | 55m를 기준으로 종단 경사 약 0.96%, 과천대로 부근 교면 표고 약 64.69m로 추정 | 교량 조서의 교고와 영상 추정 높이가 일치하지 않는다. 준공도나 독립된 고도 관측이 필요하다. |

## 같은 위치의 도로와 교량

- [북서쪽 계산](r1/sources/galhyeon-north-end-review.json)에서 [2024년 3월 A1 표찰](https://map.kakao.com/?panoid=1180281070&pan=90&tilt=30&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)과 [반대 차로의 이음](https://map.kakao.com/?panoid=1180281884&pan=151&tilt=37&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)을 대조했다. [2026년 4월 삼현로 쪽](https://map.kakao.com/?panoid=1208328186&pan=3&tilt=0&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)과 6월의 반대편 시선을 더했다. 한 방위가 1° 바뀔 때 P1 우측 기둥의 최대 이동량이 6.42m에서 약 0.51m로 줄었다. 이는 실측 오차 한계가 아니다. P1 글자는 읽히지 않아 표시하지 않았다.
- [동남쪽 계산](r1/sources/galhyeon-abutment-review.json)에는 [안양 방향 A2](https://map.kakao.com/?panoid=1180280711&pan=303&tilt=17&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)와 [성남 방향 A2](https://map.kakao.com/?panoid=1180282226&pan=303&tilt=16&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)의 이음으로 구한 사선이 있다. 옆에서 보이는 거더 끝이나 지적 경계로 이음 위치를 대체하지 않았다. P12에서 A2까지 약 47.15m다.
- [P5와 삼현로](r1/sources/galhyeon-p5-review.json)의 두 기단은 시 도로시설물의 구 차도면 100551과 겹친다. 6월 [과천대로5길 쪽 사진](https://map.kakao.com/?panoid=1211803806&pan=170&tilt=6&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)은 공사 당시 모습이다. 공용 모델 차도와 겹치지 않아 기둥이나 도로를 이동하지 않았다.
- [P6와 과천대로 서측](r1/sources/galhyeon-p6-review.json)은 [네이버 4월](https://map.naver.com/p?c=16.00,0,0,0,adh&p=suObD3grhdTLIu9v3bn6bA,244,0,90,0,0,Float)과 [카카오 6월](https://map.kakao.com/?panoid=1211728510&pan=245&tilt=7&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)에 기둥 앞 가설 울타리가 보인다. 이 사본에서만 64각 기단과 겹친 Garden_Walk 약 2.42825㎡를 잘랐다. 원래 21,897개 면 중 5개만 분할했고 저장 후 겹침은 0㎡다. 보도와 횡단보도 사이 경계가 불연속이어서 새 길 안내를 열지 않았다.
- [수목 목록](r1/median-review.json)에서 앞선 시험 때 가렸던 가로수 33개를 확인했다. 이번 사본은 나무를 전부 유지한다. 보도 밖 차도 도형에 포함되는 10개 중 8개는 과천대로 중심선 인근에 있다. 중앙 식재열과 실제 차선 간격을 확인하기 전까지 수목 좌표를 옮기지 않는다.
- [하천길과 P3·P12](r1/sources/galhyeon-paths-review.json)에서 P3 우측 기단은 길 가운데에 걸리고, P12 우측은 둑 쪽으로 1.51m가량 남는다. 시선 오차에 따라 통과 가능 여부가 달라져 기존 보행 경계를 유지한다.

## 렌더로 비교하기

| 위치 | Blender 화면 |
| --- | --- |
| 전경 | [양쪽 끝](r1/city/renders/high-district.png) · [남쪽에서](r1/city/renders/south-overview.png) |
| A1과 첫 교각 | [두 경간](r1/city/renders/a1-p1-p2.png) · [P1 아래](r1/city/renders/a1-ground.png) · [옆면](r1/city/renders/a1-ramp.png) |
| 교대가 실제 지면과 떨어진 부분 | [A1](r1/city/renders/a1-open-end.png) · [A2](r1/city/renders/a2-open-end.png) · [A2 옹벽의 열린 하부](r1/city/renders/a2-blocks.png) |
| 과천대로 | [차도와 수목](r1/city/renders/j104.png) · [나무에 가린 시점](r1/city/renders/j104-west.png) · [P6 기단](r1/city/renders/p6-paving.png) · [옆 보도에서](r1/city/renders/p6-shoulder.png) |
| 방음터널 | [A1 이음](r1/city/renders/a1-joint.png) · [북서쪽 내부](r1/city/renders/a1-interior.png) · [과천대로 상부](r1/city/renders/on-deck.png) · [A2 이음](r1/city/renders/a2-joint.png) |
| A2쪽 | [받침과 거더](r1/city/renders/a2-bearing.png) · [외측 방음패널](r1/city/renders/a2-wall.png) |

[이전 P2~P12](../galhyeon-line/README.md)에서 [P2~A2](../galhyeon-a2/r1/inspection.json)를 거쳐 전체 구간을 만들었다. [최종 GLB 수치 대조](r1/inspection.json)에서 내부 이음 12곳, 기존 기둥의 접지와 P1 추가 위치를 확인했다. [저장 후 다시 연 도시 사본](r1/city/context.json)에서 원래 435개 건물과 수목·지상 도로·하천 메시를 확인했다. [렌더 19장의 카메라](r1/city/renders/cameras.json)와 [검토 묶음의 해시](r1/bundle.json)를 기록했다.

HTML은 평면 참조 바닥 위에 교량만 표시한다. 27개 압축 구간의 크기·해시와 삼각형 수를 검사했다. 내장 브라우저에서 로컬 파일 열기가 제한되어 최종 HTML의 직접 조작 검사는 하지 못했다. 실제 지형은 도시 Blender 파일에서 본다. 이 폴더에서 `python3 -B check.py`로 검토 사본과 v19의 연결, 렌더와 뷰어 데이터를 다시 확인한다.
