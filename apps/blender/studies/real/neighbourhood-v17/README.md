# 근린시설·주택 6개 동 · 공개판 v17

2026년 12월 16일 [과천지식정보타운 지도](https://gwacheon-3d.gabialeo523.chatgpt.site/)에 **승인된 6개 동**을 반영했다. [r2 검토 갤러리](../neighbourhood-review/README.md)의 12동 중 아래 6동의 렌더 33장이 이관 근거다. 보류 6동은 이전판의 건물 정보를 유지했다. **갈현고가교의 입체화는 v17에 포함되지 않았다.**

## 반영한 건물

주소를 누르면 공개 지도에서 해당 건물이 열린다. 각 판정은 거리 영상과 사진에서 확인된 외관에 한정한다. 현재 영업 여부와 실내 출입, 실제 보행 조건은 현장에서 확인하지 않았다.

| 공개 지도 | 판정과 확인 범위 | 남은 차이와 가림 |
| --- | --- | --- |
| [가일로 15-9](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_10191&view=front) | [ITEMSHOP 간판, 유리 상가, 차양과 주차 가드](../../../review-queue/20261216-neighbourhood/r2/decisions/B_10191.json) | 모서리가 이웃 벽에 가렸다. 실물의 3층 좁은 창은 더 왼쪽에 있다. |
| [찬우물로 24-6](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11931&view=front) | [INTREE 표지, 동측 처마와 격자창, 서측 문](../../../review-queue/20261216-neighbourhood/r2/decisions/B_11931.json) | 벽돌과 석재가 사진보다 어둡다. 지붕과 작은 상호는 미확인이다. |
| [찬우물로 30](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_7564&view=front) | [나무와사람들 쇼룸의 혼합 벽돌, 유리 모서리와 간판](../../../review-queue/20261216-neighbourhood/r2/decisions/B_7564.json) | 간판의 주황색이 옅다. 후면 창과 옥탑 위치는 추정이다. |
| [과천대로7바길 12](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13511&view=front) | [모따기 기둥, 흰 외장 줄눈과 모서리 창](../../../review-queue/20261216-neighbourhood/r2/decisions/B_13511.json) | 저층 고창 구분이 약하고 나무가 옆면 일부를 가린다. |
| [과천대로7다길 16](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14131&view=front) | [유리와 고창, 난간, 흰 석판과 창 배열](../../../review-queue/20261216-neighbourhood/r2/decisions/B_14131.json) | 4층 소형 개구 두 곳이 높다. 상단 돌출부 치수는 추정이다. |
| [과천대로12길 51](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13172&view=front) | [조적 기둥과 상가 유리문 두 곳, 상층 난간](../../../review-queue/20261216-neighbourhood/r2/decisions/B_13172.json) | 차량과 나무가 가리는 부분, 실제 보행로 경사는 미확인이다. |

## 보류한 건물

[과천대로6라길 3](../../../review-queue/20261216-neighbourhood/r2/decisions/B_13173.json)은 저층 모서리 곡선, [6라길 23](../../../review-queue/20261216-neighbourhood/r2/decisions/B_13851.json)은 박공 뒤 사각 벽, [가일1로 14](../../../review-queue/20261216-neighbourhood/r2/decisions/B_3844.json)는 격자창과 돌 마감을 다시 대조해야 한다.

[과천대로7바길 4](../../../review-queue/20261216-neighbourhood/r2/decisions/B_13291.json)는 돌출창과 발코니, [7다길 8](../../../review-queue/20261216-neighbourhood/r2/decisions/B_13052.json)은 간판 바탕과 세로창, [6나길 175](../../../review-queue/20261216-neighbourhood/r2/decisions/B_11937.json)는 편의점 간판의 배색과 지상부 후퇴 폭이 재검 대상이다.

## 지도 이관과 보행 검사

- [지도 전용 이관 기록](../../../generated/20261216-neighbourhood-r2-map/manifest.json)과 [이전 기준본](../../../review-queue/20261216-neighbourhood/baseline/sha256.json)을 구분했다. [이관 비교](checks/compare.log)에서 도형 435개를 검사하고 변경 범위 밖 노드 10,035개와 삼각형 5,985,089개가 일치함을 확인했다.
- 6동의 하단 모서리 383개를 각각 9점에서 대조했다. 모형 지표와 맞물린 깊이는 11.7~22.5mm였다. [개별 편집 파일 371개](checks/individual.log)는 다시 열어 건물 연결, 지역 원점과 높이를 확인했다.
- [경로 검사](checks/routes.log)에서 보행 격자 2,232,809칸과 도착점 435개가 연결됐다. 구역 경로 870개와 기준점 16,900쌍을 검사했다. 이번 이관 범위의 새 장애물은 1개다. [도로 비교](checks/roads.log)에서 삼현로 두 구간은 중심선과 노면의 차이가 남아 있어 재확인이 필요하다.

## 공개 다운로드

[로컬 지도 빌드](checks/map-build.log)와 [Workers 모의 실행](checks/map-check.log) 결과를 [공개 다운로드 로그](checks/public.log)와 구분했다. [빌드 목록](checks/tested.json)의 정적 파일 433개 중 호스팅 설정용 `_headers`를 제외한 432개 응답을 로그인 없이 확인했다. HTML 3개는 에셋 참조를, 개별 Blender 파일 371개를 포함한 에셋은 파일 내용을 대조했다.

도시 모델 13개 조각을 전송량 99,526,282바이트에서 208,214,816바이트로 복원했다. [검증 기록](verification.json)에 복원한 모델, 판정, 검수 사본, 배포 파일별 SHA-256과 공개 버전·배포 식별자를 연결했다. 소스 커밋은 `09e6ae9177da87d4b8be2589e21de081c0b8d7fa`다.
