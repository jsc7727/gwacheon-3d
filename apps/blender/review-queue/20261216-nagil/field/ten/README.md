# 가일로 10-1·12 거리 대조와 보완 후보

2026-12-17. `20261216-nagil/r1`에서 분리한 제작 후보 두 동이다. `gail_ten.py`와 `gail-ten-review.json`은 다음 사본을 위한 입력이다. 검수·승인·공용본 이관은 대기 중이다.

|ID|주소|대장 PK|층수·높이|추정 지반 표고|
|---|---|---|---|---|
|B_446|가일로 10-1|11081904|지상 2층 · 10.9m|62.8844m|
|B_5698|가일로 12|11081100182540|지상 3층 · 8.46m|62.5399m|

위치는 EPSG:5186 동쪽 198450m, 북쪽 534750m 기준이다. 지형의 기준 표고는 55m다. 근거표의 `fieldViews`에 2026년 6월 카카오 로드뷰 8장과 4월 네이버 거리뷰 2장의 URL·방향·촬영월·판독 영역과 SHA-256을 수록했다. 카카오 1211805538의 330° 화면은 두 동을 함께 보여 각 건물에서 판독한 부분을 구분했다. `fieldReferences`는 이번 조회 원문 해시이고, `referencePages`와 `priorGroundFitR1`은 이전 자료다. 사진과 배치도 파일은 이 폴더에 복제하지 않았다.

## 가일로 10-1 · 키움어린이집

[어린이집 정보공시](https://info.childcare.go.kr/info/pnis/search/preview/SummaryInfoSlPu.jsp?STCODE_POP=41290000114&flag=YJ)와 [공개 위치 정보](https://info.childcare.go.kr/info_html5/pnis/search/MapSlL.jsp?STCODE=41290000038&popGb=popMap)의 기관명과 도로명주소를 대조했다. [건물 자료](https://zippoom.com/부동산/경기-과천시-갈현동-13-13/295500)의 지하층은 별도 지상층으로 추가하지 않았다.

- [카카오 1211805538, 4°](https://map.kakao.com/?panoid=1211805538&pan=4&tilt=-29&zoom=1&map_type=TYPE_MAP&map_attribute=ROADVIEW)와 [네이버 정면](https://map.naver.com/p?c=16.00,0,0,0,adh&p=G8uhwgnBVuhw-UUCNfqBsQ,2,3,80,Float)의 노란 입면에서 흰 창 일곱 곳과 파란 돌출 사각형 일곱 개를 각각 확인했다. 얇은 수평·수직선을 맞추고 왼쪽 상부의 돌출창과 격자를 구분했다. r1 간판의 문자·위치·크기 인수를 유지한다. 간판 두 색, 작은 로고와 현수막은 재현하지 않았다.
- 아래쪽에는 분홍 네 구간이 보인다. 좁은 노란 문을 가운데 두고 왼쪽 두 구간과 오른쪽의 아주 좁은 구간, 오른쪽 끝의 넓은 면을 배치했다. [1211805535, 23°](https://map.kakao.com/?panoid=1211805535&pan=23&tilt=-8&zoom=1&map_type=TYPE_MAP&map_attribute=ROADVIEW)와 1211805538의 330°에서 왼쪽 차양과 문 옆 어두운 유리, 녹색·노란 줄무늬를 대조했다. 분홍은 공통 무광 Crimson으로 근사했다.
- [1211805547, 314°](https://map.kakao.com/?panoid=1211805547&pan=314&tilt=-9&zoom=2&map_type=TYPE_MAP&map_attribute=ROADVIEW)의 동쪽 상부는 노란 돌출 띠와 네모 격자로 이어진다. 흰 직사각형은 면만 표시했다. 동측 기존 추정 창을 정리했으나 가린 저층의 개구 여부는 미확정이다. 서쪽은 흰 상단에 한정해 기존 추정 창을 제거했다. 북면과 건물 뒤쪽, 지붕 재질과 기존 장비는 유지했다. 뒤쪽의 흰 곡선 지붕은 가일로 10 B_445로 구분했다.

## 가일로 12 · 갈현동 13-50

[한국건축가협회 작품 설명](https://www.kia.or.kr/data/works.php?code=works&idx=12830&page=165&ptype=view)의 대지 269㎡와 3층, 도로측 후퇴와 안쪽 마당을 확인했다. [대한경제 2014-09-17 기사](https://www.dnews.co.kr/uhtml/view.jsp?idxno=201409170908225240678)는 설계와 시공 경위를 대조하는 데 사용했다. 함께 실린 제주 사진은 제외했다.

- [네이버 정면](https://map.naver.com/p?c=16.00,0,0,0,adh&p=v2PDzrDw5WqJdH9f-eMKkQ,-2,13,80,Float)과 [카카오 1211805532, 16°](https://map.kakao.com/?panoid=1211805532&pan=16&tilt=-14&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)에서 남쪽 유백색 난간을 세 칸으로 읽었다. 사각창·낮은 가로창·깊은 개구의 폭과 위치를 조정하고, 상단 두 칸 창과 짧은 난간을 구분했다. 공통 벽돌 PBR을 연속면에 한 번 적용했다. 윗벽과 아래쪽의 벽돌 쌓기 방식 차이는 아직 근사다.
- [카카오 1211801990, 99°](https://map.kakao.com/?panoid=1211801990&pan=99&tilt=-21&zoom=1&map_type=TYPE_MAP&map_attribute=ROADVIEW)에서 서면의 넓은 개구와 회색 문, 벽돌 지지부와 위쪽 화분 네 곳을 대조했다. 담장 하단 수직 골과 왼쪽에 더 낮게 내려오는 벽돌 마감, 담쟁이를 같은 장애물 범위에 두었다. 북면은 1211801999의 119°에서도 수목에 가린다.
- [공개 배치도](https://zippoom.com/부동산/경기-과천시-갈현동-13-50/40ezs5)의 수정일은 2016-11-23으로 표시된다. 촬영일·준공일을 뜻하지 않는다. `fieldPlan`에 파일 URL과 해시를 남겼다. 도면 네 귀퉁이와 지적도 13-50을 아핀 변환으로 대응한 최대 잔차는 약 0.223m다. 도면상 남쪽 본채 선 표본과 GIS 외곽 사이의 최소 거리는 약 3.45m다. 남동쪽 마당에 설정한 표본 사각형은 현행 입체와 약 8.49㎡ 겹친다. 표본은 화면상 차이를 가늠하기 위한 범위이고 실제 마당 면적이나 측량 좌표로 쓰지 않는다.
- 도면과 GIS 외곽의 차이가 커서 외벽의 상대 비례만 조정했다. 본체 위치와 지붕, 마당·계단·출입 경로는 바꾸지 않았다. 동쪽 후퇴부, 가린 후면과 직사각 패널 용도, 담장 높이와 경사는 후속 검수 대상으로 남긴다.

## 수치 검사

```sh
packages/gis/.venv/bin/python -B apps/blender/review-queue/20261216-nagil/field/ten/check.py
```

공공 원본 `TL_SPBD_BULD`의 면적·좌표, 지적도 `LP_PA_BBND`, GIS 삼각망의 지반, 기존 GLB 지표를 사용했다. 실제 GLB의 부품 배열로 시작해 선택한 입면의 제작 함수를 실행하고 별도 생성 정점의 유한성·면 인덱스와 퇴화 여부, 원본 지붕·장비·기단과 본체 좌표의 보존을 대조했다. Blender 전용 글꼴은 호출 인수만 검증했다.

|ID|추가 정점|삼각 분할|지표 대조|
|---|---:|---:|---|
|B_446|3,132|4,316|주출입 유리 아래 144개 표본이 지표 아래 12mm|
|B_5698|9,218|8,828|담장·식재 6,764개 정점이 기존 수평 장애물 경계 이내|

숫자는 제작 함수의 출력량이다. 순차 검수 시 `reviewQueue.views`의 전면·모서리·후면·옥상과 보행 높이에서 간판 가림, 문과 담장의 기단, 층별 후퇴부와 지붕을 확인한다. 공용 원본과 기존 판정, 보행 자료는 변경하지 않았다.

|SHA-256 대상|값|
|---|---|
|r1 제작 모듈|a1d8e894235c12269c4f442b9000dc4894d95b50152234ddef60e638ed41ffe9|
|r1 근거표|d1e61763c85221ea743b0932a92f73cdcd1b5a57f9bcf40097a33621dc31ca2b|
|r1 B_446.blend|fbe9ea0bb7e08f812e2c5dadd220d9063f38dbb6967a012d5d0aeaccf80e3214|
|r1 B_5698.blend|2aa720bad2657f79e768391a5d12d81eb0922a119a74bbbed4402be5be0b2df5|
|가일로 12 배치도|40c82bdfaa13fe77d60e83baeb73b9335c7f3a53f76fd4f11c040212f11c719e|
|후보 제작 모듈|e755e3e0823fcae4b0f8a1813e44c37bd39a8a28a7ae93498f31dfc42ccbc4cf|
|후보 근거표|06cb3ae9c399ffc5119c116d3e573ca5eda7d81e4eb825f9e3c179ced335debe|
|검사 모듈|cfe005c3ff18de8db6cc3b528f638ab7b49f126c0b23dd5ddb00ed7589dcfe40|
