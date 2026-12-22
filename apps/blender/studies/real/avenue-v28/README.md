# 과천대로·가일로 8동 · v28

[지도](https://gwacheon-3d.gabialeo523.chatgpt.site/) · [건물 11동의 판정과 렌더](../avenue-review/README.md) · [네이버 화면별 기록](../../../review-queue/20261216-avenue/field/naver-review.json) · [배포·원본·검증 SHA-256](verification.json)

2026년 12월 17일. r2의 검수 렌더 88장 중 8동 68장은 승인된 범위에 해당한다. 나머지 3동 20장은 보류했다. 이웃 건물이나 수관에 가린 시험 구도는 집계에서 제외하고 [별도 보관](../../../review-queue/20261216-avenue/r2/camera-trials)했다. 카메라가 집 안으로 들어간 경우 GIS 외곽과 시선 교점을 확인해 거리를 조정했다.

## 직접 둘러보기

[이노스피어에서 오페라박물관까지 걷기](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_13192&to=B_472) · [고가교 아래 보도](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=bridge)

| 건물 | 이번에 확인한 입면 | 남은 차이 |
| --- | --- | --- |
| [이노스피어](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13192) | 층에 따라 달라지는 세로 외장판과 유리 띠, 모서리 발코니, 입구와 유스월드 표지 | 북동 계단의 높이 차이는 지표와 함께 재조사한다. |
| [과천대로12다길 23](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13611&view=back) | 표찰과 현관, 실외기와 난간, 남면의 세로재와 통창 | 옥상 가림판과 지붕 경사는 확정하지 않았다. |
| [오페라박물관 전시동](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_472) | 정원 쪽 아치와 계단 여섯 단, 반원통 지붕과 원창, 남쪽과 동쪽의 서로 다른 영문 표시 | 사진의 방위 대응과 계단·테라스는 추정이다. 북쪽은 미확인이다. |
| [가일로 8](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_447) | 왼쪽 기둥의 8 표지, 간판과 조명, 셔터와 경사판 | 정비칸의 내부 진입은 열지 않았다. |
| [가일로 36-1](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_7726) | 북쪽 창과 홈통, 동쪽 원형 무늬 난간과 실외기 | 배치도의 꺾인 용마루 및 평탄부와 기존 지붕의 차이가 남는다. |
| [가일로 48](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_471) | 삼각 유리창 두 개, 오른쪽 큰 창의 세 칸, 출입문과 기단 석재 | 교육동과 56번 전시동을 구분했다. 작은 글씨와 후면은 미확인이다. |
| [과천대로6길 75](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12891) | 샌드로그 두 출입면과 녹색 줄무늬 차양, 흰 간판, 75번 표찰 | 6월 거리 영상에는 없었던 간판과 차양은 10월 게시 사진을 근거로 했다. 개점일은 확정하지 않았다. |
| [과천대로6길 74](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13032) | 두 유리문과 표지, 위층 세로창과 실외기 | 배관 깊이와 상층 후퇴부는 사진 비례로 잡았다. |

## 검증 범위

- [도시 비교](checks/compare.log)에서 도형 435개의 원점과 대장값, 대상 외 노드 10,920개와 삼각형 6,653,854개를 대조했다. 보류한 3동은 v27과 같다.
- 새 충돌 도형 14개가 차단한 격자 67칸을 개별 외곽선과 비교했다. 이노스피어 출발·도착 기준점은 남쪽으로 2m 옮겼다. 분리된 격자는 없으며 [435개 목적지와 870개 경로](checks/routes.log), 16,900쌍의 참조 지점을 검사했다. 실제 실내 출입을 보증하지 않는다.
- [공개 파일 확인](checks/public.log)에서 익명으로 도시 15개 조각과 371개 건물별 파일을 복원했다. [갈현고가교 지상 접지](checks/mask.log), [지도 카메라](checks/view.log), [웹·로컬 Workers 검사](checks/map-check.log)를 확인했다. 언리얼은 지도 완료까지 보류했다.

[가일1로 29·30과 과천대로 157의 보류 수정안](../../../review-queue/20261216-avenue/refinements/README.md)은 v28과 분리했다.

## 편집용 파일과 실제 공개 화면

[승인한 8동의 개별 Blender 파일과 재질 21종 ZIP](Gwacheon-v28-8.zip) · [추출 및 재검사 도구](pack.py) · [전시동 브라우저 다운로드 파일별 해시](checks/download.log)

압축을 풀고 pbr 디렉터리를 건물 파일 옆에 둔다. 각 건물은 편집하기 쉽게 자체 원점에 두었고 원래 좌표와 추정 지반 표고는 메타데이터에 남겼다. 이 ZIP은 승인된 웹 배포본에서 동일한 바이트로 골라 로컬 전달용으로 묶었다. 전체 도시 지도는 별도 파일이다.

| [공개 전시동](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_472) | [공개 갈현고가교 아래 보행](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=bridge) |
| --- | --- |
| ![전시동](checks/opera28.jpg) | ![보도](checks/v28-under.jpg) |
| 로컬 빌드의 이노스피어 출발 안내 | 로컬 빌드의 샌드로그 검색과 단독 보기 |
| ![경로](checks/route28.jpg) | ![점포](checks/local-sand.jpg) |

## 압축과 복원

최초 파일 합은 267,931,955바이트였지만 Sites용 tar의 압축 해제 크기는 268,793,856바이트였다. 업로드 한도를 넘어 저장이 거절됐다. 건물 파일 안의 공통 구간을 분리한 뒤 정적 파일 합은 264,210,757바이트, [전체 tar](checks/expanded.log)는 265,185,280바이트가 됐다. 여유는 3,250,176바이트다. 이 방식은 캐시가 비어 있을 때 한 동마다 최대 5건의 추가 요청을 사용한다.

[다운로드 복원 검사](checks/zip.log)는 371개 파일과 재질 27종, 총 4,346개 항목을 원본 ZIP과 비교한다. [실제 서비스](checks/public.log)의 539회 요청은 지도 링크와 경로 쿼리까지 포함한다. 빌드한 정적 파일은 538개다.
