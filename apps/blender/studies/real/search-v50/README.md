# 과천지식정보타운 3D 검색과 이용 안내

[첫 화면](https://gwacheon-3d.gabialeo523.chatgpt.site/) · [질문과 출처](https://gwacheon-3d.gabialeo523.chatgpt.site/guide) · [사계절 영상](https://gwacheon-3d.gabialeo523.chatgpt.site/seasons) · [사이트맵](https://gwacheon-3d.gabialeo523.chatgpt.site/sitemap.xml)

## 검색에 제공하는 정보

- 첫 화면과 개별 안내·영상·건물 대조표·도로 검토·갈현고가교를 6개의 정규 주소로 구분했다. 건물, 시점, 시간대 등으로 지정한 지도 링크는 원래 장면을 그대로 열고 검색용 대표 주소는 첫 화면으로 통일한다.
- [공통 메타데이터](../../../../web/search-content.mjs)는 페이지별 제목·설명·공유 미리보기와 JSON-LD를 생성한다. 지도는 위치와 이름을, 영상은 실제 공개 날짜·썸네일·4K 파일·재생 시간을 제공한다. 영상 호스트와 기존 지도 주소는 유지했다.
- [이용 안내](../../../../web/guide.html)는 지도 사용, 자료의 범위와 한계를 질문 8개로 설명한다. 화면의 답변과 FAQPage는 같은 원문을 사용한다. 버스, 신호와 기상은 모의 장면임을 명시한다. 기본 지도 화면은 자바스크립트가 꺼져 있어도 설명과 관련 문서를 읽을 수 있다.
- [대조표 변환](../../../../web/review-static.mjs)은 건물 318개 도형, 도로 60구간, 상세 교차로 11곳의 내용을 공개 근거 자료에서 직접 생성한다. 전체 지도 435개 도형의 수와 건물 외관 대조표의 수는 서로 다른 집계다. 새 지도 자료로 갱신할 때는 이용 안내의 기준일·숫자와 llms.txt를 함께 점검한다.
- [배포 처리](../../../../web/search-plugin.mjs)는 교량의 공개용 사본에 검색 정보를 더한다. [교량 검사](../../../../web/verify-bridge.mjs)에서 이 부분이 예상한 값과 일치하는지 확인한 후 원래 제목과 본문을 포함한 승인 사본 전체 해시, 지도 원본과 각 부품의 대응을 다시 검사한다.

## 재검증

웹 전용 빌드에서 [검색 검사](../../../../web/search-check.mjs)가 실행된다. 공개 후 루트에서 `node --use-system-ca apps/web/search-check.mjs --public`과 `node --use-system-ca apps/web/verify-public.mjs --all`을 실행한다. 검색 로봇의 이름으로 보낸 HTTP 요청은 실제 서비스가 문서를 방문하거나 색인한 증거와 구분한다.

[로컬 HTML 검사](checks/search-local.log) · [자바스크립트 비활성 검사](checks/built-nojs.log) · [첫 화면](built-nojs-home.png) · [건물 대조표](built-nojs-survey.png) · [지도 경로](checks/routes.log)

## 공개 결과

2026년 12월 22일 공개된 v50에서 6개의 정규 문서와 8개의 별칭·장면 주소를 검사했다. 공개 사이트맵 내용은 빌드 결과와 일치했다. Google Search Console에서 기존 URL 접두어 속성의 sitemap.xml을 재제출했다. 화면의 상태는 성공, 발견된 페이지 6개, 발견한 동영상 1개였다. 제출 전 값은 4개와 0개였다. 개별 URL의 색인·검색 결과 순위·AI 답변 인용 여부는 이 값으로 판정하지 않는다.

[검색 정보 검사](checks/search.log) · [일반 브라우저와 검색 로봇 이름으로 요청한 결과](checks/crawl.log) · [브라우저 렌더 완료 후](checks/stable-search.log) · [자바스크립트를 끈 공개본](checks/public-nojs.log) · [공개 파일 513개](checks/public.log) · [공개 이력](checks/site.json) · [지도 검사](checks/post-map.log) · [보행 경로](checks/post-routes.log)

[첫 화면](public-welcome.png) · [안내](stable-guide.png) · [모바일 안내](stable-guide-phone.png) · [사계절](stable-seasons.png) · [자바스크립트 없이 보기](public-nojs-home.png)

## 참고

- [Google 검색과 생성형 AI 기능](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide)
- [Google 동영상 검색 권장사항](https://developers.google.com/search/docs/appearance/video)
- [OpenAI 크롤러와 검색 접근](https://developers.openai.com/api/docs/bots/)
