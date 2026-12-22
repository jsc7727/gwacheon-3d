// Fictional days. Named buildings use the map's exterior navigation stops.
// Only the transfer to the vehicle and unseen interiors are represented by
// hidden camera anchors. Rendered footsteps always stay on the GIS polyline.
import data from '../../../packages/gis/itinerary.json' with {type:'json'}
import {sampleBus,service as transit} from '../transit/service.js'
import {sampleReturnBus,returnService} from '../transit/return-service.js'
import {returnPlaces,returnPaths} from './return-paths.js'

const places={...data.places,...returnPlaces}
const paths={...data.paths,...returnPaths}
const tracks=new Map()
for(const [key,points] of Object.entries(paths)){
  const station=[0]
  for(let i=1;i<points.length;i++){
    const p=points[i],q=points[i-1]
    station.push(station[i-1]+Math.hypot(q[0]-p[0],q[1]-p[1]))
  }
  tracks.set(key,{points,station,length:station.at(-1)})
}
function trip({stops:[origin,target],routeNo,routeId},hour){
  return {name:routeNo+'번',routeId,from:origin.name,to:target.name,
    fromArs:origin.ars,toArs:target.ars,fromId:origin.id,toId:target.id,
    start:hour+12/60,end:hour+21/60}
}
const service=trip(transit,8),returnBus=trip(returnService,18)
const stopYaw=new Map([...transit.stops,...returnService.stops].map(({id,wait:[x,n],door:[a,b]})=>
  [id,Math.atan2(a-x,n-b)]))

function day(id,name,job,style,homeId,officeId,lunchId,depart,noon,leave,speed,bus=null){
  const home=places['B_'+homeId],office=places['B_'+officeId],lunch=places['B_'+lunchId]
  const schedule=[]
  let time=0,location=home,travel=0
  function add(end,activity,to,status,detail={}){
    if(end<=time)throw Error('Overlapping daily routine for '+id)
    schedule.push({start:time,end,activity,destination:to.name,status,origin:location,
      target:to,travel,...detail})
    location=to
    time=end
  }
  function walk(to,status,detail={}){
    const forward=tracks.get(location.id+'-'+to.id)
    const path=forward||tracks.get(to.id+'-'+location.id)
    add(time+path.length/speed/3600,'walk',to,status,{path,reverse:!forward,...detail})
    travel+=path.length
  }
  function transitLegs(ride){
    walk(places[ride.fromId],'정류장으로 이동')
    add(ride.start,'wait',location,ride.name+' 버스 대기',{ride})
    add(ride.end,'bus',places[ride.toId],ride.name+' 버스 탑승',{ride})
  }
  function cross(junction,from,to){
    walk(from,'횡단보도로 이동')
    const yaw=Math.atan2(to.x-from.x,to.z-from.z)
    add(time+20/3600,'wait',location,'보행 신호 대기',{junction,yaw})
    walk(to,'과천대로 건너는 중',{crossing:junction,yaw})
  }
  add(depart,'home',home,'집에서 휴식')
  if(bus)transitLegs(bus)
  walk(office,'출근 중')
  add(noon,'work',office,'오전 근무')
  walk(lunch,'점심 먹으러 이동')
  add(noon+.75,'lunch',lunch,'점심 식사')
  walk(office,'직장으로 복귀')
  add(leave,'work',office,'오후 근무')
  if(bus){
    cross('J07',places.J07E,places.J07W)
    transitLegs(returnBus)
    cross('J09',places.J09W,places.J09E)
  }
  walk(home,bus?'집으로 이동':'퇴근 중')
  add(24,'home',home,'집에서 휴식')
  // Preserve heading and walking weight through every street corner.
  for(let i=0;i<schedule.length;i++){
    const leg=schedule[i]
    if(leg.activity!=='walk')continue
    leg.startYaw=stopYaw.get(leg.origin.id)??schedule[i-1]?.yaw
    leg.endYaw=stopYaw.get(leg.target.id)??schedule[i+1]?.yaw
    leg.startsStill=schedule[i-1]?.activity!=='walk'
    leg.endsStill=schedule[i+1]?.activity!=='walk'
  }
  const person={id,name,job,style,home,office,lunch,demoHour:depart+2/3600,schedule,bus}
  if(bus)person.returnBus=returnBus
  return person
}
export const itineraryPeople=[
  day('minji','김민지','약사',4,12676,14091,12252,8+10/60,12,18,1.31,service),
  day('jiho','박지호','게임 개발자',0,10877,11211,11671,8.5,12.25,18.25,1.38),
  day('seoyeon','이서연','교재 편집자',1,12672,12092,11831,8.25,11.75,17.75,1.29),
  day('doyun','한도윤','물리치료사',3,11694,13591,12252,8.75,12.5,18.5,1.36)
]

function smooth(t){
  t=Math.max(0,Math.min(1,t))
  return t*t*(3-2*t)
}
function turn(angle,toward,t){
  const delta=toward-angle
  return angle+Math.atan2(Math.sin(delta),Math.cos(delta))*smooth(t)
}
function pose(track,d,out){
  const {points,station}=track
  let lo=0,hi=station.length-1
  while(lo+1<hi){
    const m=(lo+hi)>>1
    if(station[m]<d)lo=m
    else hi=m
  }
  const p=points[lo],q=points[hi],t=(d-station[lo])/(station[hi]-station[lo])
  out.x=p[0]+(q[0]-p[0])*t
  out.y=p[2]+(q[2]-p[2])*t
  out.z=-p[1]-(q[1]-p[1])*t
}
const before={},after={}
function onFoot(leg,progress,out){
  const {path,reverse}=leg
  const d=(reverse?1-progress:progress)*path.length
  pose(path,d,out)
  // Anticipate turns with the heading only. Rounding the position itself
  // could cut across a forbidden corner.
  pose(path,Math.max(0,d-.63),before)
  pose(path,Math.min(path.length,d+.63),after)
  const sign=reverse?-1:1
  out.yaw=Math.atan2(sign*(after.x-before.x),sign*(after.z-before.z))
  out.travel+=progress*path.length
  out.phase=out.travel*Math.PI/.63
  const walked=progress*path.length,remaining=path.length-walked
  out.fade=Math.min(leg.origin.id.startsWith('B_')?smooth(walked/1.4):1,
    leg.target.id.startsWith('B_')?smooth(remaining/1.4):1)
  out.walkWeight=Math.min(out.fade,leg.startsStill?smooth(walked/.7):1,leg.endsStill?smooth(remaining/.7):1)
  if(leg.startYaw!=null)out.yaw=turn(leg.startYaw,out.yaw,walked/1.1)
  if(leg.endYaw!=null)out.yaw=turn(out.yaw,leg.endYaw,1-remaining/1.1)
}
function ride(hour,leg,out){
  const bus=leg.ride===returnBus?sampleReturnBus(hour):sampleBus(hour)
  if(!bus)throw Error('Missing 6 bus service for '+hour)
  const elapsed=(hour-leg.start)*3600,remaining=(leg.end-hour)*3600
  // The 1 m grid does not verify the gap between the kerb and door.
  // During that transfer only the hidden focus point moves across it.
  const weight=Math.min(smooth((elapsed-14)/24),smooth((remaining-14)/24))
  const stop=elapsed<remaining?leg.origin:leg.target
  out.x=stop.x+(bus.x-stop.x)*weight
  out.y=stop.y+(bus.y-stop.y)*weight
  out.z=stop.z+(bus.z-stop.z)*weight
  out.yaw=turn(stopYaw.get(stop.id),bus.yaw,weight)
  out.fade=1-smooth(Math.min(elapsed,remaining)/14)
  out.status=elapsed<60?'6번 버스 승차':remaining<60?'6번 버스 하차':'6번 버스로 이동'
}

// A seek evaluates the same position as continuous playback, even backwards.
// Hours are local decimal hours. travel is cumulative walking metres.
export function sampleItinerary(person,hour,out={}){
  if(!Number.isFinite(hour))throw new RangeError('Invalid itinerary hour')
  hour%=24
  if(hour<0)hour+=24
  const leg=person.schedule.find(item=>hour<item.end)??person.schedule.at(-1)
  const {activity,destination,status,origin,travel}=leg
  const progress=(hour-leg.start)/(leg.end-leg.start)
  const junction=leg.junction??leg.crossing??null
  // These signal windows belong to the protected replay, independently
  // of the traffic controller. The last seven seconds flash.
  const crossingRemaining=junction?Math.max(1,Math.ceil((leg.end-hour)*3600-1e-8)):0
  const crossingLight=!junction?null:leg.junction?'red':crossingRemaining>7?'green':'flash'
  Object.assign(out,{activity,destination,status,travel,progress,x:origin.x,y:origin.y,z:origin.z,
    protectedCrossing:!!junction,junction,crossingRemaining,crossingLight,ride:leg.ride??null,
    yaw:0,phase:travel*Math.PI/.63,walkWeight:0,fade:0})
  if(activity==='walk')onFoot(leg,progress,out)
  if(activity==='wait'){
    out.fade=1
    out.yaw=leg.yaw??stopYaw.get(origin.id)
  }
  if(activity==='bus')ride(hour,leg,out)
  out.visible=out.fade>0
  return out
}
