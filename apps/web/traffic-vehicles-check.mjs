// Mechanical replay of the same directed commuters and simulated lights used
// in both cameras. No browser loop, graphics context, or network needed.
import assert from 'node:assert/strict'
import {vehicleSchedule,busState} from './traffic-vehicles.js'
import {routes,positionAt} from './overview-motion.js'
import {signalState} from './traffic-cycle.js'
import pairs from './commute-paths.json' with {type:'json'}
import signals from './traffic-signals.json' with {type:'json'}

const state=vehicleSchedule(routes(),pairs,signals,signalState)
const lanes=[...state.legs.values()]
const paired=lanes.filter(l=>l.next)
assert.equal(paired.length,pairs.routes.length*2+pairs.sharedReturns.length)
assert.deepEqual(new Set(lanes.filter(l=>!l.next).map(l=>l.route.path.id)),new Set(pairs.unpaired))
assert.equal(state.buses.size,18)
assert.ok([...state.buses.values()].every(v=>v.home.next&&v.home.allowBus))
let minGap=Infinity,stops=0,busStops=0,terminal=0,red=0,queue=0,entries=0,brake=0,maxShift=0
const stable=new Map(),prior=new Map(),waits=new Set(),heads=new Set(),busLights=new Set()
let inside=0,spillback=0,walkConflict=0,held=0
const truncated=lanes.filter(l=>l.clipped)
assert.equal(truncated.length,12)
for(const l of truncated)assert.ok(l.to+(l.allowBus?5.25:2.3)<l.clipped.at)
const dt=.04
for(const v of state.vehicles)prior.set(v,{lane:v.lane,d:v.d,speed:v.speed,trip:v.trip})
for(let frame=1;frame<=8000;frame++){
  const clock=frame*dt
  state.advance(clock)
  let live=0
  for(const l of lanes){
    live+=l.cars.length
    for(let k=1;k<l.cars.length;k++){
      const before=l.cars[k-1],after=l.cars[k]
      const gap=after.d-before.d-before.half-after.half
      minGap=Math.min(minGap,gap)
      assert.ok(gap>=2.09999,l.route.path.id)
    }
  }
  assert.equal(live,state.vehicles.length)
  for(const car of state.vehicles){
    const old=prior.get(car)
    assert.ok(car.d>=car.lane.from&&car.d<=car.lane.to+1e-6)
    assert.ok(car.speed>=0&&car.speed<=car.lane.route.speed+.001)
    assert.ok(car.fade>=0&&car.fade<=1)
    if(car.trip!==old.trip){
      // The only allowed discontinuity is a hidden, stationary handover.
      assert.equal(car.fade,0)
      assert.equal(car.speed,0)
      assert.equal(car.d,car.lane.from)
      assert.ok(old.wait==='terminal'||old.d===old.lane.to)
      if(car.home.next){
        assert.notEqual(car.lane,old.lane)
        assert.equal(car.lane,old.lane===car.home?car.home.next:car.home)
      }else assert.equal(car.lane,old.lane)
      terminal++
    }else{
      assert.equal(car.lane,old.lane)
      assert.ok(car.d>=old.d&&car.d-old.d<=car.lane.route.speed*dt+.001)
      brake=Math.max(brake,(old.speed-car.speed)/dt)
      assert.ok(car.speed-old.speed<=2.2*dt+.0001)
      if(car.boxBlocked&&car.wait==='queue')held++
      for(const light of car.lane.lights){
        if(car.d+car.half>light.at&&car.d-car.half<light.clear){
          inside++
          if(car.speed<.1)spillback++
          if(signalState(clock,light.junction,light.phase).walk!=='red')walkConflict++
        }
        if(old.d+car.half<light.at&&car.d+car.half>=light.at){
          assert.equal(signalState(clock,light.junction,light.phase).light,'green',car.id)
          entries++
          heads.add(light.junction)
        }
        if(car.wait==='signal'&&Math.abs(light.at-car.d-car.half-.65)<.001){
          assert.equal(car.speed,0)
          if(signalState(clock,light.junction,light.phase).light==='red'){
            red++
            if(car.coach)busLights.add(car.id)
          }
        }
      }
    }
    if(car.wait==='queue')queue++
    if(car.wait==='busStop'){
      assert.ok(car.coach&&car.speed===0&&car.lane.stop.id)
      assert.ok(Math.abs(car.d-car.lane.stop.at)<.0001)
      busStops++
    }
    if(car.wait){waits.add(car.wait);stops++}
    if(car.coach){
      const p=busState(car,clock,true,positionAt)
      assert.equal(p.id,car.id)
      assert.ok(p.paired&&p.origin&&p.destination&&p.remaining>=0)
      const last=stable.get(car.id)
      if(last){
        const dist=Math.hypot(p.cameraX-last.cameraX,p.cameraY-last.cameraY,p.cameraZ-last.cameraZ)
        maxShift=Math.max(maxShift,dist)
        assert.ok(dist<=.65,car.id+' camera gap '+dist)
      }
      stable.set(car.id,p)
    }
    old.lane=car.lane;old.trip=car.trip;old.speed=car.speed;old.d=car.d;old.wait=car.wait
  }
}
assert.ok(state.vehicles.every(car=>car.trip>0))
assert.ok([...state.buses.values()].every(car=>car.trip>=2))
assert.ok(entries>0&&red>0&&queue>0&&terminal>0)
if(lanes.some(l=>l.stop))assert.ok(busStops>0)
assert.ok(brake<3.5,'Sudden braking '+brake)
console.log('320s illustrated traffic', {vehicles:state.vehicles.length,paired:paired.length,
  unpaired:lanes.length-paired.length,signalStops:lanes.reduce((n,l)=>n+l.lights.length,0),
  crossedOnGreen:entries,junctions:heads.size,busesWaitingOnRed:[...busLights],
  busStopFrames:busStops,terminalHandoffs:terminal,minimumGapM:minGap.toFixed(3),
  maxDeceleration:brake.toFixed(3),maxCameraStepM:maxShift.toFixed(3)})

console.log('Junction frames',{inside,spillback,walkConflict,held,shortened:truncated.length})
assert.ok(held>0&&inside>0)
assert.equal(spillback,0)
assert.equal(walkConflict,0)
