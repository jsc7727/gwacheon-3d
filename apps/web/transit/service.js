// A seekable morning illustration. GBIS supplies the ordered stop IDs, not
// a timetable, a driven trace or measured traffic signal timings.
import data from './service.json' with {type:'json'}
export const service=data
const {points,stops,signal}=data
const chain=[0]
for(let i=1;i<points.length;i++){
  const a=points[i-1],b=points[i]
  chain.push(chain[i-1]+Math.hypot(b[0]-a[0],b[1]-a[1]))
}
const clamp=t=>Math.max(0,Math.min(1,t))
function interpolate(d){
  let lo=0,hi=points.length-1
  while(hi-lo>1){
    const i=(lo+hi)>>1
    if(chain[i]<=d)lo=i
    else hi=i
  }
  const a=points[lo],b=points[hi],length=chain[hi]-chain[lo]
  const f=clamp((d-chain[lo])/length)
  return {x:a[0]+f*(b[0]-a[0]),y:a[2]+f*(b[2]-a[2])+.014,z:-a[1]-f*(b[1]-a[1]),
    yaw:Math.atan2(b[0]-a[0],a[1]-b[1]),grade:(b[2]-a[2])/length}
}

export function sampleBus(hour){
  if(!Number.isFinite(hour))return null
  const time=Math.round((hour*60-493)*12*1e6)/1e6
  if(time< -12||time>96)return null
  const early=time<62,seconds=early?55:22
  const t=clamp((early?time:time-62)/seconds)
  const a=early?0:signal.at,b=early?signal.at:chain.at(-1)
  const travel=a+(b-a)*t*t*(3-2*t)
  const speed=(b-a)*6*t*(1-t)/seconds
  const frame=interpolate(travel)
  const phase=time<=0?'boarding':time>=84?'alighting':'ride'
  const door=phase==='boarding'?stops[0].door:phase==='alighting'?stops[1].door:
    [frame.x+3.8*Math.sin(frame.yaw)-1.22*Math.cos(frame.yaw),
     -frame.z-3.8*Math.cos(frame.yaw)-1.22*Math.sin(frame.yaw),frame.y-.014+3.8*frame.grade]
  return {...frame,id:data.id,busId:data.id,routeNo:data.routeNo,from:stops[0].id,to:stops[1].id,
    door,travel,speed,phase,braking:t>=.75||t===0?1:0,signalTime:time+70,
    stopped:speed===0,wait:time>=55&&time<62?'signal':phase!=='ride'?'busStop':null}
}
