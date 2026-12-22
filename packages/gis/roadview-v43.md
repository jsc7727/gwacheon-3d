# 지상 교차로와 귀가편 현장 사진 대조

2026년 12월 21일에 카카오맵의 **2026년 6월 로드뷰**를 확인했다. 링크의 panoid와 pan은 같은 파노라마와 관찰 방향을 다시 찾기 위한 값이다. 차량 운전자 궤적과 정지선 좌표를 영상에서 추출하지 않았다. 공개 사진은 복제하지 않고 [도로와 정류소의 좌표 근거](turn-evidence-v43.md), [회전 검토표](turn-paths-review.json)와 대조했다.

## 회전

| 위치 | 관찰 시점 | 확인한 범위 |
| --- | --- | --- |
| J27 동쪽 | [1211804829, 292.5°](https://map.kakao.com/?panoid=1211804829&pan=292.5&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW), [1211804826, 292.2°](https://map.kakao.com/?panoid=1211804826&pan=292.2&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) | 2길·8가길 방향 안내, 신호기, 노란 횡단보도. |
| J27 남쪽·서쪽 | [1211808578, 28.2°](https://map.kakao.com/?panoid=1211808578&pan=28.2&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW), [1211804851, 111.4°](https://map.kakao.com/?panoid=1211804851&pan=111.4&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) | 2길에서 8길 양쪽으로 이어지는 표지, 반대편 도로 입구와 신호기. 도로축과 정류장 순서가 맞는다. |
| J06 과천대로 북행 | [1211729190, 29.9°](https://map.kakao.com/?panoid=1211729190&pan=29.9&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW), [1211729184, 28.3°](https://map.kakao.com/?panoid=1211729184&pan=28.3&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) | 녹색 좌회전 화살표와 직진 녹색이 동시에 보이는 한 장면, 횡단보도와 차로 화살표. [과천시의 좌회전차로 대책](https://www.gccity.go.kr/portal/newsList/view.do?idx=63&mId=0301140000)과 대조했다. |
| J22·J24 남쪽 | [1211808240, 27.2°](https://map.kakao.com/?panoid=1211808240&pan=27.2&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW), [1211808350, 28.5°](https://map.kakao.com/?panoid=1211808350&pan=28.5&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) | J22 차로 화살표 및 J24 진입부. 선택할 차선과 접속 궤적의 근거가 부족하고 일부 노면 높이 편차도 커 보류한다. |

J27은 현재 각 차로의 회전 허용과 신호 주기를 확정할 수 없다. J06도 모든 시간대의 점등 순서·지속 시간은 알 수 없다. 웹의 차로 안 위치, 회전 반경, 감속과 정지 시간은 시연용 추정이다. [실폭도로](https://www.data.go.kr/data/15145195/fileData.do)와 시의 차도면은 서로 다른 자료다. 실폭도로와 공용 모델 안에 차체가 들어와도 시 차도면에 전부 들어온다는 뜻은 아니다.

## 6번 버스 귀가

- 직장 남측의 [1211729157, 104°](https://map.kakao.com/?panoid=1211729157&pan=104&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)와 [1211729160, 155°](https://map.kakao.com/?panoid=1211729160&pan=155&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)에서 포장 공간과 식재 경계, [1211729152, 117°](https://map.kakao.com/?panoid=1211729152&pan=117&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)에서 공사장 가림막과 출입부를 확인했다. 건물 안 출입은 시뮬레이션하지 않는다.
- **승차 전 J07**에서 [1211729143, 20.1°](https://map.kakao.com/?panoid=1211729143&pan=20.1&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW), [1211728489, 200.8°](https://map.kakao.com/?panoid=1211728489&pan=200.8&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW), [1211728478, 203.3°](https://map.kakao.com/?panoid=1211728478&pan=203.3&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)를 확인했다. 공사 가림막·정류장·차로가 보이나 100308의 현행 도색은 확인하지 못했다. [과천대로 축소공사 안내](https://www.gccity.go.kr/portal/contents.do?mId=0305020200)에는 2026년 7월 기준 하행 경계석과 보도 설치가 남아 있다. [우회안](return-alternatives-v43.md)도 완전히 연결되지 않아 기존 등록선은 가상 일과에서만 사용한다.
- **하차 후 J09**에서 [1211729022, 11.3°](https://map.kakao.com/?panoid=1211729022&pan=11.3&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW), [1211728605, 191.6°](https://map.kakao.com/?panoid=1211728605&pan=191.6&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)의 흰 횡단보도·연석, [1211808743, 283.1°](https://map.kakao.com/?panoid=1211808743&pan=283.1&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)의 횡단 중인 보행자와 [1211808753, 102°](https://map.kakao.com/?panoid=1211808753&pan=102&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)의 보행 신호등을 확인했다. [비상교육 방문 안내](https://visang.com/pageLoad?page_id=/kr/contact/contact)의 21072 하차 후 직진 약 70m, 횡단 약 50m와 [보행 경로](return-walk-review.json)의 69.46m, 46.87m를 대조했다. 시 자료에 빠진 횡단부의 정확한 양단과 폭은 미확인이다. 재생용 흰 표시와 푸른 안내선은 웹에만 나타나고 기존 보행 격자는 그대로 둔다.
- [버스 조사](return-transit-notes.md)와 [모의 운행 검증](transit-return-review.json)은 정류소 이전, 노선 순서, 등록 좌표·대기점·문 위치 차이 및 겹치는 차선을 구분한다. 시연은 현행 길 안내에 사용할 수 없다.
