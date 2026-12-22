// Independent replay: no browser, no mutations to the normal dispatch plan.
import assert from 'node:assert/strict'
import {vehicleSchedule} from '../traffic-vehicles.js'
import {routes,positionAt} from '../overview-motion.js'
import {ambientTurns} from './ambient.js'
import {signalState} from '../traffic-cycle.js'
import {dayPattern} from '../day-pattern.js'
import {localService} from '../transit/operation.js'
import {crossingRoutes} from '../citizens/crossings.js'
import {seatedVisitor} from '../citizens/seat.js'
import pairs from '../commute-paths.json' with {type:'json'}
import signals from '../traffic-signals.json' with {type:'json'}
import data from './paths.json' with {type:'json'}

const source=routes()
const paths=new Map(data.paths.map(p=>[p.id,p]))
const people=[...source.filter(r=>!r.car),...crossingRoutes(180)]
const human=Math.hypot(2.30,.93)+.55
let pedestrianGap=Infinity,vehicleGap=Infinity,busGap=Infinity,frames=0
const point=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z)

// Test the full length of all walking and crossing polylines, including
// people who could arrive after a time-of-day switch. Midpoint balls
// cover the full segments between samples and complete turns of the body.
for(const id of ['J27-R','J06-L']){
  const p=paths.get(id),head=signals.heads.find(h=>h.id===p.head)
  assert.ok(head.type==='vehicle'&&head.junction===p.junction&&head.phase===p.phase)
  assert.ok(Math.abs((head.facing-p.entryBearing+360)%360-180)<10)
  for(let i=1;i<p.points.length;i++){
    const a=p.points[i-1],b=p.points[i],x=(a[0]+b[0])/2,y=(a[1]+b[1])/2
    const d=Math.hypot(b[0]-a[0],b[1]-a[1])/2
    for(const {nodes} of people)for(let j=1;j<nodes.length;j++){
      const [u,v]=nodes[j-1],[w,z]=nodes[j]
      const dx=w-u,dy=z-v
      const f=Math.max(0,Math.min(1,((x-u)*dx+(y-v)*dy)/(dx*dx+dy*dy)))
      pedestrianGap=Math.min(pedestrianGap,Math.hypot(u+dx*f-x,v+dy*f-y)-human-d)
    }
  }
}
assert.ok(pedestrianGap>.4)

// Check rectangle separation in the axes of both bodies independently
// of the runtime midpoint bounds. Do not cull occupants by their fade.
function gap(p,q,coach){
  const long=coach?5.25:2.3,wide=coach?1.225:.93
  const dx=p.x-q.x,dz=p.z-q.z
  const c=Math.abs(Math.cos(q.yaw-p.yaw)),s=Math.abs(Math.sin(q.yaw-p.yaw))
  const along=a=>Math.abs(dx*Math.sin(a)+dz*Math.cos(a))
  const across=a=>Math.abs(dx*Math.cos(a)-dz*Math.sin(a))
  return Math.max(along(p.yaw)-2.3-c*long-s*wide,across(p.yaw)-.93-s*long-c*wide,
    along(q.yaw)-long-2.3*c-.93*s,across(q.yaw)-wide-2.3*s-.93*c)
}
function run(hour,dt,total,change=false){
  const demand=dayPattern(hour)
  const schedule=vehicleSchedule(source,pairs,signals,signalState,demand)
  const ambient=ambientTurns(schedule),local=localService()
  const starts=[]
  let prev,blink=false,line=false
  const q={}
  for(let i=0;i<=Math.floor(total/dt);i++){
    const time=i*dt
    if(change&&time>=52)dayPattern([8,12,2,18][Math.floor((time-52)/13)%4],demand)
    schedule.advance(time)
    const p=ambient.advance(time)
    if(!p){
      if(prev)assert.ok(prev.fade<.06&&blink&&line)
      prev=null
      continue
    }
    frames++
    const path=paths.get(p.id)
    assert.ok(!path.reviewOnly&&['J27-R','J06-L'].includes(p.id))
    const h=signals.heads.find(s=>s.id===path.head)
    const phase=signalState(time,h.junction,h.phase)
    assert.equal(phase.light,'green')
    assert.equal(phase.walk,'red')
    if(!prev){
      const lookBack=signalState(time-(path.turn==='left'?.75:.5),h.junction,h.phase)
      assert.equal(lookBack.light,'green','No clear approach window before '+p.id)
      assert.equal(lookBack.walk,'red')
      assert.equal(p.fade,0)
      assert.ok(Math.abs(p.travel)<1e-6)
      starts.push([p.id,+time.toFixed(2)])
      blink=line=false
    }else{
      assert.equal(p.id,prev.id)
      assert.ok(p.travel>prev.travel&&point(p,prev)<=Math.max(prev.speed,p.speed)*dt+.00001)
      assert.ok(Math.abs(p.fade-prev.fade)<dt*1.7)
      assert.ok(Math.abs(p.speed-prev.speed)<=dt*1.35)
      assert.ok(p.braking>=0&&p.braking<=1)
      assert.ok(p.speed*Math.abs(p.yaw-prev.yaw)/dt<2.15)
      if(prev.travel<path.stop+.7&&p.travel>=path.stop+.7)line=true
    }
    if(p.indicator){
      blink=true
      assert.equal(p.indicator,path.turn==='left'?1:-1)
    }
    if(p.travel>=path.stop&&p.travel<=path.turnEnd+3)assert.equal(p.fade,1)
    if(i%11===0)assert.deepEqual(ambient.advance(time),p)
    for(const v of schedule.vehicles)if(v.active){
      positionAt(v.lane.route,v.d,q)
      if(Math.abs(q.x-p.x)>15||Math.abs(q.z-p.z)>15)continue
      const separation=gap(p,q,v.coach)
      vehicleGap=Math.min(vehicleGap,separation)
      assert.ok(separation>.3,[p.id,time,v.id,separation].join(' '))
    }
    const arrival=local(time,demand.hour)
    if(arrival?.bus)busGap=Math.min(busGap,gap(p,arrival.bus,true))
    for(const visitor of arrival?.queue??[])assert.ok(point(p,visitor)>human)
    assert.ok(point(p,seatedVisitor(time,demand))>human)
    prev=p
  }
  console.log({hour,dt,change,starts})
  return starts
}

const morning=run(8,.04,330)
const night=run(2,.04,330)
run(18,.12,330)
const jumps=run(2,.08,460,true)
assert.ok(jumps[0][1]<52)
assert.ok(morning.some(([id])=>id==='J27-R'))
assert.deepEqual(new Set(night.map(([id])=>id)),new Set(['J06-L','J27-R']))
assert.ok(Number.isFinite(busGap)&&busGap>.5&&Number.isFinite(vehicleGap))
console.log({frames,pedestrianGap,vehicleGap,busGap})
