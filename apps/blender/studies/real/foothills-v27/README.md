# 가일로·가일1로 9동의 입면 · v27

[공개 지도](https://gwacheon-3d.gabialeo523.chatgpt.site/) · [촬영점과 확인 범위](../../../review-queue/20261216-foothills/field/street-views.json) · [건물별 검수 렌더와 판정](../foothills-review/README.md) · [파일 검증 기록](verification.json)

네이버 2026년 4월 거리뷰와 카카오 6월 로드뷰, 건축물대장, 새주소 도형을 비교했다. 가일로·가일1로 14동의 r2 사본에서 113개 구도를 순서대로 확인했다. 승인한 9동의 73장과 보류한 5동의 40장은 구분해 기록했다.

| 공개 지도 | 확인한 부분 | 남은 차이 |
| --- | --- | --- |
| [가일로 19](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_6040) | 창 4개와 6개의 위치, 현관 루버와 두 줄 판석, 뒷면 상층 배관 | 지하 마당의 깊이와 후면 하부, 최근 상호 |
| [가일로 21](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11892) | 세로 유리띠, 검은 돌출부, 옆면과 뒷면의 창 | 낮은 날개의 단차는 외벽에만 표현 |
| [가일로 23](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_3969&view=back) | 상층 유리와 흰 난간, 청록색 창과 경사 패널 | 패널 최고 13.221m는 추정이며 대장 높이는 11.8m |
| [가일로 24](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_458) | 밝은 판재, 짙은 띠와 창, 청색 차양 및 Gien 현관 | 측면의 단차와 지표 안쪽 최대 89mm 매입 |
| [가일로 26](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_456) | 청기와 처마, 모서리 반원창과 측면 유리 | 도로 옆 대문은 별도 구조물로 보류 |
| [솔하임 A동](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_8309) | 기둥의 표지, 금색 A동, 발코니와 수직관 | 주차층 후퇴 깊이는 미확인 |
| [솔하임 B동](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_8308) | 네 칸 돌출창, 난간 뒤 실외기와 측면 통로 | 수목에 가린 북측과 지붕 뒤 |
| [가일1로 22](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_417) | 황갈색 벽돌, 흰 돌출창, 수평 처마와 홈통 | 짧은 측벽의 대응은 추정이며 현관은 가려짐 |
| [가일1로 26-12](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_8005) | 적벽돌 하단, 갈색 문과 기와 차양, 긴 창과 난간 | 별도 옹벽의 녹색 문 귀속과 계단 내부 미확인 |

## 지도와 보행

- [원본 GLB 대조](checks/compare.log)에서 435개 도형의 기준 좌표·높이와 변경 밖의 노드 10,751개, 삼각형 6,725,231개가 유지됐다. 실내나 필로티 안쪽의 보행은 열지 않았다.
- [이동 경로 대조](checks/routes.log)에서 목적지 435개에 대한 870경로와 비교 지점 16,900쌍을 검사했다. [고가교 지상 접지 검사](checks/mask.log)도 통과했다.
- [파일 비교](checks/public.log)에서 로그인 없이 도시 조각 14개와 건물별 Blender 파일 371개를 복원했다. [기존 v26](../spring-v26/README.md)의 봄 갤러리 문 재질과 내려받기 파일을 보존했다. 대상은 Blender와 웹 및 공개 Sites다.

## 보류한 건물

가일로 22의 간판·가리개, 가일1로 26-8의 남측 처마, 23의 벽돌 마감, 21의 용마루와 34의 지붕·마당은 해당 [보완 폴더](../../../review-queue/20261216-foothills/refinements)에 따로 두었다. 보완본은 이번 배포에 들어가지 않았다.

## 공개판 보행과 건물 보기

| [가일로 24](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_458) | [가일로 24 앞 보행](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_458) |
| --- | --- |
| ![건물](checks/v27-24.jpg) | ![보행](checks/v27-walk24.jpg) |
| [갈현고가교 지도](https://gwacheon-3d.gabialeo523.chatgpt.site/?bridge=galhyeon) | [과천대로 보도](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=bridge) |
| ![지도](checks/v27-bridge.jpg) | ![보도](checks/v27-under.jpg) |
