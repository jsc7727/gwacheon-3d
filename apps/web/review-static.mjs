// Vite HTML transform. Render the same public evidence and labels used by
// the map. Reload the files on each transform so a new survey cannot inherit
// counts from a previous build in the same process.
import {readFileSync} from 'node:fs'
import {basename} from 'node:path'
import {buildingLabel,districtReviews,permitDetails,unitEvidence,reviewScope} from '../../packages/assets/building-label.mjs'

const json=file=>JSON.parse(readFileSync(new URL('../../packages/'+file+'.json',import.meta.url),'utf8'))
const gis=name=>json('gis/'+name)
const escape=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const small=value=>'<small>'+escape(value)+'</small>'
function link(label,url){
  if(!/^https:\/\/|^\/(?!\/)|^#/.test(url))throw Error('Missing or invalid review link')
  return '<a href="'+escape(url)+'">'+escape(label)+'</a>'
}
function fill(html,values){
  for(const [id,body] of Object.entries(values)){
    const marker='<!--review-'+id+'-->'
    if(!html.includes(marker))throw Error('Missing review slot '+id)
    html=html.replace(marker,()=>body)
  }
  return html
}
function footage(o,doc,naver){
  const url=o?.[naver?'naver':'kakao']
  if(url)return link(o[naver?'nd':'kd']||'영상 보기',url)
  const view=doc?.otherViews?.find(([,,href])=>href?.includes(naver?'map.naver.com/p?c=':'map.kakao.com/?panoid=')&&(!naver||href.includes('&p=')))
  return view?link(view[1],view[2]):'—'
}
function survey(html){
  const {buildings}=json('assets/map')
  const log=gis('street-review')
  const photos={...gis('library-review'),...gis('bori-review'),...gis('idaegam-review')}
  const extra=districtReviews(buildings,log)
  const rows=[...new Set([...gis('survey').map(r=>r.id),...Object.keys(log),...extra])]
  let conflicts=0,field=0
  const body=rows.map(id=>{
    const o=log[id],b=buildings[id],r=b.architectureReview
    const doc=photos[id]||(r?.districtStudy&&{...b.observed,...r})
    const label=r?.unitConflict?b.name:buildingLabel(b,id)
    let name=escape(label),state=escape(photos[id]?'공개 사진·도면':o?.status||reviewScope(b,o))
    if(label!==b.address)name+=small(b.address)
    if(b.mapFloors!=null)name+=small('대장 '+b.floors+'층 · '+b.height+' m')
    for(const [key,value] of permitDetails(b))name+=small(key+' '+value)
    if(photos[id])state+=small('도로면 식별 보류')
    else if(doc&&o)state+=small('공개 자료 반영')
    if(r?.unitConflict){
      conflicts++
      if(r.fieldUnit)field++
      name+='<small class="conflict">'+escape(unitEvidence(b))+'</small>'+small('대장 '+b.floors+'층 · LH 배치도 '+r.planFloors+'층')
      state+=small('동 번호 불일치')
    }
    if(o?.primary)state+=small('대체 시선 적용')
    let details=escape(o?.noteText)
    if(doc){
      if(o)details+='<br>'
      details+=link(doc.view||'공개 자료',doc.url)+' · '+escape(doc.note||doc.date)
      if(r?.roofPhoto)details+=small(r.roofPhoto)
      details+='<details><summary>대조 근거와 한계</summary>'+escape(doc.limits)
      for(const [label,date,url] of doc.otherViews||[])details+=link(label+' · '+date,url)
      details+='</details>'
    }
    if(o?.timeConflict){
      state+=small('현존 미확인')
      details+='<br>'+escape(o.timeConflict.note)
    }
    for(const [title,source] of [['추가 대조 보류 사유',o?.recheck?.reason&&o.recheck],[o?.primary?'첫 촬영점':'추가 촬영점',o?.primary||o?.alternative]]){
      if(!source)continue
      details+='<details><summary>'+title+'</summary>'+escape(source===o.recheck?source.reason:'')
      if(source.naver)details+=link('네이버',source.naver)
      if(source.kakao)details+=link('카카오',source.kakao)
      if(!source.naver&&!source.kakao&&source!==o.recheck)details+='별도 영상 미확인'
      details+='</details>'
    }
    const colour=o?.apply||(!o&&r?.scope==='visible')?'observed':'held'
    return '<tr data-key="'+escape(id)+'"><td>'+link(id,'/?building='+id)+'</td><td>'+name+'</td><td class="'+colour+'">'+state+'</td><td>'+footage(o,doc,true)+'</td><td>'+footage(o,doc,false)+'</td><td>'+details+'</td></tr>'
  }).join('\n')
  const results=Object.values(log),n=results.filter(x=>x.apply).length
  const photoCount=results.filter(x=>!x.apply&&photos[x.id]).length
  const summary='총 '+rows.length+'개 도형 · 거리 조사 '+results.length+'개(도로면 반영 '+n+'개, 사진·도면만 반영 '+photoCount+'개, 식별 보류 '+(results.length-n-photoCount)+'개) · 별도 자료 대조 '+extra.length+'개 · 그랑레브 동 번호 불일치 '+conflicts+'개 중 현장 번호 확인 '+field+'개'
  return fill(html,{summary,body})
}

function road(html){
  const audit=gis('road-audit'),signals=gis('signal-review'),fixtures=gis('fixture-review')
  const {current,before}=audit,now=current.summary,past=before.summary
  const roads=current.centrelineSegments
  const total=roads.reduce((sum,r)=>sum+r.lengthM,0)
  const fmt=(n,f=0)=>n.toLocaleString('ko-KR',{minimumFractionDigits:f,maximumFractionDigits:f})
  const dist=n=>fmt(n,n>0&&n<10?2:1)+'m'
  const rate=d=>fmt(100*(1-d.missingCentrelinesM/total),1)+'%'
  const changed=r=>r.priorMissingM>r.missingM
  const asof='검토일 '+fixtures.reviewedOn.replaceAll('-','.')+' · '+now.names+'개 도로명 · '+roads.length+'개 구간'
  const stats=[
    ['중심선 반영률',rate(now),'이전 '+rate(past)],
    ['도로면 밖 중심선',dist(now.missingCentrelinesM),'이전 '+dist(past.missingCentrelinesM)],
    ['교점 공백',now.junctionGaps+' / '+now.centerlineCrossings+'곳','이전 '+past.junctionGaps+'곳'],
    ['등록 횡단보도 반영',now.paintedCrosswalks+' / '+now.crosswalks+'곳','이전 '+past.paintedCrosswalks+'곳']
  ].map(([label,value,note])=>'<div><span>'+label+'</span><b>'+escape(value)+'</b>'+small(note)+'</div>').join('')
  const extra=now.paintedAdditionalByColor
  const junctionCount=Object.keys(signals.reviews).length+'곳 상세 대조 · 후보 '+signals.junctions.length+'곳'
  const signalSummary='등록 횡단보도와 별도로 흰색 '+extra.white+'곳, 노란색 '+extra.yellow+'곳을 모형에 추가했습니다. 위치와 폭은 관찰 자료를 바탕으로 추정했습니다.'
  const interpretation='도로면은 '+fmt(audit.comparison.street.addedM2)+'㎡ 늘었습니다. 보완된 '+roads.filter(changed).length+'개 구간은 기존 중심선과 공식 차도면을 대조했습니다. 공백에는 개통 시점이 다르거나 기존 건물과 겹쳐 판단을 보류한 곳도 포함됩니다.'
  const {trees,lamps}=fixtures.summary
  const streetItems='가로수 '+trees.source+'개 중 '+trees.held+'개, 가로등 '+lamps.source+'개 중 '+lamps.held+'개는 차도와 겹쳐 표시를 보류했습니다. 원본 좌표는 유지했습니다.'
  const captions={15145195:'실폭도로',15145144:'도로구간',15129912:'도로부속물',15129910:'교통시설물',15146680:'새주소 건물'}
  const links=audit.sources.map(item=>link(captions[item.source]+' · '+item.date,item.url)).join('')
  const evidence=Object.entries(signals.reviews).map(([id,source])=>{
    const point=signals.junctions.find(j=>j.id===id)
    let refs=link(source.aerial?'과천시 공지':'카카오 로드뷰',source.url)
    for(const [index,url] of (source.aerial||[]).entries())refs+=link('네이버 위성 '+(index+1),url)
    if(['J14','J27'].includes(id))refs+=link('여기서 걷기','/?walk='+id)
    return '<details id="'+escape(id)+'"><summary>'+escape(id+' · '+(point?.roads.join(' / ')||'과천대로12가길'))+small(source.month||'촬영월 미확인')+'</summary><p>'+escape(source.observed)+'</p><div class="refs">'+refs+'</div></details>'
  }).join('\n')
  const results=roads.slice().sort((a,b)=>b.missingM-a.missingM||b.priorMissingM-a.priorMissingM||a.name.localeCompare(b.name,'ko',{numeric:true})||a.id-b.id).map(r=>{
    const title=escape(r.name+' · '+r.id)
    const metric='길이 '+dist(r.lengthM)+' · 폭 '+(r.widthM?dist(r.widthM):'미확인')
    const gaps='이전 공백 '+dist(r.priorMissingM)+' → 현재 '+dist(r.missingM)+' · 보도 중첩 '+dist(r.sidewalkM)
    const note=r.buildingConflictM?'건물과 겹친 공백 '+dist(r.buildingConflictM)+'는 추가 확인이 필요합니다.':
      '도로명코드 '+r.code+' · 실폭도로 대조 '+r.realWidthIDs.length+'건 · 차도면 대조 '+r.carriagewayIDs.length+'건'
    return '<article data-key="'+escape(r.id)+'"><h3>'+title+'</h3><p>'+metric+'</p><p>'+gaps+'</p>'+small(note)+'</article>'
  }).join('\n')
  const summary='실폭도로 '+current.roadsUsed.length+'건 적용 · 별도 검토 '+current.roadsIsolated.length+'건 · 차도면 '+current.carriageways.length+'건 대조'
  return fill(html,{asof:escape(asof),stats,results,summary:escape(summary),junctionCount:escape(junctionCount),
    signalSummary:escape(signalSummary),evidence,interpretation:escape(interpretation),fixtures:escape(streetItems),links})
}

export function reviewStatic(html,filename){
  const name=basename(filename)
  if(name==='survey.html')return survey(html)
  if(name==='road-review.html')return road(html)
  return html
}
