// Synthetic names and occupations. The linked day is a neighbourhood
// example, never a claim that this lane reaches a particular doorway.
import {itineraryPeople} from './itinerary.js'
import {profile} from './profiles.js'

const family=[...'김이박최정강조윤장임한오서신권황안송전홍유고문손양백허남심노하곽성차주우구민진배']
const given=[
  '선우 지훈 준호 민우 시우 태영 수현 지환 준서 현준 준혁 현우 진호 민규 동현 수호 지성 정우 건우 성준 승현 태훈 지섭 우진 재원 하준 태현 재윤 도현 성호 시현 유준 영훈 성민 주원 진우 태민 정민 규민 동훈 재민 현수 현빈 재훈 지후 우현 선호 연우 영민 준영'.split(' '),
  '하은 지아 혜원 수빈 지유 서윤 민서 다연 은지 지안 하영 은서 예린 은채 소윤 서진 나연 지우 가은 서아 하린 다은 채원 서현 연서 아영 수아 현지 지은 아윤 수진 혜진 다희 예나 윤아 유진 지영 지민 다현 지혜 소연 나은 유나 소희 소영 유림 윤서 하윤 서영 지수'.split(' ')
]
const occupations={
  B_14091:['약사','약국 사무원','의료 행정 담당자','간호사','공인중개사','시설 관리자','건물 관리사','간호조무사','상가 운영 매니저','부동산 상담원'],
  B_11211:['게임 기획자','게임 개발자','캐릭터 디자이너','게임 테스터','서버 개발자','사운드 디자이너'],
  B_12092:['교재 편집자','교육 콘텐츠 기획자','교재 디자이너','교정 담당자','교육 서비스 개발자','일러스트레이터','강의 영상 편집자','교재 마케터'],
  B_13591:['물리치료사','간호사','치과위생사','치과의사','의료 행정 담당자','한의사','진료 상담사','의료 기사']
}
const examples=itineraryPeople.map(day=>({
  day,paths:[...new Set(day.schedule.filter(s=>s.path).map(s=>s.path.points))]
}))

function distanceTo(paths,x,n){
  let best=Infinity
  for(const nodes of paths)for(let i=1;i<nodes.length;i++){
    const a=nodes[i-1],b=nodes[i]
    const dx=b[0]-a[0],dy=b[1]-a[1]
    const u=x-a[0],v=n-a[1]
    const t=Math.max(0,Math.min(1,(u*dx+v*dy)/(dx*dx+dy*dy)))
    best=Math.min(best,(u-t*dx)**2+(v-t*dy)**2)
  }
  return Math.sqrt(best)
}

function startPoint(route,slot){
  const {nodes,distance,offset,gap,span,margin}=route
  const d=route.path.crossing?span*.5:margin+(offset+gap*slot)%span
  let i=1
  while(i+1<nodes.length&&distance[i]<d)i++
  const a=nodes[i-1],b=nodes[i],t=(d-distance[i-1])/(distance[i]-distance[i-1])
  return {x:a[0]+t*(b[0]-a[0]),z:-a[1]-t*(b[1]-a[1])}
}

function match(route,{x,z},key){
  let best=Infinity,day,matchM
  const distance=p=>Math.hypot(p.x-x,p.z-z)
  for(const [i,item] of examples.entries()){
    const p=item.day,metres=distanceTo(item.paths,x,-z)
    // Garden paths favour residential destinations, aprons favour offices
    // or shops. A small stable preference varies near-ties between slots.
    let near=Math.min(distance(p.office),distance(p.lunch))
    if(route.path.kind==='garden')near=distance(p.home)
    else if(route.path.kind!=='apron'){
      near=Math.min(near,distance(p.home))
      if(p.bus)for(const leg of p.schedule)if(leg.activity==='bus'){
        near=Math.min(near,distance(leg.origin),distance(leg.target))
      }
    }
    const preference=((key*7817+i*3727)%10007)/10007
    // Distant alternatives are illustrative too. Permit modest variation
    // there, but do not move a direct path match to a different workplace.
    const score=metres===0?-1:metres+Math.min(28,near*.27)+preference*(12+Math.min(62,metres*.26))
    if(score<best){best=score;day=p;matchM=metres}
  }
  return {day,matchM}
}

const cache=new WeakMap()
export function residentIdentity(route,slot,look=profile(route.index,slot),point=null){
  const {index}=route
  if(route.car||!Number.isInteger(index)||index<0||index>=200||
      !Number.isInteger(slot)||slot<0||slot>=route.count||slot>=10)throw RangeError('Invalid resident slot')
  if(!point&&cache.get(route)?.[slot])return cache.get(route)[slot]
  // 184 pedestrian lanes, up to ten slots each. An affine permutation
  // modulo 2000 avoids duplicate full names, regardless of selection order.
  const key=index*10+slot
  const n=(key*839+353)%2000
  const name=family[n%40]+given[look.face==='F'?1:0][Math.floor(n/40)]
  const {day,matchM}=match(route,point??startPoint(route,slot),key)
  const jobs=occupations[day.office.id]
  const job=jobs[Math.floor(look.seed*jobs.length)]
  const identity=Object.freeze({id:'p-'+index+'-'+slot,name,job,day,matchM,illustrative:true})
  if(!point){
    if(!cache.has(route))cache.set(route,[])
    cache.get(route)[slot]=identity
  }
  return identity
}
