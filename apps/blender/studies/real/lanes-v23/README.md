# 골목 주택·상가 12동 · 공개판 v23

[센타우리 앞에서 걷기](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_13071) · [원하우스 입구](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_7725&view=front) · [갈현고가교](https://gwacheon-3d.gabialeo523.chatgpt.site/?bridge=galhyeon)

2026년 12월 16일 공개 Sites에 20261216-lanes의 r5 중 12개 동을 반영했다. [검수 렌더 82장과 촬영 근거](../lanes-review/README.md), [판정·배포·원본 해시](verification.json), [보존한 이전 도시와 지도](../../../review-queue/20261216-lanes/baseline/sha256.json)를 함께 확인할 수 있다.

## 건물별 확인 범위

주소를 누르면 공개 지도의 해당 건물로 이동한다. 높이는 건축물대장 값이다. 지반은 주변 지형을 토대로 추정했다. 간판 표기는 촬영 당시의 모습이고 현행 영업 여부는 미확인이다.

| 건물 | 대장 높이 | 확인한 외관 | 검수 |
| --- | ---: | --- | ---: |
| [과천대로6마길 26](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13053&view=front) | 15.95 m | 카라하우스 북동면의 박공 창과 문패, 기둥과 가게 전면 | [7장](../../../review-queue/20261216-lanes/r5/renders/B_13053/) |
| [과천대로6마길 18](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12915&view=front) | 19.65 m | 이림홈의 잔벽돌·난간과 조명, 가려졌던 하단 문구 | [6장](../../../review-queue/20261216-lanes/r5/renders/B_12915/) |
| [과천대로6나길 155](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13275&view=front) | 16.3 m | 빌라로사 북동측 아치와 남서측 서점 유리·차양 | [8장](../../../review-queue/20261216-lanes/r5/renders/B_13275/) |
| [과천대로6나길 153](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13071&view=front) | 14.6 m | 센타우리의 창 둘레·차양 글자와 반대편 점포 간판 | [10장](../../../review-queue/20261216-lanes/r5/renders/B_13071/) |
| [가일로 36](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_7725&view=front) | 13.0 m | 원하우스의 세 번 접히는 유리, 시공 항목 표기와 안쪽 세 계단 | [7장](../../../review-queue/20261216-lanes/r5/renders/B_7725/) |
| [가일1로 32](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13951&view=front) | 8.28 m | 남면 상가창 여섯 칸과 오른쪽 긴 유리·양문·32 표지 | [5장](../../../review-queue/20261216-lanes/r5/renders/B_13951/) |
| [과천대로6라길 34](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12192&view=front) | 16.34 m | 우버하우스의 밝은 세로 줄눈, 녹색 차양과 논술 교습소 | [7장](../../../review-queue/20261216-lanes/r5/renders/B_12192/) |
| [과천대로6라길 33](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13174&view=front) | 17.016 m | 민디모라의 모따기와 격자 유리, 홈통 두 줄과 코너창 | [6장](../../../review-queue/20261216-lanes/r5/renders/B_13174/) |
| [과천대로6나길 20](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14111&view=front) | 15.25 m | 북동측 검은 창과 모서리를 돌아가는 주황색 하단 시트 | [6장](../../../review-queue/20261216-lanes/r5/renders/B_14111/) |
| [과천대로6나길 78-11](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13091&view=front) | 18.9 m | 서북측 두 가지 창 폭과 검은 난간, 남서측 곡면 점포 | [7장](../../../review-queue/20261216-lanes/r5/renders/B_13091/) |
| [과천대로6라길 6](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12171&view=front) | 15.019 m | 보정골의 흰 타일과 상부 박공선, 붉은 도장과 녹색 네잎 표지 | [8장](../../../review-queue/20261216-lanes/r5/renders/B_12171/) |
| [과천대로7마길 19](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13273&view=front) | 17.72 m | 동남동측 긴 회흑색 벽돌, 밝은 기둥과 건물번호 19 | [5장](../../../review-queue/20261216-lanes/r5/renders/B_13273/) |

## 전후 대조

- 12개 동의 외장 부품 420개를 이관했다. [GLB 대조](checks/compare.log)에서 435개 도형의 좌표와 대장 높이, 기존 기단과 지붕을 확인했다. 나머지 노드 10,193개와 삼각형 6,369,201개를 보존했다. 미확인 실내와 가려진 측후면·옥상 장비는 승인 범위 밖이다.
- 원하우스의 새 계단 투영 한 곳을 충돌선에 넣었다. 첫 비교에서 모서리 교점 1개가 1mm 달랐다. 보행 생성기는 새 장애물을 먼저 mm 단위로 맞춘 뒤 합치고, 비교기는 합친 뒤에만 반올림했다. 두 순서를 통일해 대칭차가 0㎡가 됐다. 물리 경계 파일과 검사 허용 오차는 바꾸지 않았다. [회귀 검사](checks/invariants.log)에서 계단 누락과 다른 장소에 추가된 작은 장애물을 각각 거부했다.
- 센타우리 남서쪽 보행 시작점을 조정했다. 435개 지점의 [왕복 경로 870개와 참조 사례 16,900개](checks/routes.log)를 검사했다. [도로](checks/roads.log)와 [하천](checks/rivers.log)도 대조했다. 삼현로 옛 차도와 벌말로 등 기존 조사 보류 구간은 유지했다.
- 재질 [31개 경로](checks/texture.log), [개별 Blender 371개 재열기](checks/individual.log), [압축 전후 ZIP](checks/zip.log)과 [지도·로컬 Workers](checks/map-check.log)를 확인했다. Unreal과 별도 Cloudflare 배포는 진행하지 않았다.
- [기존 v22](checks/v22-snapshot.log)와 [v23 공개 파일](checks/public.log)을 로그인 없이 검사했다. v23은 476회 응답을 대조했다. 도시 14개 조각은 95,239,358바이트에서 222,339,888바이트로 복원했다. 전체 371개 건물의 다운로드를 원본과 비교했고 [고가교 지면 접점 4,014개](checks/mask.log)와 [로더 시험](checks/model.log)도 통과했다. 교량 단독 HTML과 교량 데이터는 v22와 같다.
- 로컬 배포 빌드에서 센타우리의 남서측 점포와 울트라 보행, 보정골 검색과 S.R 하우스 정면, 단독 보기에서 고가교 복귀를 확인했다.
- [공개판의 센타우리에서 가일로 36까지](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_13071&to=B_7725) 목적지 검색에서 가일로 36과 36-1이 구분됐다. v23에서 안내를 시작할 때 1.55km와 차도 구간 약 25m가 표시됐다. 안내를 끝내면 출발점으로 지정한 주소만 남고 콘솔 오류는 없었다. 경로 거리는 모델 기준이다.
