# 과천대로6나길과 가일로 5동 · v29

[공개 지도](https://gwacheon-3d.gabialeo523.chatgpt.site/) · [갈현고가교](https://gwacheon-3d.gabialeo523.chatgpt.site/?bridge=galhyeon) · [아래에서 걷기](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=bridge) · [교량 단독](https://gwacheon-3d.gabialeo523.chatgpt.site/galhyeon)

2026년 12월 17일. [검수 기록](../nagil-review/README.md) 중 승인 5동, 렌더 34장을 기준으로 반영했다. 기준 영상은 네이버 거리뷰 2026년 4월과 카카오 로드뷰 2026년 6월이다. [사진·도면 출처와 촬영 지점](../../../review-queue/20261216-nagil/field/README.md)에서 관찰 범위를 확인할 수 있다.

| 웹 지도에서 열기 | 반영한 부분 | 남은 차이 |
| --- | --- | --- |
| [가일로 10-1 키움어린이집](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_446) | 노란 벽과 파란 상부, 가로창, 출입문, 처마와 옥탑 | 벽 채도와 단색 간판은 근사치다. 후면과 현수막은 미확인이다. |
| [과천대로6나길 80 갈현파크뷰](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12096) | 북쪽 세로 표지, 서쪽 점포, 노란 차양과 돌출 표지 | 상호는 촬영 시점 기준이다. 뒤쪽 저층부와 내부 통행은 미확인이다. |
| [과천대로6나길 78-7](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12734) | 주소판, 우편함과 상단 띠, 세로창과 모서리 가로창 | 뒤쪽과 지붕 설비는 미확인이다. 지도 명칭을 간판에 넣지 않았다. |
| [과천대로6나길 129 추원재](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13391) | 비대칭 검은 창띠, 측벽, 돌출된 다락과 박공지붕 | 저면 7점과 대장 최고 높이 12.56m를 유지했다. 처마 높이 9.124m와 다락 깊이는 추정이다. |
| [과천대로6나길 131](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14234) | 엇갈린 창, 벽돌 저층부, 현관과 주차부 | 가려진 뒤편과 옥상 단차는 미확인이다. 기존 수평 본체와 대장 높이 13.75m를 유지했다. |

[5동의 Blender 파일과 재질 ZIP](Gwacheon-v29-5.zip) · [묶음 검증 도구](pack.py) · [검증 기록](verification.json)

## 보존 범위

[GIS 비교](checks/compare.log)에서 435개 도형의 원점, 표고와 대장 높이를 대조했다. 대상 밖의 노드 11,103개와 삼각형 6,991,109개가 일치했다. 갈현파크뷰 장애물 1개를 반영했고 통행 불가로 바뀐 셀은 없었다. [보행 검사](checks/routes.log)에서 435개 목적지와 왕복 경로 870개, 비교 경로 16,900개를 검사했다.

[갈현고가교 검증](checks/public.log)에는 13경간과 양쪽 접속부가 포함된다. 높이와 사면은 추정이다. 고가교 아래 지상 보행만 지원한다.

[가일로 12](../../../review-queue/20261216-nagil/refinements/B_5698/README.md)는 배치도와 지도 도형의 불일치로, [과천대로6나길 149](../../../review-queue/20261216-nagil/refinements/B_12473/README.md)는 간판 받침 레이어 문제로 보류했다. 150·162·161번과 동쪽 6동에는 새 사본을 반영하지 않았다.

## 공개 주소 재확인

| 추원재 | 갈현고가교 아래 보도 |
| --- | --- |
| ![추원재 정면](checks/chu29.jpg) | ![갈현고가교 아래](checks/under29.jpg) |

[지도에서 본 교량](checks/bridge29.jpg) · [단독 뷰어](checks/standalone29.jpg) · [추원재 ZIP 대조](checks/download.log)

공개 전환 직후 첫 접속에서 v28의 진입 파일이 이전 도시 조각을 요청해 404가 발생했다. 같은 주소를 새로고침하고 별도 브라우저에서도 두 주소를 각각 열어 새 입면과 교량이 표시되고 콘솔에 오류가 없는 것을 확인했다. 공개된 추원재 ZIP의 원본 1개와 재질 9개를 로컬 합본과 대조했다. 교량에서 입체 표시를 껐다 켜고, 과천대로 보도 진입과 점프, 지도로 복귀를 확인했다.
