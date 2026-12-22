# 과천대로12나길·12다길 입면 검수 · 20261216-north / r3

**전체 6동 · 승인 6동 · 보류 0동 · 판정 대기 0동 · 승인 렌더 51장**

r3 판정만 집계했다. 이전 사본의 판정은 이월하지 않는다. 승인 범위는 판정문을 따르며 공개 지도 반영 여부는 별도로 확인한다.

[현장 사진과 촬영점](../../../review-queue/20261216-north/field/README.md) · [전체 근거와 SHA-256](inspections.json) · [재생성 도구](rebuild.py)

## 사본별 제작 근거

링크의 해시는 SHA-256 앞 12자리다. 외부 사진은 제작 시점의 근거 링크만 남겼다.

### r1 · 승인 0동 · 보류 0동 · 대기 6동

[제작 목록](../../../review-queue/20261216-north/r1/queue.json) · [도시 사본](../../../review-queue/20261216-north/r1/district.blend)

| 건물 | 제작 모듈 | 판독 근거 |
| --- | --- | --- |
| 12다길 3 · 다온당라이프 · 12다길 6 | [daondang.py 917fc4e29d75](../../../review-queue/20261216-north/r1/sources/daondang.py) | [daondang-review.json bf948acb4271](../../../review-queue/20261216-north/r1/sources/daondang-review.json) |
| 12나길 9 · 12다길 11 | [lane12_panels.py 309a87200eac](../../../review-queue/20261216-north/r1/sources/lane12_panels.py) | [lane12-panels-review.json 814e29d61c1d](../../../review-queue/20261216-north/r1/sources/lane12-panels-review.json) |
| 12다길 16 · THE SOUTH · 12다길 19 | [south_houses.py d83fc8232389](../../../review-queue/20261216-north/r1/sources/south_houses.py) | [south-houses-review.json d66cd950743c](../../../review-queue/20261216-north/r1/sources/south-houses-review.json) |

### r2 · 승인 0동 · 보류 6동 · 대기 0동

[제작 목록](../../../review-queue/20261216-north/r2/queue.json) · [도시 사본](../../../review-queue/20261216-north/r2/district.blend)

| 건물 | 제작 모듈 | 판독 근거 |
| --- | --- | --- |
| 12다길 3 · 다온당라이프 · 12다길 6 | [daondang_details.py 36dce92c0e7d](../../../review-queue/20261216-north/r2/sources/daondang_details.py) | [daondang-review.json d38c918c6533](../../../review-queue/20261216-north/r2/sources/daondang-review.json) |
| 12나길 9 · 12다길 11 | [lane12_details.py b01898249f6c](../../../review-queue/20261216-north/r2/sources/lane12_details.py) | [lane12-panels-review.json b932e933cfc6](../../../review-queue/20261216-north/r2/sources/lane12-panels-review.json) |
| 12다길 16 · THE SOUTH · 12다길 19 | [south_houses.py c5141ac29fe3](../../../review-queue/20261216-north/r2/sources/south_houses.py) | [south-houses-review.json c6038c38b7c7](../../../review-queue/20261216-north/r2/sources/south-houses-review.json) |

### r3 · 승인 6동 · 보류 0동 · 대기 0동

[제작 목록](../../../review-queue/20261216-north/r3/queue.json) · [도시 사본](../../../review-queue/20261216-north/r3/district.blend)

| 건물 | 제작 모듈 | 판독 근거 |
| --- | --- | --- |
| 12다길 3 · 다온당라이프 · 12다길 6 | [daondang_details.py db3876b0b258](../../../review-queue/20261216-north/r3/sources/daondang_details.py) | [daondang-review.json 81054dc75b4a](../../../review-queue/20261216-north/r3/sources/daondang-review.json) |
| 12나길 9 · 12다길 11 | [lane12_details.py f0dd178267ca](../../../review-queue/20261216-north/r3/sources/lane12_details.py) | [lane12-panels-review.json 9b44ff97defd](../../../review-queue/20261216-north/r3/sources/lane12-panels-review.json) |
| 12다길 16 · THE SOUTH · 12다길 19 | [south_houses.py 762f4c3b049f](../../../review-queue/20261216-north/r3/sources/south_houses.py) | [south-houses-review.json 26ac77caf283](../../../review-queue/20261216-north/r3/sources/south-houses-review.json) |

## 현장 자료와 r2 제작 근거

r1 이후 다온당과 12나길·12다길 패널의 보완 코드를 별도 모듈로 옮겨 r2를 제작했다. 제작 목록별 원본 해시와 아래 현장 후보 해시를 구분했다. 사진의 출처와 해시는 보관 기록끼리 대조했다. 이번 검사에서는 외부 사진을 다시 내려받지 않았다.

| r1 모듈 | 후보 코드 SHA-256 앞 12자리 | r2 모듈 |
| --- | --- | --- |
| daondang | 94c931881c1f | daondang_details |
| lane12_panels | 021a859a39d5 | lane12_details |
| south_houses | c5141ac29fe3 | south_houses |

[candidate.json](../../../review-queue/20261216-north/field/candidate.json) · [daondang-daon-check.json](../../../review-queue/20261216-north/field/daondang-daon-check.json) · [daondang-evidence.json](../../../review-queue/20261216-north/field/daondang-evidence.json) · [panels-evidence.json](../../../review-queue/20261216-north/field/panels-evidence.json) · [panels-rays.json](../../../review-queue/20261216-north/field/panels-rays.json) · [south-checks.json](../../../review-queue/20261216-north/field/south-checks.json) · [south-evidence.json](../../../review-queue/20261216-north/field/south-evidence.json) · [south-gallery.json](../../../review-queue/20261216-north/field/south-gallery.json) · [south-rays.json](../../../review-queue/20261216-north/field/south-rays.json) · [south-screenings.json](../../../review-queue/20261216-north/field/south-screenings.json) · [README.md](../../../review-queue/20261216-north/field/README.md)

### 테스터커피와 THE SOUTH

테스터커피 게시일과 미래하우징의 EXIF 촬영일을 구분했다. 브랜드 대표 사진은 외장이 달라 제외했다. 미래하우징 실내 복층 사진 3장은 r2 제작 근거에 포함하지 않았다.

| 대상 | 출처 | 시점 | 사진 SHA-256 앞 12자리 | r2 관찰 범위 |
| --- | --- | --- | --- | --- |
| 테스터커피 | [게시물](https://m.blog.naver.com/jaekking/224463660264) | 게시 2026-11-03 | 95e3c73a2235 | 동쪽 하부의 연한 현수막과 검은 창 3구역, 중앙 영문 간판, 위층 창 난간과 배수관. |
| 테스터커피 | [게시물](https://m.blog.naver.com/oofaintmemory/224429405738) | 게시 2026-10-02 | dd03603a2f7a | 북면 입구의 흰색 외장과 붉은 차양, 두 줄의 큰 글자와 아래쪽 좌우 두 문구, 벽등. |
| 테스터커피 | [게시물](https://m.blog.naver.com/haseulla_/224411459082) | 게시 2026-09-14 | ce171e95baf7 | 북면 정면의 4칸 유리와 두 번째 문, 차양 양끝 등, 위층 두 창의 일부. |
| THE SOUTH | [미래하우징](https://miraehousing.co.kr/index/view/5299099) | 촬영 2025-03-17 | 01fa0b67c030 | 남쪽 16 표찰과 전면 가로 벽돌, 2·3층 가는 분할창과 십자, 4층 2·3·3열 창, 박공과 돌출창 |
| THE SOUTH | [미래하우징](https://miraehousing.co.kr/index/view/5299099) | 촬영 2025-03-17 | c6dde113d59b | 금속 우편함, 하부 난간과 상단 등, 기둥 사선 보호대, 주차 천장과 필로티 |
| THE SOUTH | [미래하우징](https://miraehousing.co.kr/index/view/5299099) | 촬영 2025-03-17 | e444e88ce3f2 | 화단을 향한 저층 접이식 긴 유리문과 캐노피, 벽등·하부등. 어두운 옆 건물이 왼쪽이므로 북면으로 추정. |
| THE SOUTH | [미래하우징](https://miraehousing.co.kr/index/view/5299099) | 촬영 2025-03-17 | 99e28bec8def | 다락 내부의 삼각 천장만 확인 |
| THE SOUTH | [미래하우징](https://miraehousing.co.kr/index/view/5299099) | 촬영 2025-03-17 | 3f65bb32502b | 다락 내부와 2칸 돌출창. 외벽 전체 깊이는 미확인. |

## r2 이전 판정 기록

| 건물 | 판정 | 구도 | 판정 렌더 |
| --- | --- | --- | ---: |
| 12다길 3 · 다온당라이프 | [보류](../../../review-queue/20261216-north/r2/decisions/B_12071.json) | [카메라](../../../review-queue/20261216-north/r2/renders/B_12071/cameras.json) | 10 |
| 12다길 6 | [보류](../../../review-queue/20261216-north/r2/decisions/B_13274.json) | [카메라](../../../review-queue/20261216-north/r2/renders/B_13274/cameras.json) | 8 |
| 12나길 9 | [보류](../../../review-queue/20261216-north/r2/decisions/B_14034.json) | [카메라](../../../review-queue/20261216-north/r2/renders/B_14034/cameras.json) | 7 |
| 12다길 11 | [보류](../../../review-queue/20261216-north/r2/decisions/B_14031.json) | [카메라](../../../review-queue/20261216-north/r2/renders/B_14031/cameras.json) | 7 |
| 12다길 16 · THE SOUTH | [보류](../../../review-queue/20261216-north/r2/decisions/B_13531.json) | [카메라](../../../review-queue/20261216-north/r2/renders/B_13531/cameras.json) | 6 |
| 12다길 19 | [보류](../../../review-queue/20261216-north/r2/decisions/B_13431.json) | [카메라](../../../review-queue/20261216-north/r2/renders/B_13431/cameras.json) | 6 |

## r3 건물별 판정

판정문에 경로와 SHA-256이 기록된 이미지만 아래에 표시한다. 권장 구도와 실제 카메라 설정, 판정에 포함되지 않은 렌더는 근거표에서 구분한다.

| 대상 | 판정 | 권장 구도 | 판정 렌더 | 판정 외 렌더 |
| --- | --- | ---: | ---: | ---: |
| 12다길 3 · 다온당라이프 | [승인](../../../review-queue/20261216-north/r3/decisions/B_12071.json) | 9 | 11 | 0 |
| 12다길 6 | [승인](../../../review-queue/20261216-north/r3/decisions/B_13274.json) | 6 | 9 | 0 |
| 12나길 9 | [승인](../../../review-queue/20261216-north/r3/decisions/B_14034.json) | 5 | 7 | 0 |
| 12다길 11 | [승인](../../../review-queue/20261216-north/r3/decisions/B_14031.json) | 6 | 8 | 0 |
| 12다길 16 · THE SOUTH | [승인](../../../review-queue/20261216-north/r3/decisions/B_13531.json) | 5 | 8 | 0 |
| 12다길 19 | [승인](../../../review-queue/20261216-north/r3/decisions/B_13431.json) | 6 | 8 | 0 |

### 12다길 3 · 다온당라이프 · 승인

과천대로12다길 3 · [B_12071 사본](../../../review-queue/20261216-north/r3/B_12071.blend) · [근거](../../../review-queue/20261216-north/r3/sources/daondang-review.json) · [카메라](../../../review-queue/20261216-north/r3/renders/B_12071/cameras.json) · [판정 64542e26a461](../../../review-queue/20261216-north/r3/decisions/B_12071.json)

> 2026년 6월 카카오 1211808518 143°의 북면과 1211888047 292°의 동면을 9~11월 점포 게시물과 대조했다. 3차 사본에서 대형 판재와 동측 상단 난간 3칸, 낮고 긴 3칸 창을 확인했다. 차양의 영문과 앞단의 두 표기, 왼쪽에서 둘째 문, 동면 3·5·2칸과 입체 글자, 서쪽 3 표지를 확인했다. 남측 저층 일부는 B_13131이 가리고 작은 현수막 문자와 옥상 설비는 미확인이다.

서쪽 주택, 북면 테스터커피 차양·출입문, 사선 3칸, 동면 입체문자·격자창과 현수막 · 2026-04 네이버 · 2026-06 카카오 · 2026-09·10·11 방문 게시물 · 2024-07 카카오 비교

판독 표기 · TESTER COFFEE

2026년 9·10월 전면 문 사진과 11월 동측 사선 사진은 게시일을 기준으로 하며 촬영일은 미확인이다. 11월 사진의 입체 글자는 조명에서 붉게 보여 표면색은 6월 도로뷰의 밝은 면과 어두운 측면을 참고했다. 방문 사진의 일부 현수막 세부 글씨와 음식 이미지, 임시 화분은 옮기지 않았다. 사진의 경사 차양 치수·인쇄 위치·서체·등기구·유리 분할 및 가려진 상부는 근사다. 전면의 차양은 도로 경계와 거리를 두었으며 동쪽 상부 일부 난간이 평면 도로 영역 위로 돌출한다. 실제 유효폭·점용·영업 여부는 미확인이다. 판재 모듈과 줄눈 폭, 4층 창의 경계와 창턱 높이는 영상 비례에 따른 추정값이다.

[대표 자료](https://map.kakao.com/?panoid=1211808561&pan=74&tilt=-14&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [주소 자료](https://heyzip.kr/building/4129010300108210000) · [네이버 거리뷰 기존 조사](https://map.naver.com/p?c=16.00,0,0,0,adh&p=K2fFZUYivRSC8SljbR3GTA,90,17,90,0,0,Float) · [카카오 로드뷰 기존 조사](https://map.kakao.com/?panoid=1211808561&pan=74&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [테스터커피 과천갈현점 일반음식점 인허가 재게시](https://db114.kr/place/food/view/F22_3970000_3970000-101-2023-00098) · [과천시 새주소건물](https://www.data.go.kr/data/15146680/fileData.do) · [과천시 연속지적도](https://www.data.go.kr/data/15144894/fileData.do) · [북쪽 붉은 차양의 경사면과 전면 글자, 문과 짙은 벽등](https://map.kakao.com/?panoid=1211808518&pan=143&tilt=-3&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [동쪽 유리창 세 구역과 밝은 입체 간판의 어두운 옆면, 왼쪽 현수막](https://map.kakao.com/?panoid=1211888047&pan=292&tilt=-11&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [모따기 세 칸과 옛 간판, 붉은 차양의 북쪽 귀속](https://map.kakao.com/?panoid=1182604846&pan=233&tilt=-15&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [동쪽 하부의 연한 현수막과 검은 창 3구역, 중앙 영문 간판, 위층 창 난간과 배수관.](https://m.blog.naver.com/jaekking/224463660264) · [북면 입구의 흰색 외장과 붉은 차양, 두 줄의 큰 글자와 아래쪽 좌우 두 문구, 벽등.](https://m.blog.naver.com/oofaintmemory/224429405738) · [북면 정면의 4칸 유리와 두 번째 문, 차양 양끝 등, 위층 두 창의 일부.](https://m.blog.naver.com/haseulla_/224411459082)

| [daon-bevel](../../../review-queue/20261216-north/r3/renders/B_12071/daon-bevel.png) | [daon-canopy](../../../review-queue/20261216-north/r3/renders/B_12071/daon-canopy.png) | [daon-corner](../../../review-queue/20261216-north/r3/renders/B_12071/daon-corner.png) |
| --- | --- | --- |
| ![daon-bevel](../../../review-queue/20261216-north/r3/renders/B_12071/daon-bevel.png) | ![daon-canopy](../../../review-queue/20261216-north/r3/renders/B_12071/daon-canopy.png) | ![daon-corner](../../../review-queue/20261216-north/r3/renders/B_12071/daon-corner.png) |

| [daon-east-grid](../../../review-queue/20261216-north/r3/renders/B_12071/daon-east-grid.png) | [daon-east-upper](../../../review-queue/20261216-north/r3/renders/B_12071/daon-east-upper.png) | [daon-east](../../../review-queue/20261216-north/r3/renders/B_12071/daon-east.png) |
| --- | --- | --- |
| ![daon-east-grid](../../../review-queue/20261216-north/r3/renders/B_12071/daon-east-grid.png) | ![daon-east-upper](../../../review-queue/20261216-north/r3/renders/B_12071/daon-east-upper.png) | ![daon-east](../../../review-queue/20261216-north/r3/renders/B_12071/daon-east.png) |

| [daon-north](../../../review-queue/20261216-north/r3/renders/B_12071/daon-north.png) | [daon-west-pilot](../../../review-queue/20261216-north/r3/renders/B_12071/daon-west-pilot.png) | [daon-west](../../../review-queue/20261216-north/r3/renders/B_12071/daon-west.png) |
| --- | --- | --- |
| ![daon-north](../../../review-queue/20261216-north/r3/renders/B_12071/daon-north.png) | ![daon-west-pilot](../../../review-queue/20261216-north/r3/renders/B_12071/daon-west-pilot.png) | ![daon-west](../../../review-queue/20261216-north/r3/renders/B_12071/daon-west.png) |

| [north12071-rear](../../../review-queue/20261216-north/r3/renders/B_12071/north12071-rear.png) | [north12071-roof](../../../review-queue/20261216-north/r3/renders/B_12071/north12071-roof.png) |
| --- | --- |
| ![north12071-rear](../../../review-queue/20261216-north/r3/renders/B_12071/north12071-rear.png) | ![north12071-roof](../../../review-queue/20261216-north/r3/renders/B_12071/north12071-roof.png) |


### 12다길 6 · 승인

과천대로12다길 6 · [B_13274 사본](../../../review-queue/20261216-north/r3/B_13274.blend) · [근거](../../../review-queue/20261216-north/r3/sources/daondang-review.json) · [카메라](../../../review-queue/20261216-north/r3/renders/B_13274/cameras.json) · [판정 29807a277fff](../../../review-queue/20261216-north/r3/decisions/B_13274.json)

> 카카오 1211808559 256°와 1211808555 327°, 1211808553 23°를 대조했다. 동쪽의 작은 유리문과 큰 옆 유리, 벽돌 기둥과 지지부, 회색 창대 위 반원창이 r2보다 실물과 가깝다. 1211808561에서 보인 북면 작은 두 창과 검은 배관은 유지했다. 회색 줄눈의 반복과 다락 박공선은 근사이고 지붕 전체 형상·주차부 깊이·통행과 후면 일부는 미확인이다.

6번지 동면 회색 줄눈벽돌과 검은 유리문, 경사 징크 띠·남동 사선 아치창 및 남측 두 창 구역 · 2026-04 네이버 · 2026-06 카카오

1층 학원과 주거 계단실 용도는 대장 재게시에서 대조했다. 루엘음악학원의 교육청 등록일은 2026-10-22이며 관찰한 거리 사진보다 늦어 간판에 사용하지 않았다. 공개된 입면도나 창호 치수도는 확인되지 않았다. 두 점포창은 건물 한 동의 창 두 구간으로 처리하고 점포 수나 출입구 위치를 확정하지 않았다. 벽돌 톤·줄눈, 난간 폭·방향, 다락창·개폐창, 반원 곡률과 배수관 상세는 추정이다. 북쪽 작은 창의 위치·크기·개폐 여부와 배관 단면 및 위치, 개방부 깊이는 추정이다. 별도 상호와 실제 통행구는 추가하지 않았다. 올리브빛 회색은 기존 공용 재질의 중성 회색 범위로 근사했다. 상부 꼭지와 개구부 폭, 세로 벽돌 수, 사선 창턱의 기준 높이는 실측값이 아니다.

[대표 자료](https://map.kakao.com/?panoid=1211808559&pan=256&tilt=-14&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [주소 자료](https://heyzip.kr/building/4129010300108200006) · [네이버 거리뷰 기존 조사](https://map.naver.com/p?c=16.00,0,0,0,adh&p=eSMpluEyjlg6VkXDyyAHTg,270,14,90,0,0,Float) · [카카오 로드뷰 기존 조사](https://map.kakao.com/?panoid=1211808559&pan=256&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [루엘음악학원 교육청 등록 재게시. 거리 사진보다 뒤의 등록](https://classup.io/academies/neis-j10-3000086020/%EB%A3%A8%EC%97%98%EC%9D%8C%EC%95%85%ED%95%99%EC%9B%90) · [과천시 새주소건물](https://www.data.go.kr/data/15146680/fileData.do) · [과천시 연속지적도](https://www.data.go.kr/data/15144894/fileData.do) · [남동 모서리 사선면](https://map.kakao.com/?panoid=1211808555&pan=327&tilt=-13&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [남면 두 점포창과 경계](https://map.kakao.com/?panoid=1211808553&pan=23&tilt=-10&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [북측 동쪽 면 개방주차·작은 창·배관](https://map.kakao.com/?panoid=1211808561&pan=239&tilt=-18&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [북쪽 동 사이의 짧은 벽과 홈은 판독 보류](https://map.kakao.com/?panoid=1211808512&pan=177&tilt=-10&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)

| [da6-arch-sill](../../../review-queue/20261216-north/r3/renders/B_13274/da6-arch-sill.png) | [da6-bevel](../../../review-queue/20261216-north/r3/renders/B_13274/da6-bevel.png) | [da6-east-door](../../../review-queue/20261216-north/r3/renders/B_13274/da6-east-door.png) |
| --- | --- | --- |
| ![da6-arch-sill](../../../review-queue/20261216-north/r3/renders/B_13274/da6-arch-sill.png) | ![da6-bevel](../../../review-queue/20261216-north/r3/renders/B_13274/da6-bevel.png) | ![da6-east-door](../../../review-queue/20261216-north/r3/renders/B_13274/da6-east-door.png) |

| [da6-east](../../../review-queue/20261216-north/r3/renders/B_13274/da6-east.png) | [da6-north-east](../../../review-queue/20261216-north/r3/renders/B_13274/da6-north-east.png) | [da6-south](../../../review-queue/20261216-north/r3/renders/B_13274/da6-south.png) |
| --- | --- | --- |
| ![da6-east](../../../review-queue/20261216-north/r3/renders/B_13274/da6-east.png) | ![da6-north-east](../../../review-queue/20261216-north/r3/renders/B_13274/da6-north-east.png) | ![da6-south](../../../review-queue/20261216-north/r3/renders/B_13274/da6-south.png) |

| [north13274-rear](../../../review-queue/20261216-north/r3/renders/B_13274/north13274-rear.png) | [north13274-roof](../../../review-queue/20261216-north/r3/renders/B_13274/north13274-roof.png) | [north13274-side](../../../review-queue/20261216-north/r3/renders/B_13274/north13274-side.png) |
| --- | --- | --- |
| ![north13274-rear](../../../review-queue/20261216-north/r3/renders/B_13274/north13274-rear.png) | ![north13274-roof](../../../review-queue/20261216-north/r3/renders/B_13274/north13274-roof.png) | ![north13274-side](../../../review-queue/20261216-north/r3/renders/B_13274/north13274-side.png) |


### 12나길 9 · 승인

과천대로12나길 9 · [B_14034 사본](../../../review-queue/20261216-north/r3/B_14034.blend) · [근거](../../../review-queue/20261216-north/r3/sources/lane12-panels-review.json) · [카메라](../../../review-queue/20261216-north/r3/renders/B_14034/cameras.json) · [판정 07cffb4dda8c](../../../review-queue/20261216-north/r3/decisions/B_14034.json)

> 1211808516 228°와 1211808514 204°의 북동 사선과 밝은 상단을 재대조했다. r3의 2·3층 좁은 창과 흰 띠, 4층 가로창과 세로 슬롯·다락 작은 두 칸이 확인된다. r2의 임의 밝은 점무늬가 없어졌고 1211808559 296°에서 본 창과 배관, 하단 유리와 9 표지가 구분된다. 북서면과 경사진 지붕 끝·입점 상호 및 실내는 보류한다.

과천대로12나길 9 북측·동측·남측의 창과 패널, 북동 사선의 흰 띠와 2·3층 가로창 · 2026-04 네이버 · 2026-06 카카오

판독 표기 · 9

카카오 영상에서 보이는 북동 모서리는 사선이나 지도는 직각에 가까운 하나의 꼭짓점이다. 5번 꼭짓점을 보존하고 양 벽 끝에만 외부 사선 창틀과 층별 가로창을 맞췄다. 실제 절취 폭을 재현한 도형은 아니다. 각 유리의 폭·마감·반사, 띠 사이 간격, 지지 고정구·필로티 깊이, 배수관 위치와 다락 치수는 미실측이다. 북면 상층의 창 배치·남면 창 폭과 색의 경계는 사진 비례에 따른 추정이다. 동면 추가 사선 시점에서 밝은 가로선 4~5줄이 구분되나 전부라는 근거가 없어 기존 정면 대조 수를 유지했다. 101호 갈현이룸태권도 인허가일 2026-10-07은 거리 사진보다 늦어 상호를 적용하지 않았다. 회색 판 접합부 폭과 턱, 밝은 마감의 시작 높이, 4층 및 다락창의 폭·높이는 시야에 따른 근사다. 사선 2·3층에 가로창이 한 곳씩 있고 사선 4층에는 창을 넣지 않았다.

[대표 자료](https://map.kakao.com/?panoid=1211808514&pan=194&tilt=-14&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [주소 자료](https://heyzip.kr/building/4129010300108200005) · [네이버 거리뷰 북측](https://map.naver.com/p?c=16.00,0,0,0,adh&p=7PiJxYFjWKyJRqmwMiMQAA,181,14,90,0,0,Float) · [카카오 로드뷰 기존 조사](https://map.kakao.com/?panoid=1211808514&pan=194&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [건축물대장 면적·용도 대조](https://zippoom.com/%EB%B6%80%EB%8F%99%EC%82%B0/%EA%B2%BD%EA%B8%B0-%EA%B3%BC%EC%B2%9C%EC%8B%9C-%EA%B0%88%ED%98%84%EB%8F%99-820-5/rt9b10) · [과천시 새주소건물](https://www.data.go.kr/data/15146680/fileData.do) · [과천시 연속지적도](https://www.data.go.kr/data/15144894/fileData.do) · [갈현이룸태권도 101호 인허가 재게시. 거리사진 뒤의 등록](https://db114.kr/place/life/%EA%B2%BD%EA%B8%B0/%EA%B3%BC%EC%B2%9C%EC%8B%9C/%EC%B2%B4%EC%9C%A1%EB%8F%84%EC%9E%A5%EC%97%85) · [동측 주소판·기둥·창과 흰 배수관](https://map.kakao.com/?panoid=1211808561&pan=281&tilt=-12&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [동면 상층의 검은 창 세 군과 흰 배수관 둘, 수평띠 일부. 남면은 짙은 저층과 밝은 두 층, 층별 창 두 열과 짧은 경사 상단.](https://map.kakao.com/?panoid=1211808559&pan=296&tilt=-19&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [북면 오른쪽 큰 벽의 4층 창과 다락 가로창, 모따기쪽은 2·3층 작은 가로창만 보임.](https://map.kakao.com/?panoid=1211808514&pan=204&tilt=-31&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [북동 사선에서 돌아가는 흰 줄눈과 1층 유리, 2·3층 작은 가로창 각 하나. 4층은 회색 벽과 줄무늬만 보임.](https://map.kakao.com/?panoid=1211808516&pan=228&tilt=-20&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)

| [na9-corner](../../../review-queue/20261216-north/r3/renders/B_14034/na9-corner.png) | [na9-door](../../../review-queue/20261216-north/r3/renders/B_14034/na9-door.png) | [na9-east](../../../review-queue/20261216-north/r3/renders/B_14034/na9-east.png) |
| --- | --- | --- |
| ![na9-corner](../../../review-queue/20261216-north/r3/renders/B_14034/na9-corner.png) | ![na9-door](../../../review-queue/20261216-north/r3/renders/B_14034/na9-door.png) | ![na9-east](../../../review-queue/20261216-north/r3/renders/B_14034/na9-east.png) |

| [na9-north](../../../review-queue/20261216-north/r3/renders/B_14034/na9-north.png) | [na9-southeast](../../../review-queue/20261216-north/r3/renders/B_14034/na9-southeast.png) | [north14034-roof](../../../review-queue/20261216-north/r3/renders/B_14034/north14034-roof.png) |
| --- | --- | --- |
| ![na9-north](../../../review-queue/20261216-north/r3/renders/B_14034/na9-north.png) | ![na9-southeast](../../../review-queue/20261216-north/r3/renders/B_14034/na9-southeast.png) | ![north14034-roof](../../../review-queue/20261216-north/r3/renders/B_14034/north14034-roof.png) |

| [north14034-side](../../../review-queue/20261216-north/r3/renders/B_14034/north14034-side.png) |
| --- |
| ![north14034-side](../../../review-queue/20261216-north/r3/renders/B_14034/north14034-side.png) |


### 12다길 11 · 승인

과천대로12다길 11 · [B_14031 사본](../../../review-queue/20261216-north/r3/B_14031.blend) · [근거](../../../review-queue/20261216-north/r3/sources/lane12-panels-review.json) · [카메라](../../../review-queue/20261216-north/r3/renders/B_14031/cameras.json) · [판정 02aadc7190a0](../../../review-queue/20261216-north/r3/decisions/B_14031.json)

> 1211805682 3°·−24°와 1211805679 16°에서 남측 저층 좌2·우5칸, 위층 판석과 차콜 띠, 다락 수평창을 대조했다. r3에서 무작위 반사점이 사라졌고 중앙 세로창 사이의 띠와 좌측 단차가 구분된다. 동쪽 보조 시점은 신호대를 피하고 기존 시점과 시설물은 유지했다. 경사지붕은 입면선만 맞춰 실제 박공 체적·건물 뒤쪽과 기둥 안은 미확정이다.

과천대로12다길 11 북측 두 벽의 필로티·현관과 검은 창틀, 남면 상가·박공·다락창, 동측 방범창과 배관 · 2026-04 네이버 · 2026-06 카카오

판독 표기 · 11

기단 표고 67.7426m는 지형 추정값이다. 북면 두 도형을 합치지 않았고 필로티 깊이는 외장 음영으로만 표현했다. 밝은 회색 판재의 실제 규격과 광택, 매립등·보호대 간격, 발코니 깊이와 난간 재질, 방범창 위치·단수, 현관 개폐 방향은 추정이다. 사무소라는 대장 용도를 점포 상호로 사용하지 않고 확인한 숫자만 배치했다. 남면 층별 창틀 폭과 창 사이 거리 및 4층 단차의 돌출 깊이는 사진에서 추정했다. 4층 남면 차콜 띠 틀의 폭과 단차, 판의 무광도와 입자, 줄눈 피치는 추정이다. 신호대는 그대로 두고 구도만 보완했다.

[대표 자료](https://map.kakao.com/?panoid=1211808555&pan=172&tilt=-14&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [주소 자료](https://heyzip.kr/building/4129010300108210003) · [네이버 거리뷰 북측](https://map.naver.com/p?c=16.00,0,0,0,adh&p=dbLfcmFGUTjBf4M_9OiUgg,179,14,90,0,0,Float) · [카카오 로드뷰 기존 조사](https://map.kakao.com/?panoid=1211808555&pan=172&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [건축물대장 면적·용도 대조](https://zippoom.com/%EB%B6%80%EB%8F%99%EC%82%B0/%EA%B2%BD%EA%B8%B0-%EA%B3%BC%EC%B2%9C%EC%8B%9C-%EA%B0%88%ED%98%84%EB%8F%99-821-3/t9j4rl) · [과천시 새주소건물](https://www.data.go.kr/data/15146680/fileData.do) · [과천시 연속지적도](https://www.data.go.kr/data/15144894/fileData.do) · [남측의 박공과 띠창·저층 점포창](https://map.kakao.com/?panoid=1211805682&pan=2&tilt=-11&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [동측 수직 배관·방범창과 기둥](https://map.kakao.com/?panoid=1211888034&pan=273&tilt=-9&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [비대칭 박공 아래 가로 2칸 다락창, 차콜색 4층 돌출면의 좌 2칸·가운데 세로창·우측 3분할창.](https://map.kakao.com/?panoid=1211805682&pan=3&tilt=-24&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [서면은 이웃 건물에 가림. 남면 저층 왼쪽 2칸과 돌기둥, 오른쪽 5칸의 검정 테두리 유리와 위층 중앙 큰 두 짝·양 끝 작은 창.](https://map.kakao.com/?panoid=1211805679&pan=16&tilt=-14&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)

| [da11-east-clear](../../../review-queue/20261216-north/r3/renders/B_14031/da11-east-clear.png) | [da11-east](../../../review-queue/20261216-north/r3/renders/B_14031/da11-east.png) | [da11-entry](../../../review-queue/20261216-north/r3/renders/B_14031/da11-entry.png) |
| --- | --- | --- |
| ![da11-east-clear](../../../review-queue/20261216-north/r3/renders/B_14031/da11-east-clear.png) | ![da11-east](../../../review-queue/20261216-north/r3/renders/B_14031/da11-east.png) | ![da11-entry](../../../review-queue/20261216-north/r3/renders/B_14031/da11-entry.png) |

| [da11-north](../../../review-queue/20261216-north/r3/renders/B_14031/da11-north.png) | [da11-south](../../../review-queue/20261216-north/r3/renders/B_14031/da11-south.png) | [da11-west](../../../review-queue/20261216-north/r3/renders/B_14031/da11-west.png) |
| --- | --- | --- |
| ![da11-north](../../../review-queue/20261216-north/r3/renders/B_14031/da11-north.png) | ![da11-south](../../../review-queue/20261216-north/r3/renders/B_14031/da11-south.png) | ![da11-west](../../../review-queue/20261216-north/r3/renders/B_14031/da11-west.png) |

| [north14031-roof](../../../review-queue/20261216-north/r3/renders/B_14031/north14031-roof.png) | [north14031-side](../../../review-queue/20261216-north/r3/renders/B_14031/north14031-side.png) |
| --- | --- |
| ![north14031-roof](../../../review-queue/20261216-north/r3/renders/B_14031/north14031-roof.png) | ![north14031-side](../../../review-queue/20261216-north/r3/renders/B_14031/north14031-side.png) |


### 12다길 16 · THE SOUTH · 승인

과천대로12다길 16 · [B_13531 사본](../../../review-queue/20261216-north/r3/B_13531.blend) · [근거](../../../review-queue/20261216-north/r3/sources/south-houses-review.json) · [카메라](../../../review-queue/20261216-north/r3/renders/B_13531/cameras.json) · [판정 8cbadfaf3a3e](../../../review-queue/20261216-north/r3/decisions/B_13531.json)

> 미래하우징 DSC06741·06747의 남측 16 표지, 금속 우편함과 기둥 보호대·낮은 난간과 창 분할을 확인했다. 1211808541 71°의 서쪽 작은 창 2열, 다락 수평창과 가는 은색 난간이 r3에 보인다. 북쪽 저층은 DSC06725와 비교했으나 그늘과 방위 추정이 남는다. 승인 범위는 이 입면이다. 대장 14.86m와 기존 본체·평지붕을 유지했다. 사진의 금속 박공·우측 돌출창은 상층 간격과 함께 수정할 별도 대상이다.

12다길 16 남측 정면 4→3, 서면 5→4와 북측으로 추정한 7→5의 저층 일부 · 미래하우징 2025-03-17 촬영 · 네이버 2026-04 · 카카오 2026-06

판독 표기 · 16

기단·기존 본체·대장 높이 14.86m와 지붕·설비를 유지한다. 원근에 따른 사진 비례, 글자와 조명 기구의 폭, 화단측 창 귀속·위치·칸 수·돌출 깊이는 미실측이다. 일조 색은 추정이다. 명칭 자체·우편함 문자·컨테이너 표식은 추가하지 않았다. 화면에 보인 화단의 바닥 경계는 보류하고 통행을 열지 않았다. 서면 창의 위치·폭과 난간 높이, 벽돌 규격, 빗물관 직경 및 고정구는 사진 비례 추정이다. 우측 지붕창과 박공 본체는 이 수정에서 제외했다.

[대표 자료](https://map.kakao.com/?panoid=1211808551&pan=349&tilt=-19&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [주소 자료](https://heyzip.kr/building/4129010300108200007) · [네이버 거리뷰 최초 기록](https://map.naver.com/p?c=16.00,0,0,0,adh&p=qrmyG_jbL9PgmielAyaqiA,359,14,90,0,0,Float) · [카카오 로드뷰 최초 기록](https://map.kakao.com/?panoid=1211808551&pan=349&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [네이버 위성지도 위치 링크](https://map.naver.com/p?c=14136193.003,4497196.579,18,0,0,1,dh) · [카카오 스카이뷰 위치 링크](https://map.kakao.com/?urlX=497252&urlY=1087845&map_type=TYPE_SKYVIEW&map_level=2) · [남측 1층과 흑백 기둥](https://map.kakao.com/?panoid=1211808551&pan=349&tilt=0&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [미래하우징 준공 사진과 다락](https://miraehousing.co.kr/index/view/5299099) · [서면 재판독. 흰 회색 벽돌, 작은 세로창 네 개, 다락 2연창, 하단 난간, 남단 수직관](https://map.kakao.com/?panoid=1211808541&pan=71&tilt=-12&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [공개 사진 출처](https://lh3.googleusercontent.com/wySd3ZNQFifCI2oV5g4DW3MdHJqTYTvvz4fG5ajIp1GhNA9uiz7QQBJZH9eMb1in6mBAEIRM8Tp5WHEVUB1cyIpKyYQaWKnxXgjv7P-1IPOFZ6N5c5H7EQ=s0) · [공개 사진 출처](https://lh3.googleusercontent.com/rhxqZ1cGH_DISTUP4IBBnzlI0X8v5OgRwNakmPlmlrFKycIj2NrBHIEZ9VBiJiohE-CXzrksdVjgdKLzMeZNNH7r-qnEaSDo_E8CYvW006m3T6pE8xAdoA=s0) · [공개 사진 출처](https://lh3.googleusercontent.com/n07zT6ANJRtIN2W2ZMNPLQmItlSV_hKIQDeRG7qCFUhrNmUbtdix-xKYZesI0nZzTfojER5orZ1SlAUADAS2gf0Q6ogTqTaFHkFtuqPQ9bcKkDJCEqqbcw=s0) · [공개 사진 출처](https://lh3.googleusercontent.com/wkki63zmTliavZqkvA0ANckidYHxiC5_fpVU5IPuYc7IMma6S8ZQP3z3dnyiC5W5LHjVKIy73nWdoEuQGrRVnNqDHYN5jguATHTePhM9qizyNJIL3diNqQ=s0) · [공개 사진 출처](https://lh3.googleusercontent.com/-Lghb0GhHIL9Fi_pc06J0uNb7xkgyPciJEmUUtfTebO8uKgaBg26qQijkZcrHvvDXbfMdcDideY9F1fjB6HZ7t6qUqqxRDnmcQMeVGcDiWFKVm05L0fnUg=s0)

| [north13531-rear](../../../review-queue/20261216-north/r3/renders/B_13531/north13531-rear.png) | [north13531-roof](../../../review-queue/20261216-north/r3/renders/B_13531/north13531-roof.png) | [north13531-side](../../../review-queue/20261216-north/r3/renders/B_13531/north13531-side.png) |
| --- | --- | --- |
| ![north13531-rear](../../../review-queue/20261216-north/r3/renders/B_13531/north13531-rear.png) | ![north13531-roof](../../../review-queue/20261216-north/r3/renders/B_13531/north13531-roof.png) | ![north13531-side](../../../review-queue/20261216-north/r3/renders/B_13531/north13531-side.png) |

| [south-entry](../../../review-queue/20261216-north/r3/renders/B_13531/south-entry.png) | [south-front](../../../review-queue/20261216-north/r3/renders/B_13531/south-front.png) | [south-full-roof](../../../review-queue/20261216-north/r3/renders/B_13531/south-full-roof.png) |
| --- | --- | --- |
| ![south-entry](../../../review-queue/20261216-north/r3/renders/B_13531/south-entry.png) | ![south-front](../../../review-queue/20261216-north/r3/renders/B_13531/south-front.png) | ![south-full-roof](../../../review-queue/20261216-north/r3/renders/B_13531/south-full-roof.png) |

| [south-north-shop](../../../review-queue/20261216-north/r3/renders/B_13531/south-north-shop.png) | [south-west](../../../review-queue/20261216-north/r3/renders/B_13531/south-west.png) |
| --- | --- |
| ![south-north-shop](../../../review-queue/20261216-north/r3/renders/B_13531/south-north-shop.png) | ![south-west](../../../review-queue/20261216-north/r3/renders/B_13531/south-west.png) |


### 12다길 19 · 승인

과천대로12다길 19 · [B_13431 사본](../../../review-queue/20261216-north/r3/B_13431.blend) · [근거](../../../review-queue/20261216-north/r3/sources/south-houses-review.json) · [카메라](../../../review-queue/20261216-north/r3/renders/B_13431/cameras.json) · [판정 9bfd23dc838b](../../../review-queue/20261216-north/r3/decisions/B_13431.json)

> 1211808543 151°와 1211808547 234°에 맞춰 후퇴면 두 쌍의 창과 검은 가로 띠, 1211808545에서 보인 곡선 루버와 높이가 다른 입구 아치 및 19 표지를 r3 여덟 시점에서 대조했다. 1211805664의 남쪽 U자 창과 갈색 루버도 유지했다. 차도 가까이의 차양·화분 돌출 폭은 축소한 근사이며 깊은 측면·옥상 세부는 미확인이다.

12다길 19 북면의 중앙 아치와 양쪽 계단식 후퇴부, 12길 남면의 U자 창·루버·유리 난간 · 2026-04 네이버 · 2026-06 카카오

판독 표기 · 19

기단·대장 높이·본체·지붕을 유지했다. 정확한 창호·문짝 치수, 줄눈·프레임·재료 색과 돌출 깊이는 사진 비례 추정이다. 도로 수직면을 다듬었으며 건물 내부와 실제 진입 가능 여부는 확인하지 않았다. 북면에 직각인 네 면 24→21·20→17·5→25·4→3과 건물 사이로 이어지는 측벽은 판독하지 않았다. 북쪽 중앙 25→24는 기존 차도와 최소 0.227m 떨어져 있어 금속 차양은 최대 0.212m, 화분은 0.207m 이내의 얕은 입체로 축소했다. 아치 비대칭 폭과 루버 곡률, 난간의 구간·높이와 주차 구간은 추정이다. 화분을 별도 보행 장애물로 추가하지 않았다. 북쪽에서 바라본 좌측은 동쪽, 우측은 서쪽이다. 추가 창과 등·배관의 정확한 치수·위치, 유리 색, 금속 접합부와 판석 줄눈 간격은 추정이다. 위쪽 작은 개구의 용도는 확정하지 않았다. 동쪽 바깥 창의 층별 반복과 가운데 창틀은 지적 외곽 꺾임에 맞춘 가정이다. 배관은 눈에 보이는 범위에서만 나타내고 지면 아래 연결을 만들지 않았다.

[대표 자료](https://map.kakao.com/?panoid=1211808545&pan=192&tilt=-22&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [주소 자료](https://tenant.zaritalk.com/real-residence-review/residence/building/1514854) · [네이버 거리뷰 최초 기록](https://map.naver.com/p?c=16.00,0,0,0,adh&p=m74nySKj3p5xNM44iMeTiA,179,15,90,0,0,Float) · [카카오 로드뷰 최초 기록](https://map.kakao.com/?panoid=1211808545&pan=192&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [네이버 위성지도 위치 링크](https://map.naver.com/p?c=14136154.628,4497160.644,18,0,0,1,dh) · [카카오 스카이뷰 위치 링크](https://map.kakao.com/?urlX=497176&urlY=1087773&map_type=TYPE_SKYVIEW&map_level=2) · [하부 금속 차양, 화분과 주소](https://map.kakao.com/?panoid=1211808545&pan=192&tilt=-4&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [돌출부 좌측 상단과 둥글게 좁아지는 루버](https://map.kakao.com/?panoid=1211808545&pan=192&tilt=-39&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [남쪽 12길 1층 상가, 2~4층 창과 난간](https://map.kakao.com/?panoid=1211805667&pan=340&tilt=-13&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [갈현동 821-7 도로명·4층·근생 용도 재대조](https://heyzip.kr/building/4129010300108210007) · [화면 오른쪽 서편 후퇴 두 면과 검은 천장·원형 등 두 곳](https://map.kakao.com/?panoid=1211808543&pan=151&tilt=-25&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW) · [화면 왼쪽 동편 바깥 가로창과 세로 관·작은 아치](https://map.kakao.com/?panoid=1211808547&pan=234&tilt=-20&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)

| [da19-entry](../../../review-queue/20261216-north/r3/renders/B_13431/da19-entry.png) | [da19-north](../../../review-queue/20261216-north/r3/renders/B_13431/da19-north.png) | [da19-rear](../../../review-queue/20261216-north/r3/renders/B_13431/da19-rear.png) |
| --- | --- | --- |
| ![da19-entry](../../../review-queue/20261216-north/r3/renders/B_13431/da19-entry.png) | ![da19-north](../../../review-queue/20261216-north/r3/renders/B_13431/da19-north.png) | ![da19-rear](../../../review-queue/20261216-north/r3/renders/B_13431/da19-rear.png) |

| [da19-return](../../../review-queue/20261216-north/r3/renders/B_13431/da19-return.png) | [da19-step-east](../../../review-queue/20261216-north/r3/renders/B_13431/da19-step-east.png) | [da19-step-west](../../../review-queue/20261216-north/r3/renders/B_13431/da19-step-west.png) |
| --- | --- | --- |
| ![da19-return](../../../review-queue/20261216-north/r3/renders/B_13431/da19-return.png) | ![da19-step-east](../../../review-queue/20261216-north/r3/renders/B_13431/da19-step-east.png) | ![da19-step-west](../../../review-queue/20261216-north/r3/renders/B_13431/da19-step-west.png) |

| [north13431-roof](../../../review-queue/20261216-north/r3/renders/B_13431/north13431-roof.png) | [north13431-side](../../../review-queue/20261216-north/r3/renders/B_13431/north13431-side.png) |
| --- | --- |
| ![north13431-roof](../../../review-queue/20261216-north/r3/renders/B_13431/north13431-roof.png) | ![north13431-side](../../../review-queue/20261216-north/r3/renders/B_13431/north13431-side.png) |
