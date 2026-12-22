# 가일로 15-3 봄 갤러리 · 공개판 v26

[앞에서 걷기](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_8805) · [출처 사진과 촬영점](../gail-review/field/spring-evidence.json) · [수정 전후 시험](../../../review-queue/20261216-gail/refinements/trial-cafe-01/README.md) · [승인 기록](../../../review-queue/20261216-gail/rechecks/r4/decisions/B_8805.json) · [배포와 재검증 해시](verification.json)

![공개판 가일로 15-3](checks/cafe.jpg)

12월 16일 공개 후 17일 같은 버전을 로그인 없이 다시 확인했다. v24에서 출입문 양쪽에 보이던 벽돌 줄눈을 없앴다. 갈색 널 열네 개 중 열 개의 재질을 바꾸고 오른쪽 마름모의 회색과 검은색을 구분했다. 재질은 사진을 바탕으로 조정한 근사값이다. 실제 수종, 반사율, 출입 가능 여부는 미확인이다.

- 별도 사본 r4의 새 렌더 9장을 검수했다. [정면](../../../review-queue/20261216-gail/rechecks/r4/renders/B_8805/spring-a-portal.png) · [나무문](../../../review-queue/20261216-gail/rechecks/r4/renders/B_8805/leaves.png) · [마름모](../../../review-queue/20261216-gail/rechecks/r4/renders/B_8805/tiles.png)
- [지도 대조](checks/compare.log)에서 재질이 달라진 삼각형은 178개다. GIS 435개와 비대상 노드 10,890개, 삼각형 6,721,584개가 유지됐다. 두 문 충돌선과 출발·도착점, 보행 격자는 v25와 같다. [경로 870개와 지점 16,900쌍](checks/routes.log)을 검사했다.
- [공개판](checks/public.log)에서 도시 14조각과 편집 파일 371개를 복원해 원본과 비교했다. [로컬 Workers](checks/check.log)도 독립적으로 시험했다. 언리얼은 작업 범위에서 제외했다.

## 갈현고가교 재확인

[지도에서 찾기](https://gwacheon-3d.gabialeo523.chatgpt.site/?bridge=galhyeon) · [고가교 아래 보행](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=bridge) · [단독 보기](https://gwacheon-3d.gabialeo523.chatgpt.site/galhyeon)

| 지도에서 검색 | 입체 표시 끄기 | 교량 단독 |
| --- | --- | --- |
| ![지도](checks/bridge.jpg) | ![평면](checks/off.jpg) | ![단독](checks/alone.jpg) |
| ![과천대로 보도](checks/below.jpg) | ![점프](checks/jump.jpg) | ![착지](checks/land.jpg) |

검색 결과로 교량에 이동해 입체 표시를 껐다 켰다. 아래 보도에서 점프·착지와 전진 후 지도에 복귀하고 단독 화면을 확인했다. 높이·위치·사면은 추정치다. A2 오른쪽은 추가 확인이 필요하며 길 안내는 지상에 한한다.
