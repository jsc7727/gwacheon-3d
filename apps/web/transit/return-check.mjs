// Run with node apps/web/transit/return-check.mjs. This checks the deployed
// animation contract and source hashes. Use transit_return.py --check for
// the full GIS geometry audit, including vertical separation at the bridge.
import assert from 'node:assert/strict'
import {readFileSync,createReadStream} from 'node:fs'
import {createHash} from 'node:crypto'
import {sampleReturnBus as sample,returnService as data} from './return-service.js'
import {sampleBus,service} from './service.js'
import {queueVisitors} from './queue.js'
import {signalState} from '../traffic-cycle.js'
import {avoidPoles} from '../walk/pole-avoidance.js'
import {furniturePoles} from '../street-furniture.js'

const file=name=>new URL('../../../'+name,import.meta.url)
const json=name=>JSON.parse(readFileSync(file(name),'utf8'))
async function checkHash(path,expected){
  const hash=createHash('sha256')
  for await(const chunk of createReadStream(file(path)))hash.update(chunk)
  assert.equal(hash.digest('hex'),expected,path)
}
const report=json('packages/gis/transit-return-review.json')
await checkHash('apps/web/transit/return-service.json',report.sha256)
for(const [path,hash] of Object.entries(report.inputs))await checkHash(path,hash)
assert(data.dedicatedOnly&&report.registeredCarriagewayCoversBody&&report.exportedRoadCoversBody)
assert.deepEqual(report.conflictsWithNormalTraffic,['R199-58'])
assert(report.underpass.lowerBoundM>4&&report.maxVerticalErrorM<.022)
assert(Object.values(report.gapsM).every(v=>v>0))
for(const s of report.comparison)assert(s.expandedBodyToStopLineM>0&&s.expandedBodyToCrosswalkM>0)
const busInfo=json('apps/web/overview-buses.json')
const route=busInfo.routes.find(r=>r.id===data.routeId)
assert(route&&route.id===service.routeId&&route.no===data.routeNo)
assert.deepEqual(data.stops.map(s=>s.seq),[60,61])
assert.deepEqual(data.stops.map(s=>s.id),route.stops.slice(-2))
assert.deepEqual(data.stops.map(s=>s.ars),['21001','21072'])

const hour=t=>(18*60+13+t/12)/60
assert.equal(sample(hour(-12.001)),null)
assert.equal(sample(hour(96.001)),null)
assert.equal(sample(Infinity),null)
assert.equal(sample(8.25),null)
const out=sample(hour(0)),end=sample(hour(84))
assert.equal(out.phase,'boarding')
assert.equal(end.phase,'alighting')
assert.deepEqual(out.door,data.stops[0].door)
assert.deepEqual(end.door,data.stops[1].door)
assert.equal(out.speed,0)
assert.equal(end.speed,0)
assert(Math.abs(end.travel-data.stops[1].at)<1e-5)
let last=null,maxSpeed=0,maxDelta=0,peakGrade=0
for(let n=-1200;n<=9600;n++){
  const b=sample(hour(n/100))
  assert(!sampleBus(hour(n/100)))
  const {x,y,z,speed,yaw,grade,travel,signalTime}=b
  assert([x,y,z,speed,yaw,grade,travel,signalTime].every(Number.isFinite))
  assert(speed>=0&&speed<8)
  if(travel>0&&travel<40)assert.equal(signalState(signalTime,'J07',0).light,'green')
  if(last){
    assert(travel>=last.travel&&travel-last.travel<.08)
    maxDelta=Math.max(maxDelta,Math.abs(yaw-last.yaw))
  }
  maxSpeed=Math.max(maxSpeed,speed)
  peakGrade=Math.max(peakGrade,Math.abs(grade))
  last=b
}
assert.deepEqual(sample(hour(0)),out)
assert(maxDelta<.02&&peakGrade<.09)

// Validate the selected evening waiting cells against their protected
// approach and departure paths and the actual exported pavement triangles.
const evening=json('packages/gis/return-walk.json')
const day=json('packages/gis/itinerary.json')
const walk=json('packages/assets/walk.json')
const grid=avoidPoles(readFileSync(file('packages/assets/walk-grid.bin')),walk.bounds,furniturePoles)
const paths=[...Object.values(evening.paths),...Object.values(day.paths)]
const publicWalk=json('apps/web/overview-person-paths.json').paths.map(p=>p.points)
const lanes=json('apps/web/overview-car-paths.json').paths
const [west,south,east]=walk.bounds
const visitors=new Map()
for(let i=-1;i<=661;i++){
  const t=18+(10+i/60)/60
  const group=queueVisitors(t)
  if(i<=0||i>=660)assert.equal(group.length,0)
  assert(group.length<=3)
  assert.deepEqual(queueVisitors(t),group)
  for(const a of group){
    assert(a.fade>0&&a.fade<=1&&a.walkWeight===0)
    const p=[a.x,-a.z,a.y]
    for(const b of group)if(b!==a)assert(Math.hypot(a.x-b.x,a.z-b.z)>=2)
    const old=visitors.get(a.visitorIndex)
    if(old)assert.deepEqual(old,p)
    visitors.set(a.visitorIndex,p)
  }
}
assert.equal(visitors.size,5)
assert.equal(queueVisitors(8.19).length,3)
assert.equal(queueVisitors(8.35).length,2)
assert.equal(queueVisitors(14).length,0)
const gap=([x,y],line)=>{
  let minimum=Infinity
  for(let i=1;i<line.length;i++){
    const [a,b]=line[i-1],dx=line[i][0]-a,dy=line[i][1]-b
    const t=Math.min(1,Math.max(0,((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy||1)))
    minimum=Math.min(minimum,Math.hypot(x-a-t*dx,y-b-t*dy))
  }
  return minimum
}
const paving=json('packages/gis/generated/terrain.json').layers.Road_Paving
function pavementZ([x,y]){
  for(const [i,j,k]of paving[1]){
    const [a,b,c]=[i,j,k].map(n=>paving[0][n])
    const dx=b[0]-a[0],dy=b[1]-a[1],ex=c[0]-a[0],ey=c[1]-a[1]
    const det=dx*ey-dy*ex
    if(Math.abs(det)<1e-10)continue
    const u=((x-a[0])*ey-(y-a[1])*ex)/det,v=((y-a[1])*dx-(x-a[0])*dy)/det
    if(u>=0&&v>=0&&u+v<=1)return a[2]*(1-u-v)+b[2]*u+c[2]*v
  }
}
for(const p of visitors.values()){
  const [x,y,z]=p
  assert.equal(grid[Math.floor(y-south)*(east-west)+Math.floor(x-west)],1)
  assert(Math.abs(pavementZ(p)-z)<.001,'Missing or changed sidewalk')
  assert(paths.every(line=>gap(p,line)>1.15))
  assert(publicWalk.every(line=>gap(p,line)>1.15))
  assert(lanes.every(line=>gap(p,line.points)>2.5))
  assert(gap(p,data.points)>3)
  assert([...walk.poles,...furniturePoles].every(([e,n,r])=>Math.hypot(x-e,y-n)>r+1.15))
}
console.log('Evening 6',{samples:10801,maxSpeed,maxDelta,peakGrade,metres:end.travel,startClock:out.signalTime,visitors:visitors.size})
