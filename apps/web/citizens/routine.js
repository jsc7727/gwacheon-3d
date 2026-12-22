// Illustrative daily activity, entirely on the already checked pedestrian
// polylines. A stop or address is a proximity cue, never a new destination.
import busData from '../overview-buses.json' with {type:'json'}
import signals from '../traffic-signals.json' with {type:'json'}
import goals from '../../../packages/assets/stops.json' with {type:'json'}
import {signalState} from '../traffic-cycle.js'

const clamp=x=>Math.min(1,Math.max(0,x))
const ease=x=>{const a=clamp(x);return a*a*(3-2*a)}
const seed=i=>((i+1)*.61803398875)%1
// Commercial/office exterior goals within 1 m of a checked path. No indoor
// access is inferred. The two buildings on 가일로 55 share one approach.
const offices=[12851,12873,12251,11272,14351,12095]
const shops=[3112,423,13951,897,458,478,13471,10879]
// Only endpoints within 3 m of both the pedestrian head and a crossing
// stripe (generated/street.json). Do not connect either side of a road.
const crossings=['J06-p7','J13-p5','J13-p7','J14-p0','J14-p2','J16-p0',
  'J16-p3','J16-p4','J16-p5','J16-p7','J22-p1','J22-p4','J27-p1','J27-p7',
  'S12-p0','S12-p1','S12-p3']

function nearest(lanes,x,y,radius,z){
  let best
  for(const lane of lanes){
    const {nodes,distance}=lane.route
    for(let j=1;j<nodes.length;j++){
      const [a,b,h]=nodes[j-1],[c,d,k]=nodes[j]
      const l=distance[j]-distance[j-1]
      const t=clamp(((x-a)*(c-a)+(y-b)*(d-b))/(l*l))
      const gap=Math.hypot(a+(c-a)*t-x,b+(d-b)*t-y)
      if(gap>=radius||z!=null&&Math.abs(h+(k-h)*t-z)>.6)continue
      radius=gap
      best={lane,at:distance[j-1]+l*t,gap}
    }
  }
  return best
}

function landmarks(lanes){
  const street=lanes.filter(l=>['apron','sidewalk'].includes(l.route.path.kind))
  for(const stop of busData.stops){
    const match=nearest(street,stop.x,stop.y,4,stop.z)
    if(!match)continue
    const {lane,at}=match
    if(at<3||lane.route.distance.at(-1)-at<3)continue
    lane.events.push({at,type:'bus',id:stop.id,stop})
  }
  for(const id of [...offices,...shops]){
    const goal=goals['B_'+id]
    if(!goal)continue
    const match=nearest(street,goal[0],goal[1],1)
    if(!match)continue
    const {lane,at}=match
    if(at<3||lane.route.distance.at(-1)-at<3||lane.events.some(e=>Math.abs(e.at-at)<3))continue
    lane.events.push({at,type:'visit',id:'B_'+id,office:offices.includes(id)})
  }
  for(const head of signals.heads){
    if(!crossings.includes(head.id)||head.type!=='pedestrian')continue
    const match=nearest(street,head.x,head.y,3)
    if(!match)continue
    const {at,lane}=match,length=lane.route.distance.at(-1)
    if(Math.min(at,length-at)>.1||lane.events.some(e=>e.type==='wait'))continue
    lane.reverse=at<.1
    lane.events.push({type:'wait',id:head.id,junction:head.junction,at:lane.reverse?2.25:length-2.25})
  }
  // The planned bench-side bed in lecento-garden.json is next to the
  // established walkway. Pause on the path, not on an inferred seat.
  const bench=nearest(lanes.filter(l=>l.route.path.kind==='garden'),198,90,1)
  if(bench)bench.lane.events.push({type:'rest',id:'lecento',at:bench.at})
  for(const lane of lanes){
    const {path,span,margin,index}=lane.route
    if(path.kind==='stream'||path.kind==='garden'&&!lane.events.length)
      lane.events.push({type:'rest',id:path.id,at:margin+span*(.32+.36*seed(index))})
    for(const e of lane.events)e.u=lane.reverse?span+margin-e.at:e.at-margin
    lane.events.sort((a,b)=>a.u-b.u)
    lane.transit=lane.events.some(e=>e.type==='bus')
    lane.business=lane.events.some(e=>e.type==='visit')
  }
}

function pattern(lane,demand){
  const {morning=0,lunch=0,evening=0,night=0,people=1}=demand
  const rush=Math.max(morning,evening)
  const {kind}=lane.route.path
  const outing=kind==='stream'||kind==='garden'
  const multiplier=outing ? .72+.32*lunch+.12*evening :
    lane.transit||kind==='sidewalk' ? .86+.32*rush : lane.business ? .91+.2*rush+.25*lunch : .92+.13*rush
  lane.density=clamp(people*multiplier)
  lane.pace=lane.route.speed*(outing ? .88+.08*lunch : .96+.17*rush-.04*lunch)
  lane.rush=rush
  lane.leisure=lunch+.45*evening
  lane.night=night
}

function waiting(event,lane,slot){
  if(event.type==='wait')return Infinity
  if(event.type==='bus')return (event.id==='220000125'?70:7)+lane.rush*13+slot.key*5
  if(event.type==='visit')return 1.6+2*slot.key+4*(event.office?lane.rush:lane.leisure)
  return (1.3+3*slot.key+4.5*lane.leisure)*(1-.72*lane.night)
}

function arriving(e,buses){
  if(!buses)return false
  // Only a simulated door stop on this exact platform can transfer a
  // passenger. No red lights, camera handoffs or stops across the road.
  for(const b of buses){
    if(!b||b.stopId!==e.id||b.waitReason!=='busStop'||b.transfer||b.fade<.9||b.speed>.1||
       b.doorsOpen===false||b.canBoard===false)continue
    const {x,y,z}=e.stop
    if(Math.hypot(b.x-x,b.z+y)<8&&Math.abs(b.y-z)<1.25)return true
  }
  return false
}

// Keep existing people on exactly the same measured line. A small number
// of walkers share a departure and pause together, with the second person
// one pace behind. Never rearrange a platform, a crossing or a named stop.
function companions(lane){
  const {route,slots,events}=lane
  if(slots.length<2||events.some(e=>e.type!=='rest'||e.id!==route.path.id))return
  if(route.path.kind==='apron'&&route.index%4!==0)return
  if(route.path.kind==='sidewalk'&&route.index%3!==0)return
  let best=Infinity
  for(let j=0;j<slots.length;j++){
    const a=slots[j],b=slots[(j+1)%slots.length]
    const cost=Math.max(a.key,b.key)
    if(cost>=best)continue
    best=cost
    lane.leader=b
    lane.follower=a
  }
  const {leader,follower}=lane
  lane.spacing=1.81+.18*seed(route.index+57)
  leader.partner=follower
  follower.partner=leader
  follow(lane)
}

function follow({leader,follower,route,spacing}){
  follower.u=(leader.u-spacing+route.span)%route.span
  follower.v=leader.v
  follower.wait=leader.wait
  follower.next=leader.next
}

const opacity=(p,route)=>p.opacity*ease(Math.min(p.u,route.span-p.u)/1.4)

function advanceLane(lane,time,dt,buses){
  const {slots,events,route}=lane
  // Advance from a common snapshot. Keep a continuous queue behind an
  // occupied stop and avoid overtake jitter at a path's open endpoint.
  for(const p of slots)p.before=p.u
  for(let j=0;j<slots.length;j++){
    const p=slots[j]
    p.opacity+=Math.sign(p.target-p.opacity)*Math.min(dt/1.8,Math.abs(p.target-p.opacity))
    if(p===lane.follower)continue
    const event=events[p.next]
    if(p.wait>0){
      if(event.type==='wait'){
        if(signalState(time,event.junction,-1).walk==='green')p.wait=0
      }else if(p.exchange>0||event.type==='bus'&&arriving(event,buses)){
        p.exchange+=dt
        if(p.exchange>=1.8)p.wait=0
      }else p.wait=Math.max(0,p.wait-dt)
      if(p.wait>0)continue
      p.next++
      p.exchange=0
    }
    const ahead=slots[(j+1)%slots.length]
    const gap=(ahead.before-p.before+route.span)%route.span
    let speed=lane.pace
    if(slots.length>1)speed=Math.min(speed,Math.max(0,gap-1.35))
    let stop=events[p.next]
    if(stop?.type==='wait'&&stop.u-p.u<1.7&&signalState(time,stop.junction,-1).walk==='green')stop=events[++p.next]
    const left=stop?.u-p.u
    if(left>=0)speed=Math.min(speed,Math.sqrt(3*left))
    p.v=Math.min(speed,p.v+dt*1.7)
    const move=p.v*dt
    if(left<=move+.001){
      p.u=stop.u
      p.v=0
      p.wait=waiting(stop,lane,p)
    }else p.u+=move
    if(p.u>=route.span){
      p.u-=route.span
      p.next=0
    }
  }
  if(lane.leader)follow(lane)
}

export function pedestrianRoutine(routes,demand={}){
  const lanes=routes.filter(r=>!r.car).map(route=>({route,events:[],reverse:route.index%2===1}))
  landmarks(lanes)
  const lookup=new Map()
  for(const lane of lanes){
    const {route,events}=lane
    lookup.set(route,lane)
    pattern(lane,demand)
    const first=events.find(e=>e.type==='bus')
    lane.slots=Array.from({length:route.count},(_,j)=>{
      const key=seed(route.index*13+j*7+21)
      const u=((first?.u??route.offset)+j*route.gap)%route.span
      const opacity=key<lane.density?1:0
      const p={u,key,v:lane.pace,opacity,target:opacity,wait:0,exchange:0,next:0}
      while(events[p.next]?.u<u)p.next++
      if(first&&j===0){
        p.next=events.indexOf(first)
        p.wait=waiting(first,lane,p)
        p.v=0
      }
      return p
    })
    companions(lane)
  }
  const platforms=lanes.filter(lane=>lane.transit)
  function platformLoad(id){
    let load=0
    for(const {events,slots,route} of platforms)for(const p of slots){
      const event=events[p.next]
      if(p.wait>0&&p.exchange===0&&event?.type==='bus'&&event.id===id&&opacity(p,route)>.5)load++
    }
    return load
  }
  let previous
  function advance(time,buses){
    if(!Number.isFinite(time))return
    const dt=previous==null?0:Math.min(2,Math.max(0,time-previous))
    previous=time
    if(!dt)return
    for(const lane of lanes){
      pattern(lane,demand)
      for(const p of lane.slots)p.target=p.key<lane.density?1:0
    }
    const steps=Math.ceil(dt/.1)
    for(let k=1;k<=steps;k++)for(const lane of lanes)
      advanceLane(lane,time-dt+k*dt/steps,dt/steps,buses)
  }
  function sample(route,slot,out){
    const lane=lookup.get(route),p=lane.slots[slot],event=lane.events[p.next]
    const t=p.exchange
    out.activity=t>0?(t<.9?'board':'alight'):p.wait>0?event.type:p.v<.06?'wait':'walk'
    out.walkWeight=ease(p.v/1.1)
    out.reverse=lane.reverse
    out.fade=opacity(p,route)*(t>0?ease(Math.abs(t-.9)/.82):1)
    // The lane recycles beyond its two fade zones. Never glance across
    // the map while just one member has reached the opposite endpoint.
    out.companion=p.partner&&Math.abs(p.u-p.partner.u)<2&&opacity(p.partner,route)>.5&&out.fade>.5?
      (p===lane.leader?1:-1)*(route.index+1):0
    out.landmark=p.wait>0?event.id:null
    return route.margin+(lane.reverse?route.span-p.u:p.u)
  }
  return {advance,sample,platformLoad}
}
