# 가일로 56 오페라박물관 과천 전시동 B_472

2026-12-17에 만든 **순차 검수 대기용 소스 후보**다. 20261216-avenue/r1은 유지했다. 이 폴더에는 Blender 사본·렌더·승인·공개본이 없다.

## 동과 방향 대조

[공식 관람 안내](https://omgwacheon.com/ko/visit)의 주소와 대장 110811056, 갈현동 388-1을 대조했다. 기준은 EPSG:5186에서 198450, 534750을 뺀 동·북 좌표와 높이 m다. 건물 중심은 −267.613, 452.996이다. 지상 3층, 대장 높이 10.5m, 기단 추정 표고 58.2609m를 유지한다. 대장·지적 경계·건물 도형 해시는 근거 JSON의 `gis.sourceSHA256`에 있다.

* 전시동과 교육동이 같이 보이는 사진에서 정원 길과 전시 관람 방향을 대조했다. 동남 모서리의 같은 반원통 지붕을 따라 남측의 영문 돌출 표지와 동측 유리의 흰 두 줄 글자를 구분했다. 방문 사진에는 방위·거리 측정값이 없어 각 외벽과 대응한 방향을 추정으로 남겼다.
* 가일로 48 B_471의 삼각 유리창과 가일로 54 B_12411의 벽돌·유리면은 제외했다. 서측 마당의 붉은 획은 보이는 범위만 유지했다. 서쪽 상단 작은 글자와 북측, 남쪽 수목 뒤는 미확인이다.
* 차양이 붉은 사진과 갈색 사진이 있다. 현관과 창 전부가 드러난 4월 1일 게시 사진의 갈색을 선택했다. 게시 순서로 개보수 시점을 판정하지 않았다. 건물 외벽에 정원·가구·보관함·임시 홍보물을 복제하지 않았다.

## 교체 범위와 검사

`gail_opera.py`와 `gail-opera-review.json`은 같은 이름의 제작 모듈과 근거표 **후보**다. 후속 사본에서는 B_472의 서쪽 13→12, 남쪽 12→9, 동쪽 9→8 면에 있는 기존 Facade·Glazing·Trim의 해당 면만 제거한다. 새 Facade·Glazing·Detail·Sign을 붙이고 본체, 기단, Roof_Zinc를 유지한다. 서쪽의 소형 겹처마와 동측의 반원통 지붕을 분리했다. 동쪽 박공은 기존 경사면에 닿도록 두 사면의 끝선을 계산했다. `OPERA MUSEUM`의 A E M O P R S U와 공백은 r1 글꼴에 존재한다. 남측 Obsidian, 동측 Frame의 영문 두 줄씩을 요청한다.

저장소 루트에서 다음 명령을 실행한다.

```sh
packages/gis/.venv/bin/python -B apps/blender/review-queue/20261216-avenue/field/opera/check.py
```

도시 GLB의 본체와 삼각형 지표를 읽어 Python 좌표와 면 인덱스를 점검했다. Blender의 실제 글자 생성은 호출하지 않고 내용과 재질 요청만 기록했다. 추가 부품 최고점은 기단 위 10.492m, 지표 767회 조회 범위는 기단 대비 −0.50435~+0.02941m였다. L자 장애물 후보는 32.274㎡이며 다른 건물 434개와 겹치지 않았다. 별도로 현재 도시의 road_audit.exported street와 교집합 0㎡, 최단 거리 23.42m를 확인했다. 건물과의 접합부에는 1cm를 물렸다. 보행망이나 길 안내 목적지를 변경하지 않았다.

실제 사본에서는 아치 하부·기둥·계단·지붕의 접합, 유리 위 문자와 박공 경계, 나무와 보행 충돌을 다시 확인해야 한다. `opera-garden`, `opera-arch`, `opera-corner`, `opera-lantern`은 추가 구도 후보이다. `opera-south`의 수평 시선 아래에는 높이 미확인 가일로 52 B_474·B_475가 있으므로 현장 시야로 인정하지 않는다.

## 사진과 해시

원본 이미지는 포함하지 않는다. 방문 사진은 글의 게시일과 본문 이미지 순번으로 표시하며 촬영일은 미상이다. 아래 해시는 대조한 이미지의 SHA-256이다. 게시 페이지와 공식 안내의 해시는 JSON에 분리했다. 카카오 촬영월은 2026년 6월이며 파노라마 1211805385의 방위 100°를 사용했다.

- [2026-04-01 게시 · 사진 2](https://m.blog.naver.com/jinlove3749/224230576550) 정원에서 왼쪽 전시동과 오른쪽 교육동을 분리 `a03ba58f9ea3d324604038ef927cf30e0a0d20679e93b606c9d8e3f341beafd7`
- [2026-04-01 게시 · 사진 3](https://m.blog.naver.com/jinlove3749/224230576550) 동측 석재·원창과 아치, 기둥과 현관 계단, 갈색 차양 `41d02f6a68675cdc3577e6a2be20a3a72dde95c9aad821c230c5b42ec2a47f81`
- [2026-04-01 게시 · 사진 27](https://m.blog.naver.com/jinlove3749/224230576550) 테라스 석재 난간과 원형 장식, 창 앞의 이동 가구는 제외 `8ae3643dac10342769fbf3bbd52beb9a45a9677919fd9d4c79d4c25d600dd1dd`
- [2026-05-14 게시 · 사진 1](https://m.blog.naver.com/rchyna/224285546538) 동측 유리 위 흰 영문, 반원통 지붕과 아치 하부 `886510c7a1014196c39313ed546a449c2e49d23f75ab8c828cbff2fa5f7fe456`
- [2026-05-14 게시 · 사진 3](https://m.blog.naver.com/rchyna/224285546538) 갈림길의 전시 관람과 매표소 안내를 분리 `286c9aa4133c68991f78869efdb6948c545013a1e83d7440707d690163b2a5f4`
- [2026-09-20 게시 · 사진 7](https://m.blog.naver.com/aramo555/224417608986) 남측 원창과 창 셋, 돌출 영문 두 줄, 모서리와 원통형 지붕 `f5ad896285f3454a1f0a775034c524c8b74f606ab07696d414cd721c12b4204b`
- [2026-11-13 게시 · 사진 2](https://m.blog.naver.com/mklmkl1/224464849206) 남동 모서리와 두 박공, 서쪽의 붉은 벽돌 별동 `b67cc8a914cd7c305b3e93284f6b8cf4d090931b2dbdb866161f8acdc6cf2eff`
- [2026-06-29 게시 · 사진 10](https://m.blog.naver.com/gccity_blog/224330811248) 교육동의 두 삼각 유리창은 전시동에서 제외 `29349d432272bd9387056f99279ab6d0acd378ac5ece95a4f32a3159f2cdb830`
- [2026-06-19 게시 · 사진 3](https://m.blog.naver.com/u-meta/224320882481) 계단과 난간을 대조하되 붉은 차양 사진과 갈색 차양 사진의 선후 관계는 미확인 `9910400c6bc213c045de126aa390633ab4aa00f497af649883aba16801df6fa6`
- [카카오 100° · 기울기 7° · 확대 2](https://map.kakao.com/?panoid=1211805385&pan=100&tilt=7&zoom=2&map_type=TYPE_MAP&map_attribute=ROADVIEW) `6f5f7ab67aaa54b350c0b0995a30d7d2352549cf85c98a2a91ecb24b42de9d27`
- [카카오 100° · 기울기 -4° · 확대 2](https://map.kakao.com/?panoid=1211805385&pan=100&tilt=-4&zoom=2&map_type=TYPE_MAP&map_attribute=ROADVIEW) `6ced2ae4384c870e8e3b9e1ee45603b1675732d29c4cb6e3c51499c9894912e2`
- [카카오 100° · 기울기 7° · 확대 3](https://map.kakao.com/?panoid=1211805385&pan=100&tilt=7&zoom=3&map_type=TYPE_MAP&map_attribute=ROADVIEW) `fe582fe54a1fee48cd7288e870deb1ab321e03fd6ef79ba5e448a32fbad39e93`
- [카카오 100° · 기울기 -4° · 확대 3](https://map.kakao.com/?panoid=1211805385&pan=100&tilt=-4&zoom=3&map_type=TYPE_MAP&map_attribute=ROADVIEW) `41e934ec0cc9c6c9a785d42fbd488f93779c95be17cb15efabaf756aa7422b86`

## 고정 입력과 후보 SHA-256

- `r1/B_472.blend` `ea30f1642312bc7ce4b5b8db23321be50b321c4e94356e3920b66a1ce8fbf559`
- `r1/queue.json` `e6ad45a6b271baab40774f8673456061ad67c4388f43490c9d8391cd889a0d9e`
- `r1/sources/gail_opera.py` `6579b14918194c51bcb010a83355c8be1213a53533a49425d9f0e7657ab196c8`
- `r1/sources/gail-opera-review.json` `3f6924a8f4ca20825f82d882e746695194748faa89fb11ddd89c374bc5581c07`
- `r1/sources/GwacheonSigns.ttf` `9bfaed8e40092d17dcbbcdd9a5c0b983ea9ef2e9ee3277293ac329dffcc7b78f`
- `gail_opera.py` `42907eaa9410cd06846d706071798d81e6cbcf60bdb46175d8d2ac4eb01c0208`
- `gail-opera-review.json` `71ff3bbfeee392c644ecbf07e95b8488d20abb38ac27c23b4187d1edb11fa98d`
- `check.py` `621a81416ead224a39040ba67d6cd828f26b68466507a489908354b51f14cada`
- `packages/assets/Gwacheon.glb` `d7d320caedbdc67b3cf5d4c70a05928c0c6560de36a5705c43dea77f180f499a`
- `packages/gis/generated/meshes.json` `490431dd280d6d8e6e98198eebeef934301951ae6ce445b06d59d67a1e8d1f0a`
- `packages/gis/generated/terrain.json` `ff28f4df8e7e72e59c461d4572937daeb22239d0322ef9844b5ffd0d622c89ab`
- `packages/gis/generated/gardens.json` `db653c7d53b4830d19cd4a4ce4187460ea52cd8d8e3756fc3f78de59f99a31c8`
