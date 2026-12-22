# 과천 사계절 배너 4K 촬영본

[공개 지도](https://gwacheon-3d.gabialeo523.chatgpt.site/) · [전체 영상](https://jsc7727.github.io/gwacheon-3d/) · [4K MP4](https://jsc7727.github.io/gwacheon-3d/gwacheon-seasons-4k.mp4) · [Full HD MP4](https://jsc7727.github.io/gwacheon-3d/gwacheon-seasons-1080p.mp4)

## 화질 비교

각 이미지의 왼쪽은 v47을 같은 표시 크기로 확대한 화면이고 오른쪽은 v48 4K 배너의 원래 픽셀이다. 같은 시점과 영역을 잘라 비교했다.

[전경 확대](cmp-50.png) · [가로수길 인물](cmp-210.png) · [여름비](cmp-322.png) · [가을 노을](cmp-405.png) · [눈 내리는 밤](cmp-541.png)

| 용도 | 해상도 | 평균 영상 비트레이트 | 파일 크기 |
| --- | --- | ---: | ---: |
| [기존 배너](../city-film-v47/README.md) | 1440×810 | 약 1.5 Mbps | 4.44 MB |
| [새 배너](checks/video.json) | 3840×2160 | 27.79 Mbps | 83.82 MB |
| [호환용](checks/hd.json) | 1920×1080 | 10.88 Mbps | 32.80 MB |
| [로컬 보관본](../../../../../영상/gwacheon-four-seasons-4k-master.mp4) | 3840×2160 | 42.63 Mbps | 128.58 MB |

## 제작

촬영 서버에서 실제 WebGL 지도를 3840×2160으로 다시 렌더했다. [촬영 전용 Vite 설정](../../../../web/studies/city-film/vite.config.mjs)에서 전경의 내부 렌더 타깃을 5760×3240으로 올렸다. 지도의 일반 렌더 예산은 그대로 유지했다. 카메라와 인물 위치는 v47과 같은 동 11.5m, 북 −10.5m 보도와 방위각 16°를 사용했다.

1. [도시에서 보도까지](checks/shoot1.log), [봄부터 겨울까지](checks/shoot2.log), [야경](checks/blue.log) 순으로 JPEG 품질 98로 총 688장을 촬영했다.
2. [4K 편집 순서](checks/sequence.txt)와 [Full HD 편집 순서](checks/sequence-1080p.txt)에 따라 같은 촬영 프레임에서 각각 인코딩했다. 두 버전 모두 24fps, 579프레임, 24.125초의 무음 H.264 MP4다. 색상은 BT.709를 사용했고 재생 정보를 앞에 배치했다.
3. [GitHub Pages 전용 저장소](https://github.com/jsc7727/gwacheon-3d/commit/ab7a08d6bf31ea41bc4ef4403933cdd574bee50c)에는 새 영상 2개와 플레이어 변경만 올렸다. 이전 링크도 보존했다. [공개본 해시](checks/pages-hashes.txt)와 [로컬 해시](checks/hashes.txt)가 일치했다.

## 재생

브라우저에서 H.264 High 5.1 재생을 지원하면 4K를 우선 요청한다. 첫 프레임에 맞춘 정지 화면을 먼저 표시하고 재생 오류가 발생하면 Full HD를 한 번 시도한다. 두 파일이 모두 차단되면 시간대별 정지 화면을 사용한다. 동작 줄이기와 데이터 절약 환경에서는 자동으로 재생하지 않는다. 데이터 절약 모드와 2G 환경에서 직접 재생하면 Full HD를 선택한다. 지도 직접 주소에서는 영상과 재생 대기용 이미지를 요청하지 않는다.

[전환 검사](checks/fullhd.log) · [차단 검사](checks/fallback.log) · [브라우저 검증](checks/built-ui.log) · [지도 검사](checks/map.log) · [보행 경로](checks/routes.log)

[인코딩 설정](checks/encoding.txt) · [v48 배포 기록](checks/site.json) · [v48 공개본](checks/public.log) · [단독 재생](checks/pages-ui.log) · [플레이어 최종 확인](checks/player-final.log)

## v49 로딩 조정

v48에서 지도와 영상을 동시에 받던 중 [첫 재생 기록](checks/public-play.log)에 재생 대기 이벤트가 13회 발생했다. 공개된 영상 두 파일과 화질은 유지했다.

- 인트로에서 자동 재생이 가능하면 첫 프레임과 지도 조각 하나를 즉시 불러온다. 3초 분량이 쌓이거나 최대 3.2초를 기다리면 재생을 요청한다. 사용자가 직접 재생하면 이 대기 시간을 건너뛴다.
- 현재 시점보다 6초 앞까지 영상을 받거나 11초가 지나면 지도 조각을 동시에 3개씩 받는다. 지도 열기, 일시정지, 시간대 선택, 숨김 탭, 재생 실패 시에도 즉시 원래 병렬 요청 수로 돌아간다. 지도 캐시가 먼저 준비되면 영상을 기다리지 않는다.
- [영상 요청을 늦춘 검사](checks/v49/early.log)에서 지도 진입 전 1개, 진입 후 3개를 동시에 받았고 15개 조각을 모두 처리했다. [호환용 영상](checks/v49/fullhd.log)과 [두 영상 모두 차단](checks/v49/reduced.log)도 검사했다.
- [사전 검사](checks/v49/preview-network.log)는 로컬 배포 빌드와 공개 지도 조각을 연결해서 진행했다. 처음 10초 동안 프레임 누락이 없었고, 전체 영상에서 대기 이벤트 5회와 누락 4프레임을 기록했다. 이 값은 전송 속도와 기기 상태에 따라 달라진다.

### 공개 확인

[첫 재생 측정](checks/v49/public-play.log)에서 3840×2160으로 첫 14초 동안 프레임 누락이 없었다. 영상 재생을 시작하기까지 페이지 진입 후 약 4초가 걸렸다. 실제 재생 시작부터 첫 반복까지의 시간은 v48 약 31.4초, v49 약 27.4초였다. v49의 24.125초 영상에서 대기 이벤트가 5회 발생했고 579프레임 중 5개가 빠졌다. Chrome에서 각각 한 번씩 측정한 값이다. [영상 단독 페이지](checks/pages-ui.log)는 같은 영상으로 첫 반복까지 누락이 없었다.

[공개 지도](https://gwacheon-3d.gabialeo523.chatgpt.site/?v=49) · [배포 이력](checks/v49/site.json) · [공개 파일 508개](checks/v49/public.log) · [브라우저](checks/v49/public-ui.log) · [공개 후 지도 검사](checks/v49/post-map.log) · [보행 검사](checks/v49/post-routes.log) · [PC](v49-walk.png) · [휴대폰 크기](v49-phoneAutumn.png)
