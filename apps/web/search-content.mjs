// This data feeds the visible guide, the matching FAQ answers and the site
// description. Do not claim on-site observations for simulated traffic.
export const origin='https://gwacheon-3d.gabialeo523.chatgpt.site'
export const video='https://jsc7727.github.io/gwacheon-3d/gwacheon-seasons-4k.mp4'
export const title='과천지식정보타운 3D 지도'
export const pages={
  '/':[title+' | 건물 검색과 거리뷰','경기도 과천시 과천지식정보타운에서 건물 이름과 주소를 검색하고 보도를 확대해 3D 거리뷰로 걸어보세요. 갈현고가교, 갈현천과 과천대로8길의 사계절을 둘러볼 수 있습니다.'],
  '/guide':['과천지식정보타운 3D 지도 이용 안내 | 자주 묻는 질문','거리뷰로 들어가는 방법, 주소 검색과 길 찾기, 버스와 교통신호의 표현 방식, 건물 높이의 출처와 지도 자료 기준을 확인하세요.'],
  '/survey':['과천지식정보타운 건물 외관 대조표 | 3D 지도','주소·시설명·동 번호로 건물을 찾고 거리 영상의 촬영월, 공개 사진과 도면, 외벽을 확인한 범위와 판단을 보류한 이유를 비교하세요.'],
  '/road-review':['과천지식정보타운 도로·교차로 검토 | 3D 지도','과천대로와 지식정보타운 주변 도로의 구간별 연결 상태, 교차로와 횡단보도 위치, 신호등을 배치한 근거와 추정 범위를 살펴보세요.'],
  '/galhyeon':['과천 갈현고가교 3D 모형 | 제2경인고속도로','제2경인고속도로 갈현고가교의 13개 경간과 교각을 위·아래와 차도 시점에서 확인하세요. 양 끝 접속부 각 25m는 추정한 구간입니다.'],
  '/seasons':['과천지식정보타운의 사계절 | 4K 3D 지도 영상','과천지식정보타운 전체 지도에서 가로수길로 내려가 봄의 낮, 여름비, 가을 노을과 겨울 야경을 24초 동안 살펴보는 4K 영상입니다.']
}
export const faq=[
  ['area','과천지식정보타운 3D 지도는 어디까지 보여 주나요?',
   '경기도 과천시 과천지식정보타운의 건물과 도로, 갈현천·제비울천 산책로를 보여 줍니다. 동서 1.7km, 남북 1.55km 범위에는 사업지구 밖의 일부 지역도 포함됩니다.',
   '전체 지도 열기','/?map=1'],
  ['search','건물 이름이나 주소로 어떻게 찾나요?',
   '지도 위쪽 검색창에 ‘펄어비스 홈 원’ 또는 ‘과천대로2길 48’을 입력하고 검색 결과를 선택하세요. ‘이 건물만 자세히’에서 정면, 옆면과 옥상을 살펴볼 수 있습니다.',
   '펄어비스 홈 원 보기','/?building=B_11211&view=front'],
  ['walk','거리뷰에서 어떻게 걷고 길을 찾나요?',
   '3D 지도에서 보도가 화면 가운데 오도록 옮기고 마우스 휠이나 두 손가락으로 계속 확대하세요. 인물이 나타나면 W·A·S·D로 걷고 G로 목적지를 찾을 수 있습니다. Esc를 누르거나 축소하면 전체 지도로 돌아갑니다.',
   '과천대로8길에서 걷기','/?walk=J27'],
  ['navigation','지도에서 안내하는 길은 실제 출입구까지 이어지나요?',
   '길 안내는 모형에서 걸을 수 있는 건물 밖 지점까지 이어집니다. 보행 중 M을 누르면 전체 경로를 볼 수 있습니다. 실제 출입구나 현장의 통행 가능 여부는 따로 확인해야 합니다.',
   '길 안내 예시 열기','/?walk=B_13192&to=B_472'],
  ['height','건물 높이와 외관은 어떤 자료를 썼나요?',
   '과천시 공간정보에 있는 건물 도형 435개 중 건축물대장의 높이를 연결한 371개를 입체로 그렸습니다. 높이를 확인하지 못한 64개는 평면으로 표시합니다. 외벽과 간판은 거리 영상·공개 사진·도면을 대조했고 가려진 면과 내부 구조에는 추정이 포함됩니다.',
   '건물별 대조 근거 확인','/survey'],
  ['bus','버스 위치와 교통신호는 실시간인가요?',
   '버스와 차량의 이동, 신호 대기와 시민의 일과는 시뮬레이션입니다. 경기버스정보의 노선과 정류장 자료를 참고해 만들었습니다. 실제 버스의 도착 예정 시각은 경기버스정보에서 확인하세요.',
   '6번 버스 경로 보기','/?overview=bus&route=220000012'],
  ['bridge','갈현고가교 위와 아래를 어떻게 보나요?',
   '제2경인고속도로 갈현고가교는 단독 모형에서 상부·하부·차도 시점으로 볼 수 있습니다. 거리뷰의 시작점은 과천대로 서측 지상 보도입니다. 교량 높이와 양쪽 접속부 일부는 추정했고 상판은 보행 경로에서 제외했습니다.',
   '갈현고가교 아래에서 걷기','/?walk=bridge'],
  ['weather','사계절과 날씨는 어디서 바꾸나요?',
   '전체 지도 오른쪽 위 ‘계절과 시간’에서 봄·여름·가을·겨울과 시각을 고른 뒤 맑음·비·눈·안개를 선택하세요. 화면의 햇빛과 날씨는 선택한 조건을 표현한 모의 장면입니다.',
   '눈 내리는 겨울밤 열기','/?season=winter&time=night&weather=snow']
]
export const escape=s=>s.replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const site=origin+'/#website',place=origin+'/#district'
export function metadata(path){
  const [name,description]=pages[path],url=origin+path,watch=path==='/seasons',home=path==='/'
  const image=origin+(watch?'/seasons.jpg':'/gwacheon-3d.jpg')
  const alt=watch?'과천지식정보타운 3D 가로수길과 교차로에 서 있는 인물':'과천지식정보타운의 건물과 도로를 보여 주는 3D 지도'
  const page={'@type':path==='/guide'?'FAQPage':'WebPage','@id':url+'#page',url,name,description,inLanguage:'ko-KR',
    isPartOf:{'@id':site},about:{'@id':place},image}
  const graph=[{'@type':'WebSite','@id':site,url:origin+'/',name:title,inLanguage:'ko-KR'},
    {'@type':'Place','@id':place,name:'과천지식정보타운',address:{'@type':'PostalAddress',addressRegion:'경기도',addressLocality:'과천시',addressCountry:'KR'}},page]
  if(home){
    page.mainEntity={'@type':'Map','@id':origin+'/#map',name:title,url:origin+'/?map=1',inLanguage:'ko-KR',spatialCoverage:{'@id':place},image}
  }else{
    page.breadcrumb={'@type':'BreadcrumbList',itemListElement:[title,name.split(' | ')[0]].map((label,i)=>({
      '@type':'ListItem',position:i+1,name:label,item:i?url:origin+'/'
    }))}
  }
  if(path==='/guide')page.mainEntity=faq.map(([id,q,a])=>({'@type':'Question','@id':url+'#'+id,name:q,acceptedAnswer:{'@type':'Answer',text:a}}))
  if(watch)page.mainEntity={'@type':'VideoObject','@id':url+'#film',name,description,contentUrl:video,
    thumbnailUrl:image,uploadDate:'2026-12-22T10:52:29+09:00',duration:'PT24.125S',inLanguage:'ko-KR',width:3840,height:2160}
  const tags={
    description,robots:'index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1',
    'og:locale':'ko_KR','og:type':watch?'video.other':'website','og:site_name':title,'og:url':url,'og:title':name,
    'og:description':description,'og:image':image,'og:image:type':'image/jpeg','og:image:width':watch?'1280':'1200',
    'og:image:height':watch?'720':'630','og:image:alt':alt,'twitter:card':'summary_large_image','twitter:title':name,
    'twitter:description':description,'twitter:image':image,'twitter:image:alt':alt
  }
  if(watch)Object.assign(tags,{'og:video':video,'og:video:type':'video/mp4','og:video:width':'3840','og:video:height':'2160'})
  const json=JSON.stringify({'@context':'https://schema.org','@graph':graph}).replaceAll('<','\\u003c')
  return ['<title>'+escape(name)+'</title>','<link rel="canonical" href="'+url+'">',
    ...Object.entries(tags).map(([key,value])=>'<meta '+(key.startsWith('og:')?'property':'name')+'="'+key+'" content="'+escape(value)+'">'),
    '<script type="application/ld+json">'+json+'</script>'].join('\n  ')
}
