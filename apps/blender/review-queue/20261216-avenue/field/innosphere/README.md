# 이노스피어 B_13192 현장 대조 후보 · 2026-12-17

과천대로12길 140, 지식11-2블록의 사본 제작용 소스다. [r1 기록](../../r1/queue.json)의 원본과 판정은 유지한다. 새 사본 제작, Blender 순차 검수, 보행 점검과 공개 이관은 대기 중이다.

## 대조 자료

- [한국여성건축가협회 11-2블럭 업무시설](https://www.kifaonline.com/modules/board/bd_view.html?al=asc&id=club&mc_code=1216&no=53&or=bd_order&p=1)에서 세라믹패널·유리, 지상 15층을 확인했다. 설계 2021년, 준공 2024년, 게시 2026년 9월 29일이다. 사진 촬영월은 미확인이다. kifa0 정면과 사선, kifa1 남동, kifa2 북동, kifa3 남서 사진을 대조하고 kifa4 조감도는 제작 근거에서 제외했다. 남동 H 표시와 서쪽 저층부의 후퇴로 면 방향을 교차 대조했다.
- 카카오 2026년 6월 [동측 전경](https://map.kakao.com/?panoid=1211805799&pan=269&tilt=-45&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW), [남동 모서리와 주출입부](https://map.kakao.com/?panoid=1211805808&pan=312&tilt=-22&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW), [북면 주차부](https://map.kakao.com/?panoid=1211805790&pan=242&tilt=-28&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW), [북동 계단](https://map.kakao.com/?panoid=1211805796&pan=270&tilt=-5&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)을 확인했다. [근거표](innosphere-details-review.json)의 fieldObservations에 7장 전부의 촬영월·파노라마 ID·방향·화면 해시와 협회 자료의 URL·원본 해시를 기록했다. 사진은 동봉하지 않았다.
- 네이버 2026년 4월 동쪽 거리뷰와 위성 판독, 과천시 유스월드 자료는 [저층부 r1 기록](../../r1/sources/innosphere-front-review.json)을 계승한다. 위성과 스카이뷰를 이번에 다시 열어 확인하지 않았다.

## 제작 범위와 보류

[innosphere_details.py](innosphere_details.py)는 기존 innosphere_front.build를 호출한 뒤 B_13192의 Trim 중 상층 세로 핀과 여섯 줄의 수평 띠를 교체한다. 남동·북서 모서리의 세 단 발코니에 난간 상하부와 유리 고정부를 넣고, 반대편 처마의 깊이를 바꾼다. 동쪽 1층 주출입구 안쪽에는 Detail의 고정창·채광창 금속 이음과 문 위 그늘만 더했다. 등록한다면 해당 ID의 기존 sources 한 항목을 `["innosphere_details", "innosphere-details", ["B_13192"]]`로 바꾸고 원래 모듈과 keep의 B_13192_Sign_Blue를 그대로 둔다. r1 글꼴의 ‘용설’ 외에 추가 문자는 없다.

대장 높이 73.32m와 추정 groundM 61.1019m를 분리했다. 2층 상단 9.776m, 서측 후퇴 9.65m, 15개 층 균등 분할과 29·40칸 유리 분할은 기존 모형을 따랐다. 세로 핀 폭과 간격, 발코니 돌출 최대 1.98m, 난간 높이 1.082m와 4·8·12층 상단 배치는 추정이다. 기존 상단 띠는 대장 높이보다 5cm 높다. 본체·기단·옥상·식재·간판과 장애물 다섯 곳은 수정하지 않았다.

북동 계단 네 모서리의 현행 지표가 기단보다 약 0.27~0.28m 낮다. 영상에서 보이는 긴 계단과 기존 두 단의 차이는 지형·광장·보도를 함께 확인해야 한다. 지상 서면 출입구, 상호, 옥상 부근 표지와 서쪽 저층 격자, 주차 경사로와 실내 동선은 보류했다.

## 수치 검사와 다음 검수

루트에서 `packages/gis/.venv/bin/python -B apps/blender/review-queue/20261216-avenue/field/innosphere/check_numeric.py`로 재현한다. 주소 도형, 지적도, 대장과 r1 사본 해시를 확인하고 원래 fieldwork.inno를 GIS 도형에 적용해 기존 저층부와 후보를 수치로 비교한다. 본체 정점 17개, 원래 저층 Trim, 문자 생성 인수와 기존 유리면을 유지했다. 글자·기단·옥상·식재를 제외한 입면 모의 결과는 삼각형 76,478개, 최소 면적 0.000092㎡다. 글자 메시와 렌더는 검사하지 않았다.

근거표의 기존 6개 시점에 동쪽 전경, 남동·북서 난간, 서측 후면, 옥상 시점 5개를 추가했다. 새 5개의 중심 시선을 대상까지 각 301점씩 계산했을 때 다른 대장 연결 건물 본체에 막히지 않았다. 수목, 주변 옥상 부품, 실제 화각과 가림은 사본에서 순서대로 확인해야 한다. 남동·북서의 난간 연결, 접힌 처마와 유리의 간격, 기존 남색 글자와 문틀의 간격, 북동 계단과 식재 사이 보행 폭을 별도로 확인한다.

[후보와 입력 파일 해시](candidate.json)
