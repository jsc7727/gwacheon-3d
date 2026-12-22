// Optional rolling movements on the district clock. Straight traffic keeps
// its dispatch, queue and signals. Decline the entire trip before drawing
// anything if another vehicle could reach the same space during the sweep.
import data from './paths.json' with {type:'json'}
import signals from '../traffic-signals.json' with {type:'json'}
import {signalState} from '../traffic-cycle.js'

// The far end of J27-R reaches the R1664-23 bus origin. Retire upstream
// of it, on the straight, after the complete vehicle clears both crossings.
// J27-L and L2 merge over entry points where traffic can spawn at any time.
const options=new Map([['J27-R',14],['J06-L',0]])
const corner=4.6 // m/s; lateral acceleration below 1.9 m/s² on these arcs
const ease=u=>u>=1?1:u<=0?0:u*u*(3-2*u)
const mix=(a,b,u)=>a+(b-a)*u

function movement(path,trim,schedule){
  const head=signals.heads.find(h=>h.id===path.head)
  if(path.reviewOnly||!head||head.type!=='vehicle'||head.junction!==path.junction||
     head.phase!==path.phase||Math.abs((head.facing-path.entryBearing+360)%360-180)>10)return
  const points=path.points,ds=[0]
  for(let i=1;i<points.length;i++){
    const a=points[i-1],b=points[i]
    ds.push(ds[i-1]+Math.hypot(b[0]-a[0],b[1]-a[1]))
  }
  const initial=(180-path.entryBearing)*Math.PI/180
  const length=ds.at(-1)-trim
  // Smooth rolling approach and release, with the wheel at constant speed
  // on the curve. At all times v >= corner, so d / corner is a conservative
  // bound on the time spent reaching a conflict, even on the straights.
  const delta=1.3,mean=corner+delta*.5
  const entry=path.turnStart-1,exit=path.turnEnd+1
  const approach=entry/mean,release=(length-exit)/mean
  const exitTime=approach+(exit-entry)/corner
  const duration=exitTime+release
  const restrictions=[]
  // The GIS sweep gives all intersecting lane IDs including bus bodies.
  // Bound each segment by its midpoint and its half length, plus the
  // circumradius of the actor. This also covers intermediate orientations.
  for(const id of path.conflicts){
    const lane=schedule.legs.get(id)
    if(!lane)return
    const {route,from,to}=lane
    const {nodes,distance}=route
    const radius=Math.hypot(2.3,.93)+(lane.allowBus||route.path.bus?Math.hypot(5.25,1.225):Math.hypot(2.3,.93))+.8
    let lower=Infinity,upper=-Infinity
    for(let j=1;j<nodes.length;j++){
      const a=Math.max(from,distance[j-1]),b=Math.min(to,distance[j])
      if(b<=a)continue
      const t=((a+b)*.5-distance[j-1])/(distance[j]-distance[j-1])
      const x=mix(nodes[j-1][0],nodes[j][0],t),y=mix(nodes[j-1][1],nodes[j][1],t)
      for(let i=1;i<ds.length&&ds[i-1]<length;i++){
        const dx=x-(points[i][0]+points[i-1][0])*.5
        const dy=y-(points[i][1]+points[i-1][1])*.5
        const reach=radius+(b-a+ds[i]-ds[i-1])*.5
        if(dx*dx+dy*dy>reach*reach)continue
        // Every current vehicle can stop immediately or advance up to
        // the lane cap. New or re-entering cars all join at lane.from.
        const endTime=Math.min(ds[i],length)/corner
        lower=Math.min(lower,a-endTime*route.speed)
        upper=Math.max(upper,b)
      }
    }
    if(lower<=from)return
    if(upper>=lower)restrictions.push({lane,lower,upper})
  }
  function point(d){
    d=Math.max(0,Math.min(ds.at(-1),d))
    let i=0,j=ds.length-1
    while(j-i>1){
      const k=(i+j)>>1
      if(ds[k]<=d)i=k
      else j=k
    }
    const t=(d-ds[i])/(ds[j]-ds[i]),a=points[i],b=points[j]
    return [mix(a[0],b[0],t),mix(a[1],b[1],t),mix(a[2],b[2],t)]
  }
  function pose(elapsed){
    let d=entry+(elapsed-approach)*corner,speed=corner,braking=0
    if(elapsed<approach||elapsed>exitTime){
      const early=elapsed<approach
      const ramp=early?approach:release
      const u=(early?approach-elapsed:elapsed-exitTime)/ramp
      const travel=ramp*(corner*u+delta*u**3*(1-u*.5))
      d=early?entry-travel:exit+travel
      speed+=delta*ease(u)
      if(early)braking=2*u*(1-u)
    }
    const [x,y,z]=point(d),a=point(d-.55),b=point(d+.55)
    const lo=Math.max(0,d-1.38),hi=Math.min(ds.at(-1),d+1.38)
    const blink=d>=path.stop-20&&d<path.turnEnd&&elapsed%.86<.45
    const angle=Math.atan2(b[0]-a[0],a[1]-b[1])-initial
    return {id:path.id,x,y:z+.014,z:-y,yaw:initial+Math.atan2(Math.sin(angle),Math.cos(angle)),
      grade:(point(hi)[2]-point(lo)[2])/(hi-lo),crossfall:0,travel:d,speed,
      fade:ease(elapsed/.92)*ease((duration-elapsed)/.92),braking,
      indicator:blink?(path.turn==='left'?1:-1):0}
  }
  return {path,restrictions,duration,pose,next:0,clearSince:null}
}

export function ambientTurns(schedule){
  const plans=[]
  for(const path of data.paths){
    if(!options.has(path.id))continue
    const plan=movement(path,options.get(path.id),schedule)
    if(plan)plans.push(plan)
  }
  let current,start=0
  function advance(time){
    if(current&&time-start>=current.duration)current=null
    if(!current)for(const plan of plans){
      if(time<plan.next)continue
      const {path,restrictions,duration}=plan
      const signal=signalState(time,path.junction,path.phase)
      // A single clear sample is not a safe release. Wait for the
      // conflict area to stay open, then re-confirm the entire green.
      if(signal.light!=='green'||signal.walk!=='red'||signal.remaining<duration+.5||
         restrictions.some(({lane,lower,upper})=>lane.cars.some(c=>c.d>=lower&&c.d<=upper))){
        plan.clearSince=null
        continue
      }
      plan.clearSince??=time
      if(time-plan.clearSince<(path.turn==='left'?.75:.5))continue
      for(const candidate of plans)candidate.clearSince=null
      plan.next=time+signal.remaining
      start=time
      current=plan
      break
    }
    return current?current.pose(time-start):null
  }
  return {advance}
}
