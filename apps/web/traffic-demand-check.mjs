// Simulated commuter demand. These are behavioural checks, not traffic counts.
import assert from 'node:assert/strict'
import {vehicleSchedule,busState} from './traffic-vehicles.js'
import {routes,positionAt} from './overview-motion.js'
import {signalState} from './traffic-cycle.js'
import pairs from './commute-paths.json' with {type:'json'}
import signals from './traffic-signals.json' with {type:'json'}

const profiles=[
  {hour:8,vehicles:1,morning:1},
  {hour:12,vehicles:.66,lunch:1},
  {hour:18,vehicles:.97,evening:1},
  {hour:2,vehicles:.09,night:1}
].map(v=>({morning:0,lunch:0,evening:0,night:0,people:0,...v}))
const start=d=>vehicleSchedule(routes(),pairs,signals,signalState,d)
const counts=state=>{
  const live=state.vehicles.filter(v=>v.active)
  return {live:live.length,inbound:live.filter(c=>c.lane.inbound>.25).length,
    outbound:live.filter(c=>c.lane.inbound<-.25).length}
}
const snapshots=profiles.map(d=>counts(start(d)))
console.log('Initial ground vehicle cohorts',snapshots)
assert.ok(snapshots[0].live>snapshots[1].live&&snapshots[2].live>snapshots[1].live)
assert.ok(snapshots[1].live>snapshots[3].live*3)
assert.ok(snapshots[0].inbound>snapshots[2].inbound&&snapshots[2].outbound>snapshots[0].outbound)
const demand={...profiles[0]},state=start(demand)
const lanes=[...state.legs.values()]
const last=state.vehicles.map(v=>({d:v.d,lane:v.lane,active:v.active,speed:v.speed,trip:0}))
const busViews=new Map(),stops=new Set()
let inside=0,spillback=0,walkConflict=0,held=0
const truncated=lanes.filter(l=>l.clipped)
assert.equal(truncated.length,12)
for(const l of truncated)assert.ok(l.to+(l.allowBus?5.25:2.3)<l.clipped.at)
const dt=.04
let braking=0,entries=0,join=0,exit=0,minGap=Infinity,maxDecel=0,red=0,wait=0
for(let frame=1;frame<=12000;frame++){
  const t=dt*frame
  // Include abrupt jumps as well as normal smoothing from the clock.
  if(frame===3000)Object.assign(demand,profiles[3])
  if(frame>=6000&&frame<=6100){
    const f=(frame-6000)/100
    for(const k in demand)demand[k]=profiles[3][k]+f*(profiles[2][k]-profiles[3][k])
  }
  if(frame===9000)Object.assign(demand,profiles[1])
  if(frame%3000===0)console.log('Time',t,demand.hour,counts(state))
  state.advance(t)
  let queued=0,live=0
  for(const lane of lanes){
    queued+=lane.cars.length
    for(let j=1;j<lane.cars.length;j++){
      const a=lane.cars[j-1],b=lane.cars[j]
      minGap=Math.min(minGap,b.d-a.d-a.half-b.half)
    }
  }
  for(let j=0;j<state.vehicles.length;j++){
    const car=state.vehicles[j],old=last[j]
    assert.ok(car.braking>=0&&car.braking<=1)
    if(car.active){
      live++
      assert.ok(car.fade>0)
      if(car.braking>.5)braking++
      if(!old.active){
        join++
        assert.equal(car.d,car.lane.from)
        assert.ok(car.fade<.06)
      }else{
        assert.equal(car.trip,old.trip)
        assert.equal(car.lane,old.lane)
        assert.ok(car.d>=old.d&&car.d-old.d<=dt*car.lane.route.speed+.001)
        maxDecel=Math.max(maxDecel,(old.speed-car.speed)/dt)
        if(car.boxBlocked&&car.wait==='queue')held++
        for(const light of car.lane.lights){
          if(car.d+car.half>light.at&&car.d-car.half<light.clear){
            inside++
            if(car.speed<.1)spillback++
            if(signalState(t,light.junction,light.phase).walk!=='red')walkConflict++
          }
          if(old.d+car.half<light.at&&car.d+car.half>=light.at){
            if(signalState(t,light.junction,light.phase).light!=='green')red++
            entries++
          }
        }
      }
      if(car.wait==='signal'){
        assert.ok(car.speed===0&&car.braking===1)
        wait++
      }
    }else{
      assert.equal(car.fade,0)
      assert.equal(car.speed,0)
      if(old.active){
        assert.equal(old.d,old.lane.to)
        exit++
      }
    }
    if(car.coach){
      const s=busState(car,t,true,positionAt)
      const prev=busViews.get(s.id)
      if(prev)assert.ok(Math.hypot(s.cameraX-prev.cameraX,s.cameraZ-prev.cameraZ)<.65)
      if(s.waitReason==='busStop')stops.add(s.stopId)
      busViews.set(s.id,s)
    }
    old.active=car.active;old.d=car.d;old.lane=car.lane;old.speed=car.speed;old.trip=car.trip
  }
  assert.equal(live,queued)
  assert.equal(state.buses.size,18)
}
console.log('Demand replay',{minGap,maxDecel,red,wait,entries,join,exit,braking,stops})
assert.equal(red,0)
assert.ok(minGap>=2.0999&&maxDecel<3.6)
assert.ok(wait&&entries&&join&&exit&&braking)
assert.equal(busViews.size,18)
for(const lane of lanes)if(lane.stop)assert.ok(stops.has(lane.stop.id))

console.log('Junction frames',{inside,spillback,walkConflict,held,shortened:truncated.length})
assert.ok(held>0&&inside>0)
assert.equal(spillback,0)
assert.equal(walkConflict,0)

// Isolate boarding from the other time-of-day controls. Only the number of
// waiting people at this exact stop differs. A later change of that count
// cannot alter the scheduled release once the bus is at the kerb.
function platformReplay(waiting,seconds){
  const demand={...profiles[0]}
  const city=vehicleSchedule(routes(),pairs,signals,signalState,demand,
    id=>id==='220000125'?waiting:0)
  const bus=city.buses.get('R1664-22'),stages=new Set()
  let duration=0,deadline=0,first=0,delayed=0,queued=false,release=0
  for(let frame=0;frame<seconds/dt;frame++){
    const t=frame*dt
    city.advance(t)
    const s=busState(bus,t,true,positionAt)
    if(s.stopStage){
      assert.equal(s.stopId,'220000125')
      assert.equal(s.speed,0)
      assert.equal(s.waitReason,'busStop')
      assert.equal(s.doorsOpen,s.stopStage==='exchange')
      assert.ok(!s.canBoard||s.doorsOpen&&s.dwellRemaining>1.8)
      if(!deadline){
        duration=s.dwellRemaining
        deadline=t+duration
        if(!first)first=duration
        waiting=0
      }
      assert.ok(Math.abs(t+s.dwellRemaining-deadline)<1e-6)
      stages.add(s.stopStage)
      const car=bus.lane.cars[bus.lane.cars.indexOf(bus)-1]
      if(car?.wait==='queue'&&car.speed===0){
        assert.ok(bus.d-bus.half-car.d-car.half>=3.29)
        queued=car
      }
    }else{
      assert.ok(!s.doorsOpen&&!s.canBoard&&s.dwellRemaining===0)
      if(deadline){
        assert.ok(t>=deadline-1e-7)
        deadline=0
        if(queued)release=t
      }
      if(release&&queued.speed>0){
        delayed=t-release
        break
      }
    }
  }
  assert.deepEqual([...stages],['opening','exchange','closing'])
  return {first,delayed}
}
const empty=platformReplay(0,170),busy=platformReplay(2,75)
assert.ok(busy.first>empty.first+1.8)
assert.ok(empty.delayed>.25&&empty.delayed<2)
console.log('Boarding stop, door sequence, rear clearance and restart delay', {empty,busy})
