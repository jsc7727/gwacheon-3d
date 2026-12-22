// Ground transport is an illustration, not a prediction of live traffic.
// A leg is part of an audited, directed ENU lane. We never draw an invented
// U-turn, a chord to a stop pin, or a vehicle travelling against its lane.
import city from '@gc/assets/map.json' with {type:'json'}
import stops from './overview-buses.json' with {type:'json'}

// Relative proximity to existing offices is a demand proxy only. No new
// positions, lane links or observed trip counts are implied.
const offices=['B_11551','B_12873','B_12307','B_11211','B_12292'].map(id=>
  city.buildings[id].centroid.map((v,i)=>v-city.origin[i]))
const officeDistance=([x,y])=>Math.min(...offices.map(([e,n])=>Math.hypot(e-x,n-y)))

// The validated opposite carriageway of R1664-22 passes a second GBIS
// stop. Test the forward door, the right side and the terrain again on each
// refresh. It is a pause near the stop, not a traversable line to the kerb.
function returnStop(lane){
  if(lane.route.path.id!=='R1664-80'||!lane.allowBus)return
  const pin=stops.stops.find(s=>s.id==='220000125')
  if(!pin)return
  const {nodes,distance}=lane.route
  for(let i=1;i<nodes.length;i++){
    const [x,y,z]=nodes[i-1],b=nodes[i],len=distance[i]-distance[i-1]
    const dx=(b[0]-x)/len,dy=(b[1]-y)/len
    const run=(pin.x-x)*dx+(pin.y-y)*dy
    const side=(pin.x-x)*dy-(pin.y-y)*dx
    const at=distance[i-1]+run-3.8
    if(run>=0&&run<=len&&side>=1.3&&side<=5.6&&at>lane.from+12&&at<lane.to-12&&
      Math.abs(pin.z-(z+(b[2]-z)*run/len))<.35)return {at,id:pin.id}
  }
}

const clearance=2.1,terminalHold=1.85
const doorOpen=.55,doorClose=.8,exchange=1.8
// One simulated transfer spans 1.8 seconds in the pedestrian clock. Sample
// only this platform on arrival. A slider change or a late arrival must not
// move the departure deadline while the bus is stopped.
function serviceStop(car,time,demand,platformLoad){
  const count=Math.min(6,Math.max(0,Math.floor(platformLoad?.(car.lane.stop.id)??0)))
  const rush=demand?Math.min(1,demand.morning+demand.evening):0
  const base=3.65+3.4*rush+(demand?1.2*demand.lunch-1.1*demand.night:0)
  const dwell=base+count*1.05
  car.visited=true
  car.doorAt=time+doorOpen
  car.closeAt=car.doorAt+dwell
  car.until=car.closeAt+doorClose
}
const smooth=t=>t<=0?0:t>=1?1:t*t*(3-2*t)
const separation=(a,b)=>a.half+b.half+clearance
function compass(route,from,to){
  // Closest survey points give a direction name for a single-ended leg.
  const nearest=d=>route.nodes[route.distance.findIndex(x=>x>=d)]
  const a=nearest(from),b=nearest(to)
  const angle=Math.round(Math.atan2(b[0]-a[0],b[1]-a[1])/(Math.PI/4))
  return ['북','북동','동','남동','남','남서','서','북서'][(angle+8)%8]
}

export function vehicleSchedule(tracks,commutes,signals,signalState,demand=null,platformLoad=null){
  const legs=new Map(),vehicles=[],buses=new Map(),parked=new Set()
  // Rank is deterministic, independent of frame rate or the time slider.
  // New demand only changes eligibility at an entry, never in mid-lane.
  function occupancy(lane){
    const directional=(demand.morning-demand.evening)*lane.inbound
    return Math.min(1,Math.max(0,demand.vehicles*(1-.17*(demand.morning+demand.evening)+.24*directional)))
  }
  function endPoint(lane,station){
    const {nodes,distance}=lane.route
    const i=distance.findIndex(v=>v>=station)
    const t=(station-distance[i-1])/(distance[i]-distance[i-1])
    return nodes[i-1].map((x,j)=>x+t*(nodes[i][j]-x))
  }
  for(const route of tracks){
    const {path,margin,span}=route
    if(!route.car||path.viaduct)continue
    const from=margin,to=margin+span
    legs.set(path.id,{route,from,to,phase:'oneway',cars:[],lights:[],
      origin:path.road+' '+compass(route,to,from)+'쪽',destination:path.road+' '+compass(route,from,to)+'쪽'})
  }
  for(const pair of commutes.routes){
    for(const [i,spec] of pair.legs.entries()){
      const opposite=pair.legs[1-i],lane=legs.get(spec.id)
      if(!lane||lane.next||!legs.has(opposite.id)||spec.from>=spec.to)
        throw Error('Invalid commute '+pair.id)
      Object.assign(lane,{from:spec.from,to:spec.to,origin:spec.label,destination:opposite.label,
        phase:i===0?'outbound':'return',next:legs.get(opposite.id),allowBus:pair.bus})
    }
  }
  // A third parallel lane may reuse a return lane. Every actor joins the
  // same physical queue there and retains its own outgoing home leg.
  for(const pair of commutes.sharedReturns??[]){
    const [from,back]=pair.legs
    const lane=legs.get(from.id),shared=legs.get(back.id)
    if(!lane||lane.next||!shared?.next||back.from!==shared.from||back.to!==shared.to)
      throw Error('Inconsistent shared return '+pair.id)
    Object.assign(lane,{from:from.from,to:from.to,origin:from.label,destination:back.label,
      phase:'outbound',allowBus:!!lane.route.path.bus,next:shared,shared:true})
  }
  for(const [id,lane] of legs){
    const {route,from}=lane
    lane.lights=(signals.stops[id]??[]).filter(s=>s.at>from+6&&s.at<lane.to-2.5)
    // Some audited legs stop inside a junction. End those upstream at
    // the last safe holding position. A green releases the hidden handoff,
    // never an extra metre of unvalidated road beyond the terminal.
    const half=lane.allowBus||route.path.bus?5.25:2.3
    const clipped=lane.lights.find(s=>s.clear+half+.65>lane.to)
    if(clipped){
      lane.to=clipped.at-half-.65
      lane.clipped=clipped
    }
    const {to}=lane,spacing=(to-from)/route.count
    lane.inbound=Math.tanh((officeDistance(endPoint(lane,from))-officeDistance(endPoint(lane,to)))/100)
    lane.entryAt=0
    // A GBIS pause only belongs to a confirmed side of the original
    // permitted lane, and only when that station remains on this leg.
    const centre=route.stop?route.stop.centre+route.margin:null
    if(centre>from+6&&centre<to-6)lane.stop={at:centre,id:route.stop.stop}
    if(demand)lane.stop??=returnStop(lane)
    for(let slot=0;slot<route.count;slot++){
      const coach=route.path.bus&&slot===0
      const colour=route.index*17+slot*7
      const car={id:coach?id:id+'/'+slot,lane,home:lane,coach,colour,
        type:coach?2:colour%3===0?1:0,half:coach?5.25:2.3,
        d:from+spacing*(slot+.10+.8*route.offset/route.gap),speed:0,
        rank:(route.index*.618033989+slot*.381966011+.314159)%1,active:true,braking:0,
        fade:1,wait:null,until:0,visited:false,trip:0,departure:null,
        doorAt:0,closeAt:0,releaseAt:0}
      // The first coach leaves the stop-side end slowly if its initial
      // signal is already red. It then brakes using the same controller
      // as every subsequent trip and vehicle.
      const early=coach&&lane.lights.find(light=>light.at-from<spacing&&
        signalState(0,light.junction,light.phase).light==='red')
      if(early)car.d=from+.5
      vehicles.push(car)
      if(coach)buses.set(id,car)
      if(demand&&!coach&&car.rank>=occupancy(lane)){
        car.d=from;car.active=false;car.fade=0;car.until=.5+car.rank*4
        parked.add(car)
      }else lane.cars.push(car)
    }
    // Keep the first bus at the stop side of a short approach. Re-space
    // the passenger cars beyond the junction if they all fit there.
    const first=lane.cars[0],signal=lane.lights[0]
    if(lane.cars.length>1&&first?.coach&&signal&&first.d+first.half<signal.at&&signal.at-from<spacing){
      const exit=signal.clear+2.95
      const step=(to-exit)/(lane.cars.length-1)
      if(step>6.7)for(let j=1;j<lane.cars.length;j++)lane.cars[j].d=exit+(j-.5)*step
    }
    // Starting the clock must not spawn vehicles on a crossing. Move
    // vehicles to a free end of the box while keeping bumper clearance.
    let ceiling=to
    for(let i=lane.cars.length-1;i>=0;i--){
      const car=lane.cars[i],leader=lane.cars[i+1]
      if(leader)ceiling=leader.d-separation(car,leader)
      car.d=Math.min(car.d,ceiling)
      for(const light of lane.lights){
        if(car.d+car.half>light.at-.65&&car.d-car.half<light.clear+.65){
          const exit=light.clear+car.half+.65
          car.d=exit<=ceiling?exit:light.at-car.half-.65
        }
      }
      if(car.d<from-.001)throw Error('No initial holding space '+id)
    }
    // Initialise at a safe rolling speed, including the approach to a red light.
    for(let i=lane.cars.length-1;i>=0;i--){
      const car=lane.cars[i],leader=lane.cars[i+1]
      if(leader&&leader.d-car.d<separation(car,leader)-1e-6)throw Error('Commute too short '+id)
      drive(car,leader,0,0)
      if(car.coach)car.speed=Math.min(car.speed,.55)
    }
  }

  function drive(car,leader,time,dt){
    // Reserve each vehicle's furthest guaranteed queue position before
    // the next potential stop. Process front to back, including stopped
    // buses. A departing leader releases its reservation only after removal.
    car.storage=leader?Math.min(car.lane.to,leader.storage-separation(car,leader)):car.lane.to
    if(car.until>time){
      car.storage=car.d
      if(car.departure)car.fade=Math.max(demand ? .001 : 0,smooth((time-car.until+.42)/.42))
      return
    }
    if(car.departure){car.departure=null;car.fade=1}
    const {lane,d,half}=car
    const decel=car.coach?2.35:3.1
    let target=lane.to,reason='terminal'
    car.boxBlocked=false
    if(lane.clipped&&signalState(time,lane.clipped.junction,lane.clipped.phase).light!=='green')
      reason='signal'
    const peak=demand?Math.min(1,demand.morning+demand.evening):0
    const stream=demand?(demand.morning-demand.evening)*lane.inbound:0
    const pressure=demand?Math.min(1,Math.max(0,.68*peak+.38*stream+.23*demand.lunch)):0
    const accel=(car.coach?1.55:2.2)*(1-.16*pressure)
    const cruise=lane.route.speed*(1-.36*pressure)
    if(car.coach&&lane.stop&&!car.visited&&lane.stop.at>=d){
      target=lane.stop.at;reason='busStop'
      car.storage=Math.min(car.storage,target)
    }
    for(const light of lane.lights){
      if(light===lane.clipped)continue
      const stop=light.at-half-.65
      if(stop<d-.0001||stop>=target)continue
      const phase=signalState(time,light.junction,light.phase)
      // Do not count the painted box as storage. Reserve room for our
      // entire vehicle behind the leader, not just our front bumper.
      const room=stop-d,braking=car.speed*car.speed/(2*decel)
      car.storage=Math.min(car.storage,stop)
      const blocked=leader&&(leader.d-leader.half<light.at||
        leader.storage-separation(car,leader)<light.clear+half+.65)
      // Plan through the rear bumper using a conservative peak-hour
      // speed and the time to accelerate from a standing start. The
      // simulated controller gives 4 s yellow and 2 s all-red.
      const floor=lane.route.speed*(demand ? .64 : 1)
      const runTime=(light.clear+half-d)/floor+Math.max(0,floor-car.speed)**2/(2*accel*floor)
      const soon=room<braking+2
      const closing=soon&&room+.0001>=braking&&
        phase.remaining<Math.max(1.7,runTime-3,(room+.7)/Math.max(car.speed,2)+.45)
      if(phase.light!=='green'||closing||blocked){
        target=stop
        car.boxBlocked=!!blocked&&phase.light==='green'
        reason=car.boxBlocked?'queue':'signal'
      }
    }
    // Drivers leave a little extra room behind an unloading coach. Ease
    // the space in during final braking, and out as it pulls away.
    const atPlatform=leader?.coach&&lane.stop&&Math.abs(lane.stop.at-leader.d)<8
    if(leader){
      const standOff=atPlatform?1.2*smooth(1-Math.abs(lane.stop.at-leader.d)/8):0
      const limit=leader.d-separation(car,leader)-standOff
      if(limit<target){target=limit;reason='queue'}
    }
    const left=Math.max(0,target-d)
    // Release the queue as a wave. A stationary driver responds to the
    // vehicle immediately ahead, not to a distant signal turning green.
    // Re-evaluate storage and signals on every step during the reaction.
    if(dt&&car.speed===0&&(car.wait==='queue'||car.wait==='signal')&&
       (reason==='queue'||reason==='signal'||left>.22)){
      const ready=left>.22&&(reason!=='queue'||leader?.speed>.3||left>1.2)
      if(!ready)car.releaseAt=0
      else if(!car.releaseAt)car.releaseAt=time+.32+.29*car.rank+(car.coach?.17:0)
      if(!ready||time<car.releaseAt){
        car.speed=0
        car.braking=1
        car.storage=d
        if(!ready)car.wait=reason
        return
      }
    }
    car.releaseAt=0
    // Reserve both the distance covered this step and v²/(2a) afterwards.
    const q=decel*dt*.5
    const safe=Math.max(0,Math.sqrt(Math.max(0,q*q+2*decel*left-decel*dt*car.speed))-q)
    let wanted=Math.min(cruise,safe)
    if(reason==='queue'&&leader){
      // Brake earlier when the queue ahead is compressing. On restart
      // the following car closes the remaining gap gradually.
      const closingSpeed=Math.max(0,car.speed-leader.speed)
      const buffer=closingSpeed*(.26+.34*pressure)
      // Read brake lights further up the queue for a gentler approach,
      // transitioning to a short crawl at the tail of a stopped line.
      const crowded=leader.braking>.3||leader.speed<1
      const headway=1.25+.32*car.rank+.54*pressure
      const response=crowded?Math.min(headway,.76+left*.069):headway
      wanted=Math.min(wanted,Math.max(0,leader.speed+(left-buffer)/response))
    }
    // Settle the last few centimetres at the normal deceleration even
    // when two animation calls leave an extremely short final substep.
    if(reason==='queue'&&left<.25&&wanted<.1)wanted=0
    const v=dt?Math.min(car.speed+accel*dt,Math.max(wanted,car.speed-decel*dt)):wanted
    const delta=(v+car.speed)*.5*dt
    const previous=car.speed
    car.wait=null
    if(left<=delta+1e-7){
      car.d=Math.max(target,d)
      car.speed=0
      car.wait=reason
      if(reason==='busStop')serviceStop(car,time,demand,platformLoad)
      if(reason==='terminal')car.until=time+terminalHold
    }else{
      car.speed=v
      car.d+=delta
      if(v===0&&left<.25&&reason==='queue')car.wait=reason
    }
    const brake=car.wait?1:dt?Math.min(1,Math.max(0,(previous-car.speed)/(decel*dt))):0
    car.braking=brake>=car.braking?brake:Math.max(brake,car.braking-dt*3.5)
  }

  // Only move a queued actor to an empty entry after it has stopped.
  // The camera can travel while the actor is hidden. Its wheels never
  // leave a validated leg, even transiently between simulation steps.
  function depart(lane,car,time){
    const next=car.home.shared&&lane!==car.home?car.home:
      lane.next&&(!car.coach||lane.allowBus)?lane.next:lane
    const rear=next.cars[0]
    if(!demand&&rear&&rear!==car&&rear.d-next.from<separation(car,rear)+.5)return
    lane.cars.pop()
    if(demand){
      parked.add(car)
      car.active=false
    }else next.cars.unshift(car)
    let duration=lane===next ? .8 : 2.4
    if(car.coach&&lane!==next){
      const a=endPoint(lane,lane.to),b=endPoint(next,next.from)
      // A spread-out terminus needs a longer camera handoff. This is
      // camera time only, never a visible lane or a crossing trajectory.
      duration=Math.max(duration,.42+Math.hypot(b[0]-a[0],b[1]-a[1])*.105)
    }
    car.departure={from:lane,start:time,paired:lane!==next,duration}
    car.lane=next
    car.d=next.from
    car.trip++
    car.visited=false
    car.fade=0
    car.until=time+duration
  }

  function join(car,time){
    const lane=car.lane
    if(!car.coach&&car.rank>=occupancy(lane))return
    if(time<lane.entryAt||time<car.until-.42)return
    const rear=lane.cars[0]
    if(rear&&rear.d-lane.from<separation(car,rear)+1)return
    parked.delete(car)
    // A waiting actor is never in the driving queue. Begin the visible
    // departure on admission; blocked entries cannot reserve road space.
    car.departure??={from:lane,start:time,paired:false,duration:.42}
    car.active=true
    car.until=time+.42
    car.fade=.001
    car.braking=1
    lane.cars.unshift(car)
    lane.entryAt=time+1.3
  }
  let now=0
  function advance(time){
    while(now<time){
      const dt=Math.min(.04,time-now)
      now=Math.min(time,now+dt)
      for(const car of parked)join(car,now)
      for(const lane of legs.values()){
        const queue=lane.cars
        for(let i=queue.length-1;i>=0;i--){
          const car=queue[i]
          if(car.wait==='terminal'&&!car.departure){
            car.fade=smooth((car.until-now)/.42)
            if(now>=car.until)depart(lane,car,now)
          }else drive(car,queue[i+1],now,dt)
        }
      }
    }
  }
  return {legs,vehicles,buses,advance}
}

export function busState(car,time,playing,positionAt){
  const {lane,d,departure}=car
  const current=positionAt(lane.route,d,{})
  const paired=!!(car.home.next&&car.home.allowBus)
  const stopped=car.wait==='busStop'&&!departure
  const stopStage=!stopped?null:time<car.doorAt?'opening':time<car.closeAt?'exchange':'closing'
  const doorsOpen=stopStage==='exchange'
  let {x:cameraX,y:cameraY,z:cameraZ,yaw:cameraYaw}=current
  if(departure?.paired){
    const before=positionAt(departure.from.route,departure.from.to,{})
    const u=smooth((time-departure.start)/(departure.duration-.42))
    const delta=current.yaw-before.yaw
    cameraX=before.x+(current.x-before.x)*u
    cameraY=before.y+(current.y-before.y)*u
    cameraZ=before.z+(current.z-before.z)*u
    cameraYaw=before.yaw+Math.atan2(Math.sin(delta),Math.cos(delta))*u
  }
  const destination=car.home.shared&&lane!==car.home?car.home.origin:lane.destination
  return {...current,id:car.id,road:lane.route.path.road,fade:car.fade,remaining:Math.max(0,lane.to-d),
    speed:playing?car.speed:0,braking:car.braking,stopped:car.speed<.1,waitReason:car.wait,stopId:lane.stop?.id??null,
    stopStage,doorsOpen,canBoard:doorsOpen&&car.closeAt-time>=exchange,
    dwellRemaining:stopped?Math.max(0,car.until-time):0,
    paired,trip:car.trip,transfer:!!departure,origin:lane.origin,destination,
    direction:lane.origin+' → '+destination,phase:paired?lane.phase:'oneway',
    cameraX,cameraY,cameraZ,cameraYaw}
}
