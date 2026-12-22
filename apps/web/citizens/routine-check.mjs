// No renderer or network. Exercise the actual traffic clock and exported paths.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {routes,positionAt} from '../overview-motion.js'
import {pedestrianRoutine} from './routine.js'
import {vehicleSchedule,busState} from '../traffic-vehicles.js'
import {signalState} from '../traffic-cycle.js'
import signals from '../traffic-signals.json' with {type:'json'}
import pairs from '../commute-paths.json' with {type:'json'}
import stations from '../overview-buses.json' with {type:'json'}
import buildings from '../../../packages/assets/stops.json' with {type:'json'}

const all=routes(),walk=all.filter(r=>!r.car)
const demand={hour:8,morning:1,lunch:0,evening:0,night:0,people:.91,vehicles:1}
const plan=pedestrianRoutine(all,demand)
const traffic=vehicleSchedule(all,pairs,signals,signalState,demand,plan.platformLoad)
assert.equal(walk.length,180)
const slots=walk.flatMap(r=>Array.from({length:r.count},(_,j)=>({r,j})))
assert.equal(slots.length,476)
// The crossing proximity test is independent of the signal lookup. Exclude
// three hidden white paint components just as overview-streets.js does.
const street=JSON.parse(readFileSync(new URL('../../../packages/gis/generated/street.json',import.meta.url)))
const held=[[231,-57,241,-50],[266,-77,273,-68],[340,-97,349,-88]]
const paint=street.overlays.filter(o=>['Road_Cross','Width_Cross','Road_Yellow'].includes(o.name))
  .flatMap(o=>o.vertices.filter(([x,y])=>o.name==='Road_Yellow'||!held.some(([l,b,r,t])=>x>l&&y>b&&x<r&&y<t)))
const seen={bus:new Set(),wait:new Set(),visit:new Set(),rest:new Set(),board:new Set(),alight:new Set()}
const out={}
let peak=0,remaining=0
for(let i=0;i<=2400;i++){
  const t=i*.2
  traffic.advance(t)
  const buses=[...traffic.buses.values()].map(b=>busState(b,t,true,positionAt))
  plan.advance(t,buses)
  let count=0
  for(const slot of slots){
    const {r,j}=slot,d=plan.sample(r,j,out)
    assert.ok(d>=r.margin-1e-6&&d<=r.margin+r.span+1e-6)
    assert.ok(out.fade>=0&&out.fade<=1&&out.walkWeight>=0&&out.walkWeight<=1)
    assert.equal(typeof out.reverse,'boolean')
    if(i){
      const delta=Math.abs(slot.d-d)
      assert.ok(delta<.4||delta>r.span-.4&&slot.fade<.25&&out.fade<.25,'visible discontinuity')
    }
    slot.d=d
    slot.fade=out.fade
    if(out.fade>.5)count++
    const {landmark:id,activity}=out
    if(!id)continue
    assert.equal(out.walkWeight,0)
    if(seen[activity].has(id))continue
    seen[activity].add(id)
    const p=positionAt(r,d,{})
    if(activity==='wait'){
      const head=signals.heads.find(h=>h.id===id)
      assert.ok(head.type==='pedestrian'&&Math.hypot(head.x-p.x,head.y+p.z)<5)
      assert.ok(paint.some(([x,y])=>Math.hypot(x-p.x,y+p.z)<4),id+' lacks a nearby crossing')
      assert.notEqual(signalState(t,head.junction,-1).walk,'green')
    }else if(activity==='visit'){
      const [x,y]=buildings[id]
      assert.ok(Math.hypot(x-p.x,y+p.z)<1)
    }else if(activity!=='rest'){
      const s=stations.stops.find(a=>a.id===id)
      assert.ok(Math.hypot(s.x-p.x,s.y+p.z)<4)
      if(activity==='board')assert.ok(buses.some(b=>b.stopId===id&&b.waitReason==='busStop'))
    }
  }
  if(!i)peak=count
}
assert.equal(seen.wait.size,16)
assert.equal(seen.visit.size,14)
assert.ok(seen.rest.has('lecento')&&seen.visit.has('B_12873'))
assert.ok(seen.bus.has('220000125')&&!seen.bus.has('220000116'))
assert.ok(seen.board.has('220000125')&&seen.alight.has('220000125'))
Object.assign(demand,{hour:2,night:1,morning:0,people:.045})
plan.advance(480,[])
for(const {r,j,d,fade} of slots){
  assert.equal(plan.sample(r,j,out),d)
  assert.equal(out.fade,fade)
}
plan.advance(480.1,[])
for(const {r,j,fade} of slots){
  plan.sample(r,j,out)
  assert.ok(Math.abs(out.fade-fade)<.26)
}
plan.advance(482.1,[])
for(const {r,j} of slots){
  plan.sample(r,j,out)
  if(out.fade>.5)remaining++
}
assert.ok(peak>300&&remaining>0&&remaining<55)
function streamWalkers(settings){
  const sim=pedestrianRoutine(all,settings)
  return slots.filter(({r,j})=>{
    sim.sample(r,j,out)
    return r.path.kind==='stream'&&out.fade>.5
  }).length
}
assert.ok(streamWalkers({lunch:1,people:1})>streamWalkers({morning:1,people:.91}))
console.log('Citizen routines',Object.fromEntries(Object.entries(seen).map(([k,v])=>[k,v.size])),{peak,remaining})
