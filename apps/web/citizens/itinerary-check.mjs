// --write regenerates the original itinerary.json only, including its
// retained long walking option. The evening replay uses return-paths.js,
// independently checked by node apps/web/citizens/return-paths-check.mjs.
import assert from 'node:assert/strict'
import {readFileSync,writeFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js'
import {avoidPoles} from '../walk/pole-avoidance.js'
import {createRouter} from '../walk/route.js'
import {smoothRoute,visibleSegment} from '../walk/sightline.js'
import {roadSpans} from '../walk/road-spans.js'
import {columns,columnRadius} from '../walk/bridge-columns.js'
import {footfall} from '../walk/surface.js'
import {service} from '../transit/service.js'
import {furniturePoles} from '../street-furniture.js'

const output=new URL('../../../packages/gis/itinerary.json',import.meta.url)
const hashes={}
function read(file){
  const bytes=readFileSync(new URL('../../../packages/assets/'+file,import.meta.url))
  hashes[file]=createHash('sha256').update(bytes).digest('hex')
  return file.endsWith('.json')?JSON.parse(bytes):bytes
}
const {bounds,poles,walls,channels}=read('walk.json'),{buildings}=read('map.json'),stops=read('stops.json')
const raw=avoidPoles(read('walk-grid.bin'),bounds,furniturePoles)
const grid=raw.map(c=>c<48?c:0)
const route=createRouter(grid,bounds)
const obstacles=[...poles,...furniturePoles,...columns.map(([x,y])=>[x,y,columnRadius])]
const edges=[]
for(const ring of [...walls.slice(0,-1),...channels]){
  for(let i=2;i<ring.length;i+=2)edges.push([ring[i-2],ring[i-1],ring[i],ring[i+1]])
}
function clearance(x,y,u,v,a,b){
  const dx=u-x,dy=v-y, t=Math.min(1,Math.max(0,((a-x)*dx+(b-y)*dy)/(dx*dx+dy*dy||1)))
  return Math.hypot(x+t*dx-a,y+t*dy-b)
}
let minPole=Infinity,minWall=Infinity
function checkSegment([x,y],[u,v]){
  const l=Math.min(x,u)-1,r=Math.max(x,u)+1,s=Math.min(y,v)-1,n=Math.max(y,v)+1
  for(const [a,b,radius] of obstacles)minPole=Math.min(minPole,clearance(x,y,u,v,a,b)-radius-.08)
  for(const [a,b,c,d] of edges){
    if(Math.max(a,c)<l||Math.min(a,c)>r||Math.max(b,d)<s||Math.min(b,d)>n)continue
    const det=(u-x)*(d-b)-(v-y)*(c-a)
    if(det){
      const m=((a-x)*(d-b)-(b-y)*(c-a))/det,t=((a-x)*(v-y)-(b-y)*(u-x))/det
      assert(!(m>=0&&m<=1&&t>=0&&t<=1),'wall intersection')
    }
    minWall=Math.min(minWall,clearance(x,y,u,v,a,b),clearance(x,y,u,v,c,d),
      clearance(a,b,c,d,x,y),clearance(a,b,c,d,u,v))
  }
}
const bytes=read('dist/city.glb')
const {scene}=await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
  .parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'')
const objects=new Map()
scene.traverse(o=>{if(o.isMesh)objects.set(o.name,o)})
const ground=footfall(objects,()=>NaN)
const places={},paths={}
function place(id,name,xy){
  const [e,n]=xy
  places[id]={id,name,x:e,y:+ground(e,n).toFixed(4),z:-n}
  assert(Number.isFinite(places[id].y))
}
for(const n of [12676,14091,12252,10877,11211,11671,12672,12092,11831,11694,13591]){
  const id='B_'+n,b=buildings[id]
  place(id,b.architectureReview?.displayName||[b.name,b.unit].filter(Boolean).join(' '),stops[id])
}
for(const [n,sign] of [[12252,'STARBUCKS'],[11671,'얌샘김밥'],[11831,'쌀국수']]){
  const id='B_'+n
  assert(buildings[id].observed.sign.includes(sign))
  places[id].name+=' · '+sign
}
assert.deepEqual(service.stops.map(s=>s.id),['220000092','220000028'])
for(const {id,name,wait} of service.stops){
  place(id,name,wait)
  assert(Math.abs(places[id].y-wait[2])<.001)
}
const point=id=>[places[id].x,-places[id].z]
const distance=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1])
function track(a,b){
  const cells=route(point(a),point(b),{allCells:true})
  assert.deepEqual(cells[0],point(a))
  assert.deepEqual(cells.at(-1),point(b))
  const path=smoothRoute(cells,grid,bounds)
  assert.deepEqual(roadSpans(path,raw,bounds),[])
  // Retain every horizontal turn. Subdivide the height profile at curbs
  // and grade changes without rounding EN coordinates off the approved line.
  const points=[[...point(a),places[a].y]]
  let length=0,step=0
  for(let i=1;i<path.length;i++){
    const p=path[i-1],q=path[i]
    checkSegment(p,q)
    assert(visibleSegment(p,q,grid,bounds))
    const len=distance(p,q),steps=Math.ceil(len/.1),profile=[points.at(-1)]
    length+=len
    for(let j=1;j<=steps;j++){
      const x=p[0]+(q[0]-p[0])*j/steps,n=p[1]+(q[1]-p[1])*j/steps
      const z=+ground(x,n).toFixed(4)
      assert(Number.isFinite(z))
      step=Math.max(step,Math.abs(z-profile.at(-1)[2]))
      profile.push([x,n,z])
    }
    function compress(start,end){
      let peak=.012,split
      for(let j=start+1;j<end;j++){
        const z=profile[start][2]+(profile[end][2]-profile[start][2])*(j-start)/(end-start)
        const error=Math.abs(z-profile[j][2])
        if(error>peak){peak=error;split=j}
      }
      if(split){compress(start,split);compress(split,end)}
      else points.push(profile[end])
    }
    compress(0,steps)
  }
  console.log(a,b,Math.round(length)+'m',points.length,'nodes',step.toFixed(3)+'m max step')
  assert(step<.16)
  paths[a+'-'+b]=points
}
for(const [from,to] of [[12676,220000092],[220000028,14091],[14091,12252],[14091,12676],
  [10877,11211],[11211,11671],[12672,12092],[12092,11831],[11694,13591],[13591,12252]]){
  track(...[from,to].map(n=>n<1e6?'B_'+n:String(n)))
}
console.log({minPole,minWall})
assert(minPole>=.355&&minWall>=.355)
const data={hashes,crs:'EPSG:5186 ENU metres relative to 198450,534750,55. Places in Three x=E y=U z=-N.',
  note:'공용 건물 외부 도착점과 정류장 인근 대기점. 피벗과 동선은 연출이며 실측 출입구, 실내, 영업 여부, 이용자 또는 실제 운행시각을 뜻하지 않음. 귀가는 차도 셀을 피한 동측 도보 우회.',
  places,paths}
if(process.argv.includes('--write'))writeFileSync(output,JSON.stringify(data)+'\n')
else assert.deepEqual(JSON.parse(readFileSync(output)),data)

if(!process.argv.includes('--write')){
  const {itineraryPeople,sampleItinerary}=await import('./itinerary.js')
  const {sampleBus}=await import('../transit/service.js')
  const gap=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z)
  const {sampleReturnBus}=await import('../transit/return-service.js')
  const {returnPaths}=await import('./return-paths.js')
  const cell=({x,z})=>(Math.floor(-z)-bounds[1])*(bounds[2]-bounds[0])+Math.floor(x)-bounds[0]
  const dark=p=>{
    assert.equal(p.protectedCrossing,false)
    assert.equal(p.junction,null)
    assert.equal(p.crossingLight,null)
    assert.equal(p.crossingRemaining,0)
  }
  const minji=itineraryPeople.find(person=>person.id==='minji')
  const evening=minji.schedule.filter(leg=>leg.start>=18)
  assert.deepEqual(evening.map(leg=>[leg.activity,leg.target.id]),[
    ['walk','J07E'],['wait','J07E'],['walk','J07W'],['walk','220000029'],
    ['wait','220000029'],['bus','220000082'],['walk','J09W'],['wait','J09W'],
    ['walk','J09E'],['walk','B_12676'],['home','B_12676']
  ])
  assert.equal(evening[0].start,18)
  assert.equal(evening[4].end,18+12/60)
  assert.equal(evening[5].end,18+21/60)
  assert.equal(minji.returnBus.fromArs,'21001')
  assert.equal(minji.returnBus.toArs,'21072')
  assert.equal(minji.returnBus.routeId,minji.bus.routeId)
  assert.equal(minji.schedule.filter(leg=>leg.start>=18&&leg.activity==='walk').length,6)
  let visits=0,transfers=0,walking=0,protectedRoad=0
  const signals=[]
  for(const person of itineraryPeople){
    const sample=h=>sampleItinerary(person,h)
    assert.equal('returnBus' in person,Boolean(person.bus))
    assert.equal(sample(person.demoHour).activity,'walk')
    assert.deepEqual(sample(0),sample(24))
    assert.deepEqual(sample(-1),sample(23))
    for(const [index,leg] of person.schedule.entries()){
      const {start,end,activity,origin,target}=leg
      const key=origin.id+'-'+target.id
      const at=sample(start),before=sample(start-1e-7),last=sample(end-1e-7)
      assert(gap(before,at)<.02,key)
      assert(gap(last,sample(end))<.02,key)
      assert(gap(at,origin)<.001&&gap(last,target)<.002,key)
      if(before.visible&&at.visible){
        assert(Math.abs(before.fade-at.fade)<.002,key)
        assert(Math.abs(before.walkWeight-at.walkWeight)<.002,key)
        assert(Math.cos(before.yaw-at.yaw)>.999,key)
      }
      const mid=sample((start+end)/2)
      assert.equal(mid.activity,activity)
      if(!leg.crossing&&!leg.junction)dark(mid)
      if(activity==='walk'){
        const j09=key==='J09W-J09E'
        if(returnPaths[key])assert.equal(leg.path.points,returnPaths[key])
        if(leg.crossing){
          signals.push(leg.crossing)
          assert.equal(leg.crossing,j09?'J09':'J07')
          assert.equal(person.schedule[index-1].junction,leg.crossing)
          assert.equal(at.crossingLight,'green')
          assert.equal(at.crossingRemaining,Math.ceil((end-start)*3600))
          assert.equal(sample(end-7.01/3600).crossingLight,'green')
          assert.equal(sample(end-7/3600).crossingLight,'flash')
          assert.equal(last.crossingRemaining,1)
          dark(sample(end))
        }
        for(let i=0,n=Math.ceil(leg.path.length/.125);i<n;i++){
          const p=sample(start+(end-start)*i/n)
          assert([p.x,p.y,p.z,p.yaw,p.phase,p.fade,p.travel].every(Number.isFinite))
          assert(Math.abs(p.y-ground(p.x,-p.z))<.16)
          if(leg.crossing){
            assert.equal(p.protectedCrossing,true)
            assert.equal(p.junction,leg.crossing)
            assert(p.crossingRemaining>0&&p.crossingLight!=='red')
            assert.equal(p.fade,1)
          }else dark(p)
          // No change to the shared grid. Only the exact audited, protected
          // J09 crossing line may traverse road cells from the original grid.
          const k=cell(p)
          if(j09&&leg.crossing==='J09'&&raw[k]===48){
            assert(p.protectedCrossing&&p.visible)
            assert.equal(leg.path.points,returnPaths['J09W-J09E'])
            protectedRoad++
          }else assert(grid[k]>0&&grid[k]<48,key)
          walking++
        }
      }else if(activity==='bus'){
        const ride=start<12?person.bus:person.returnBus
        assert.equal(leg.ride,ride)
        assert.equal(person.schedule[index-1].ride,ride)
        assert.equal(origin.id,ride.fromId)
        assert.equal(target.id,ride.toId)
        assert.equal(start,ride.start)
        assert.equal(end,ride.end)
        const busAt=start<12?sampleBus:sampleReturnBus
        for(let seconds=0;seconds<540;seconds++){
          const h=start+seconds/3600,p=sample(h),vehicle=busAt(h)
          assert.equal(p.ride,ride)
          dark(p)
          if(seconds>=38&&seconds<=502)assert(gap(p,vehicle)<.001&&!p.visible)
          if(p.visible)assert(gap(p,seconds<270?origin:target)<.001)
        }
        assert(at.visible&&last.visible)
        transfers++
      }else if(activity==='wait'){
        assert(mid.visible&&!mid.walkWeight)
        assert(gap(at,mid)===0&&gap(mid,last)===0)
        if(leg.junction){
          assert.equal(at.junction,leg.junction)
          assert(at.protectedCrossing)
          assert(Math.abs((end-start)*3600-20)<1e-7)
          assert.equal(at.crossingRemaining,20)
          assert.equal(mid.crossingRemaining,10)
          assert.equal(last.crossingRemaining,1)
          assert.equal(last.crossingLight,'red')
          assert.equal(leg.ride,undefined)
        }else assert.equal(leg.ride,person.schedule[index+1].ride)
      }else{
        assert(!mid.visible&&gap(mid,target)===0)
        if(activity==='lunch')visits++
      }
    }
    // Scrub backwards while reusing the same output object, including the
    // transitions from a crossing to an indoor leg and from a bus to a wait.
    const out={}
    for(const leg of [...person.schedule].reverse()){
      const hour=(leg.start+leg.end)/2
      assert.equal(sampleItinerary(person,hour,out),out)
      assert.deepEqual(out,sample(hour))
    }
  }
  assert.deepEqual(signals,['J07','J09'])
  assert(protectedRoad>300&&protectedRoad<350)
  assert.equal(visits,itineraryPeople.length)
  assert.equal(transfers,2)
  console.log({visits,transfers,walking,signals,protectedRoad})
}
