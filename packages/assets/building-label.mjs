// The street sign, sales drawing, and address register may not agree.
// Keep each number searchable without mutating the district's GIS keys.
export function unitNote(b) {
  const r=b.architectureReview
  if(!r?.unitConflict)return ''
  const visible=r.fieldUnit?'현장 '+r.fieldUnit:'LH 배치도 '+r.planUnit
  return visible+' · 지도 '+b.unit
}

export function buildingLabel(b,key) {
  const name=b.architectureReview?.displayName||b.name
  const suffix=key==='B_11551'?'북측 건물':key==='B_11552'?'남측 건물':
    b.unit?.startsWith('주건축물')||b.architectureReview?.displayName?'':b.unit
  return [name,unitNote(b)||suffix].filter(Boolean).join(' ')
}

export function unitEvidence(b) {
  const r=b.architectureReview
  if(!r?.unitConflict)return ''
  return ['지도·대장 '+b.unit,'LH 배치도 '+r.planUnit,
    '현장 표기 '+(r.fieldUnit||'미확인')].join(' / ')
}

// A district study can also be in the street log. Only append new IDs.
export function districtReviews(buildings,reviews) {
  return Object.keys(buildings).filter(id=>!reviews[id]&&buildings[id].architectureReview?.districtStudy)
}

export function permitDetails(b) {
  const facts=[]
  if(b.mapFloors!=null)facts.push(['원본 지도 층수',b.mapFloors+'층'])
  if(b.approvalDate)facts.push(['사용승인일',String(b.approvalDate).replace(/^(\d{4})(\d{2})(\d{2})$/,'$1-$2-$3')])
  return facts
}

export function reviewScope(b,review) {
  const r=b.architectureReview
  if(review?.timeConflict)return '현존 미확인'
  if(review&&!review.apply&&(b.documentReview||r?.scope==='visible'))return '사진·도면 참고 · 도로면 식별 보류'
  if(r?.scope==='complex')return '단지 내 유사 동 참고'
  if(r?.fieldUnit)return '현장 동 번호 확인'
  if(r?.scope==='aerial')return '항공사진·과거 영상 참고'
  if(r?.scope==='visible')return '입면 일부 확인'
  if(b.documentReview||r)return '사진·도면 참고'
  if(b.sideEvidence?.scope==='complex')return '유사 동 참고'
  if(review?.apply)return '거리 외관 일부 확인'
  if(b.sideEvidence)return '추가 입면 일부 확인'
  return b.reference?'공개 자료 참고':'외관 미확인'
}

const normalize=x=>String(x).normalize('NFKC').toLowerCase().replace(/[\s·.,()]/g,'')
const numberedUnit=/(지도대장|지도|대장|현장표기|현장|lh배치도|lh|배치도)(\d{3})동?/g
export function matchBuilding(b,key,value) {
  const r=b.architectureReview
  let q=normalize(value)
  // Qualifiers bind to the next number. An unqualified number deliberately
  // keeps both possible buildings, so users can compare the two sources.
  for(const [,source,no] of q.matchAll(numberedUnit)){
    const unit=source.startsWith('현장')?r?.fieldUnit:
      source.startsWith('lh')||source==='배치도'?r?.planUnit:b.unit
    if(unit!==no+'동')return false
  }
  q=q.replace(numberedUnit,'')
  if(!q)return true
  const names=[b.name,r?.displayName]
  if((key==='B_8309'||key==='B_8308')&&b.name==='솔하임')names.push('Sol Heim')
  if(key==='B_8005'&&b.unit==='메이플빌리지 제1동')names.push('메이플빌리지 1동')
  // Only apply storefront aliases to the corresponding reviewed sign.
  if(key==='B_458'&&b.observed?.sign==='Gien · 24')names.push('지앙')
  if(key==='B_12071'&&b.observed?.sign==='TESTER COFFEE')names.push('테스터커피 과천갈현점')
  if(key==='B_8805'&&b.observed?.sign?.includes('Gallery Café 봄')){
    names.push('Gallery Cafe 봄','갤러리 카페 봄','봄 갤러리')
  }
  if(b.name?.includes('르센토'))names.push('르센토','LECENTO')
  if(b.name?.includes('그랑레브'))names.push('그랑레브','GRANDREV')
  const units=[b.unit,r?.planUnit,r?.fieldUnit].filter(Boolean)
  const list=[buildingLabel(b,key),key,b.address,b.observed?.sign,...units]
  for(const name of names.filter(Boolean))list.push(name,...units.map(unit=>name+unit))
  const terms=list.filter(Boolean).map(normalize)
  if(terms.some(term=>term.includes(q)))return true
  return value.trim().split(/\s+/).every(word=>terms.some(term=>term.includes(normalize(word))))
}
