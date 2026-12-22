# 걸어보기의 거리 재질과 차량 6종 · v37

[전체 지도](https://gwacheon-3d.gabialeo523.chatgpt.site/) · [차량 따라가기](https://gwacheon-3d.gabialeo523.chatgpt.site/?follow=R1664-17) · [도로와 보도](cars-street.png) · [건물 유리](facade.png) · [근거리 나무](street-fleet.png) · [지도 복귀](car-return.png)

## 거리

전체 지도에서 **걸어보기**를 누르면 울트라 화질로 시작한다. V를 누르면 눈높이에서 차도와 건물, 가로수를 볼 수 있다. 외장·수피·마모는 웹을 위한 시각적 추정이다. 건물 위치·대장·개구부와 간판, 도로 면과 차로, 나무와 보행 충돌 데이터는 기존 자료를 유지했다.

- 건물 재질 34개와 371동의 지오메트리에서 원래 유리 사각면 186,134개에 맞춰 창 가장자리, 유리의 미세한 굴곡과 반사 톤을 보강했다. 콘크리트·금속·석재는 표면 입자와 세로 결을 구분했다. 다른 요소와 같은 재질을 쓰면 건물만 별도 사본을 사용한다.
- 1.8m 간격으로 반복하는 기존 포장 재질의 줄눈과 모서리에 질감을 더했다. 마모 효과는 원래 차량 경로 148개의 차륜 중심을 지표 그늘 텍스처의 빈 채널에 기록한 것이다. 새로운 차선이나 실측 마모 정보로 사용하지 않는다.
- 근거리 느티나무 원본의 330개 원형 단면에서 가지 방향을 추출해 껍질의 결을 만들었다. 잎 9,000장과 잎자루 1,000개는 원래 외곽선 안에서 잎맥과 투광을 처리한다. 근처에서만 이 재질을 쓴다.

## 차량

![차종별 전면](cars.png)

![차종별 후면](cars-back.png)

지도 시야 폭 360m 미만, 거리 시점 기준 128m 안에서 승용차·SUV를 자세히 표시한다. 차량마다 형식과 색을 고정하고 이동량으로 휠을 돌린다. 시뮬레이션의 기존 차체 범위와 차축 중심에 맞춘 독자 제작 모형이다. 실차 크기와 지역별 판매 비율을 재현하지 않는다. 렌더의 상표 모양, 차체와 광학 부품은 단순화했다.

| 참고한 제작사 외관 | 세단 | SUV |
|---|---|---|
| 현대 | [그랜저](https://www.hyundai.com/kr/ko/e/vehicles/the-new-grandeur/intro) | [아이오닉 5](https://www.hyundai.com/kr/ko/e/vehicles/ioniq5/intro) |
| 기아 | [K5](https://www.kia.com/kr/vehicles/k5/features) | [쏘렌토](https://www.kia.com/kr/vehicles/sorento/features) |
| BMW | [3시리즈](https://www.bmw.co.kr/ko/all-models/3-series/3-series-sedan/3-series-sedan-2024-g20-lci-ice.html) | [X3](https://www.bmw.co.kr/ko/all-models/x-series/x3/bmw-x3.html) |

## 검증과 인물 시안

[지도·재질·신호·차량 검사](checks/map.log) · [갈현고가교](checks/bridge.log) · [870개 경로](checks/routes.log) · [지도와 걷기 브라우저 검사](checks/vehicleQA.log)

인물 시안은 로컬 전용으로 분리했다. 이 버전의 공개 지도에는 기존 Walker와 보행자만 들어 있다. 도시·건물·수목·보행자 GLB를 다시 생성하지 않았다.

## 공개 확인

[공개 기록](checks/site.json) · [다운로드](checks/public.log) · [공개 화면](checks/public-ui.log) · [교량 접지](checks/post-bridge.log) · [지도 전체](checks/post-map.log) · [보행 경로](checks/post-routes.log)

[고가도로](public-lanes37.png) · [8길 신호 대기](public-stop37.png) · [고가교 아래](public-bridge37.png) · [축소 후 복귀](public-back37.png)
