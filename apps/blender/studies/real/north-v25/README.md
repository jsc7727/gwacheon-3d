# 과천대로12나길·12다길 6동 · v25

[현장 자료](../../../review-queue/20261216-north/field/README.md) · [사본과 판정별 렌더](../north-review/README.md) · [배포와 검증 해시](verification.json) · [테스터커피에서 봄 갤러리까지 걷기](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_12071&to=B_8805)

r2에서 6동 모두 보류한 후 창의 간격, 외장판과 문, 주변 가림을 다시 대조했다. r3는 새 렌더 51장을 건물별로 비교하고 확인한 입면만 승인했다. 사진은 링크로 남겼다. 웹에서 테스터커피 과천갈현점과 봄 갤러리를 한글로 검색할 수 있다.

| 공개 지도 | 대조한 부분 | 보류 사본 | 승인 사본 |
| --- | --- | --- | --- |
| [과천대로12다길 3](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12071) | 테스터커피 북측 붉은 차양과 네 칸 유리, 동측 3·5·2칸 창과 돌출 글자 | [r2](../../../review-queue/20261216-north/r2/renders/B_12071/daon-east.png) | [r3](../../../review-queue/20261216-north/r3/renders/B_12071/daon-east.png) |
| [과천대로12다길 6](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13274) | 회색 벽돌 기둥, 작은 문과 큰 유리, 창대 위 반원창 | [r2](../../../review-queue/20261216-north/r2/renders/B_13274/da6-bevel.png) | [r3](../../../review-queue/20261216-north/r3/renders/B_13274/da6-bevel.png) |
| [과천대로12나길 9](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14034) | 북동 사선의 층별 창 두 곳, 밝은 띠와 4층 세로 틈 | [r2](../../../review-queue/20261216-north/r2/renders/B_14034/na9-north.png) | [r3](../../../review-queue/20261216-north/r3/renders/B_14034/na9-north.png) |
| [과천대로12다길 11](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_14031) | 남측 점포의 두 칸과 다섯 칸, 비대칭 박공 입면과 수평창 | [r2](../../../review-queue/20261216-north/r2/renders/B_14031/da11-south.png) | [r3](../../../review-queue/20261216-north/r3/renders/B_14031/da11-south.png) |
| [과천대로12다길 16](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13531) | 16호 표찰, 우편함·기둥 보호대와 낮은 난간, 서측 창 | [r2](../../../review-queue/20261216-north/r2/renders/B_13531/south-west.png) | [r3](../../../review-queue/20261216-north/r3/renders/B_13531/south-west.png) |
| [과천대로12다길 19](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13431) | 높이가 다른 아치와 곡선 루버, 후퇴면 두 쌍의 창과 검은 띠 | [r2](../../../review-queue/20261216-north/r2/renders/B_13431/da19-return.png) | [r3](../../../review-queue/20261216-north/r3/renders/B_13431/da19-return.png) |

## 확인 범위

- [지도 비교](checks/compare.log)에서 건물 435개의 위치·높이와 비대상 노드 10,691개, 삼각형 6,630,108개가 유지됐다. 여섯 동의 접지 띠 966개를 지형과 대조했다. 16호 난간의 충돌선 하나가 추가됐고 보행 가능 격자와 목적지는 유지됐다.
- [길 안내](checks/routes.log)에서 경로 870개와 비교 지점 16,900쌍, [공개판 검사](checks/public.log)에서 도시 조각 14개와 개별 Blender 파일 371개, 갈현고가교를 확인했다.
- [16호 지붕 사본](../north-review/roof-study/README.md)은 기존 창과 처마가 겹쳐 보류했다. 11호의 박공은 입면선만 확인했다. 가려진 후면과 옥상 설비, 실내 출입 여부는 확정하지 않았다.
