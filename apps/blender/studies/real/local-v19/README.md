# 공개 지도 v19 · 6나길, 6라길, 7다길, 7마길과 가일로

2026년 12월 16일 [과천지식정보타운 3D](https://gwacheon-3d.gabialeo523.chatgpt.site/)에 반영했다. [판정에 쓴 렌더 72장](../local-review/README.md)과 [버전·모델·좌표·대장·화면 해시](verification.json)는 당시 기록이다. 아래 사이트 링크는 최신판으로 연결된다. [갈현고가교](../../../review-queue/infrastructure/galhyeon-whole/README.md)는 별도 검토 사본으로 관리한다.

## 현장에서 확인한 외관

| 지도 | 대장 높이 | 대조한 부분 | 판정 렌더 |
| --- | ---: | --- | ---: |
| [6나길 30](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13012) | 18.3m | 서북측 세 칸·네 칸 유리창, 층마다 나눈 모서리 루버, 남서측 창과 문 | 10 |
| [6나길 78-5 후면](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12532&view=back) | 17.25m | 전면 테라스와 여덟 칸 연속창, 후면 1층 가로창 두 묶음과 2층 네 창, 난간 | 9 |
| [6라길 46 재정희하우스](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13272) | 16.5m | 아치, 손잡이, 차양과 Sunhaus 표기, 서측 주차벽과 설비 | 10 |
| [6라길 35 카사벨라 수변 쪽](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12191&view=back) | 18.013m | 수변 삼각창과 통유리, 반대편 오각형 창과 35 표찰 | 10 |
| [7다길 12](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12371) | 17.72m | 두 점포의 차양과 유리문, FROM.B.HAIR와 REST IN FLOWER | 9 |
| [7마길 8](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14093) | 15.177m | 빨래방 창과 돌출 표지, 2~4층의 창 구성 | 8 |
| [가일로 38](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_462) | 13.33m | 모서리의 금색 원주민부동산과 양 벽의 다른 표기 | 9 |
| [가일로 40](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_4037) | 11.95m | 뒤로 물러난 점포의 카빌드 간판, 출입구와 난간 | 7 |

6나길 78-5 뒤쪽은 6월 영상의 빈터를 통해 판독했다. 8월의 평면 도형 B_12094와 촬영 시점이 달라 현재 같은 곳에서 보이는지는 미확인이다. 상호는 촬영 당시의 표기다. 글자 폭, 유리색, 벽체 깊이, 계단·필로티, 가려진 면과 지붕 경사는 추정된 부분이 있다. 실제 실내 출입이나 주차 통과를 보증하지 않는다.

## 확인 절차

- [자료 대조 A](../../../../../packages/gis/local-proof-a.json)와 [자료 대조 B](../../../../../packages/gis/local-proof-b.json)에서 시선 후보와 실제 판독 결과를 구분했다. r1과 r2를 남기고 [r3 입력과 결과](../../../review-queue/20261216-local/r3/queue.json)를 별도 생성했다. 카사벨라 원경과 7다길의 수관에 가린 시점은 보존하되 판정 자료에서 제외했다.
- [통합 기록](../../../generated/20261216-local-r3-map/manifest.json)과 [실제 메시 대조](checks/compare.log)에서 전체 지도 도형 435개와 변경 대상 밖의 노드 10,142개, 삼각형 6,263,433개를 확인했다. [공통 재질 31개](checks/texture.log)와 [개별 Blender 파일 371개](checks/individual.log)를 대조했다.
- 6나길 필로티 주변 장애물 세 개를 반영했다. 새 장애물의 범위가 기존 차단 셀 안에 있어 1m 안내 격자는 v18과 바이트 단위로 일치한다. [길 안내 검사](checks/routes.log)는 2,232,620개 연결 칸과 435곳 왕복 870경로, 16,900개 비교 쌍을 포함한다. [도로](checks/roads.log)와 [하천](checks/rivers.log) 검토 기록을 함께 보관했다.
- [웹 빌드](checks/map-build.log)와 [지도 및 로컬 Workers 검사](checks/map-check.log)를 마쳤다. [배포 대상](checks/tested.json) 436개는 263,616,760바이트다. Sites 저장소의 최종 커밋과 압축 안의 개별 파일을 대조했다. [공개 다운로드](checks/public.log)에서 로그인 없이 435개 파일을 검사했다. 정적 헤더 설정은 다운로드 대상에서 제외된다. Zstandard 14개 조각 93,560,329바이트에서 복원한 218,535,252바이트 GLB가 검증한 원본과 일치했다. Cloudflare Workers 직접 배포는 하지 않았다.

## 공개 화면에서 확인

데스크톱 1280×720에서 가일로 40의 파란 간판, 6나길 78-5 정면과 후면을 확인했다. 후면 버튼을 누르면 공유 주소에 `view=back`이 들어간다. [가일로 40에서 38로 걷기](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_4037&to=B_462)에서 울트라 기본값, 반투명 사람, Space 점프와 착지를 확인했다. 직접 이동하면서 남은 거리가 23m, 21m, 11m 순서로 줄고 목적지에 도착했다는 표시까지 확인했다. 세 페이지에 공통 SVG 탭 아이콘을 연결했고 검사한 공개 지도 화면에서 브라우저 콘솔 오류는 없었다.

개별 차량이나 실내는 모델링 범위에 포함하지 않았다. 실제 도로·보행면의 위치와 정비 시점은 별도 과제다. 가일로 두 건물 앞은 현장 사진의 주차 포장과 모형의 잔디가 다르다. 건물 승인으로 이 포장과 도로 시설물의 위치를 확인한 것으로 간주하지 않는다.
