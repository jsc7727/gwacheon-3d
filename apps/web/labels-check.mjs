import {strict as assert} from 'node:assert'
import {readFileSync} from 'node:fs'
import {buildingLabel,matchBuilding,reviewScope,unitEvidence} from '@gc/assets/building-label.mjs'

const load=file=>JSON.parse(readFileSync(new URL('../../packages/'+file,import.meta.url),'utf8'))
const {buildings}=load('assets/map.json')
const docs=Object.assign({},...['grandrev','lecento','gwacheon-gate','business-street']
  .map(name=>load('gis/'+name+'-review.json')))
const records=Object.entries(docs)
const matches=value=>records.filter(([key])=>matchBuilding(buildings[key],key,value)).map(([key])=>key).sort()

for(const [key,doc] of records){
  const b=buildings[key]
  assert.equal(b.architectureReview?.scope,doc.scope,key+' review scope')
  assert.equal(b.architectureReview.url,doc.url,key+' source')
  assert.equal(b.observed.sign,doc.sign,key+' sign')
  assert.ok(matches(b.address).includes(key),key+' address')
  assert.deepEqual(matches(key),[key])
  if(doc.scope==='complex')assert.equal(reviewScope(b),'단지 내 유사 동 참고',key)
}
const conflicts=records.filter(([,r])=>r.unitConflict)
assert.equal(conflicts.length,7)
assert.equal(conflicts.filter(([,r])=>r.fieldUnit).length,3)
for(const [key,doc] of conflicts){
  const b=buildings[key]
  const r=b.architectureReview
  for(const prop of ['fieldUnit','planUnit','planFloors','unitConflict']){
    assert.equal(r[prop]??null,doc[prop]??null,key+' '+prop)
  }
  assert.notEqual(r.planUnit,b.unit)
  assert.ok(unitEvidence(b).includes('현장 표기 '+(r.fieldUnit||'미확인')))
  assert.deepEqual(matches('지도 '+b.unit),[key])
  assert.deepEqual(matches('LH 배치도 '+r.planUnit),[key])
  assert.deepEqual(matches('현장 '+r.planUnit),r.fieldUnit?[key]:[])
  assert.equal(matches('그랑레브'+b.unit).length,2)
}
assert.deepEqual(matches('현장 701동'),['B_11956'])
assert.deepEqual(matches('그랑레브 701동'),['B_11954','B_11956'])
assert.deepEqual(matches('LECENTO 503동'),['B_11693'])
assert.deepEqual(matches('디센트로1차'),['B_14092'])
assert.deepEqual(matches('디센트로 2차'),['B_14091'])
assert.deepEqual(matches('HILLS.AVENUE'),['B_14091'])
assert.deepEqual(matches('금강공업 과천사옥'),['B_12832'])
assert.deepEqual(matches('kumkang kind'),['B_12832'])
assert.ok(buildingLabel(buildings.B_12832,'B_12832').includes('금강공업'))
assert.equal(reviewScope(buildings.B_11693),'단지 내 유사 동 참고')
assert.equal(buildings.B_14091.roofEvidence.status,'held')
assert.ok(buildings.B_14091.architectureReview.roofPhoto)
assert.ok(buildingLabel(buildings.B_11551,'B_11551').includes('북측 건물'))
const allMatches=query=>Object.keys(buildings).filter(key=>matchBuilding(buildings[key],key,query))
for(const query of ['TESTER COFFEE','테스터커피','테스터 커피 과천갈현점','다온당라이프 테스터커피']){
  assert.deepEqual(allMatches(query),['B_12071'],query)
}
for(const query of ['Gallery Cafe 봄','Gallery Café 봄','봄갤러리','갤러리카페 봄']){
  assert.deepEqual(allMatches(query),['B_8805'],query)
}
assert.ok(buildings.B_12071.observed.note.includes('테스터커피 과천갈현점'))
assert.equal(matchBuilding({...buildings.B_12071,observed:null},'B_12071','테스터커피'),false)
for(const [id,unit] of [['B_8309','A동'],['B_8308','B동']]){
  for(const name of ['솔하임','Sol Heim'])assert.deepEqual(allMatches(name+' '+unit),[id])
}
assert.deepEqual(allMatches('메이플빌리지 1동'),['B_8005'])
if(buildings.B_458.observed?.sign==='Gien · 24'){
  assert.deepEqual(allMatches('지앙 가일로 24'),['B_458'])
  assert.deepEqual(allMatches('Gien 24'),['B_458'])
}
assert.equal(matchBuilding({...buildings.B_458,observed:null},'B_458','지앙'),false)
// Tested against the actual map rows so a missed import or a sign copied to
// the other wing cannot produce an apparently successful search.
for(const [key,queries] of [
  ['B_13192',['이노스피어','과천유스월드','Gwacheon Youthworld']],
  ['B_472',['OPERA MUSEUM','오페라박물관 가일로 56']],
  ['B_447',['애니카랜드 가일로 8']],
  ['B_12891',['샌드로그','SAND.LOG','샌드로그 과천대로6길 75']],
  ['B_3113',['티스테이션 과천청사점','T Station 과천대로 157']],
]){
  if(buildings[key].architectureReview?.districtStudy!=='2026-12-frontage')continue
  for(const query of queries)assert.deepEqual(allMatches(query),[key],query)
}
console.log('Checked',records.length,'building labels, 7 unit conflicts and 3 observed field numbers')

// 6na-gil west · nagil/r2
for(const [id,queries] of [
  ['B_446',["키움어린이집","키움어린이집 가일로 10-1"]],
  ['B_12096',["갈현파크뷰","TIGER VAPE","과천전자담배","bhc CHICKEN","bhc 과천대로6나길 80"]],
  ['B_12734',["MOYEORA","MOYEORA 78-7"]],
  ['B_13391',["추원재"]],
  ['B_14234',[]]
]){
  const b=buildings[id]
  assert.equal(b.architectureReview?.districtStudy,'2026-12-frontage',id)
  assert.deepEqual(allMatches(id),[id])
  assert.ok(allMatches(b.address).includes(id),b.address)
  assert.deepEqual(allMatches(b.address.replaceAll(' ','')),[id],b.address)
  for(const q of queries)assert.deepEqual(allMatches(q),[id],q)
}
