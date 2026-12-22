// Dedicated evening scene only. It shares road space with R199-58 and
// cannot be overlaid on ordinary live traffic. Hours are illustrative.
// See packages/gis/transit-return-review.json for the actual GBIS IDs,
// the offsets to the two safe waiting cells and the J07 clearance check.
import data from './return-service.json' with {type:'json'}
import {signalState} from '../traffic-cycle.js'

export const returnService=data
const {points,stops,signal}=data
const chain=[0]
const delta=[],heading=[],slope=[]
for(let i=1;i<points.length;i++){
  const a=points[i-1],b=points[i]
  const length=Math.hypot(b[0]-a[0],b[1]-a[1])
  chain.push(chain[i-1]+length)
  delta.push(length)
  heading.push(Math.atan2(b[0]-a[0],a[1]-b[1]))
  slope.push((b[2]-a[2])/length)
}

// Only interpolate the angle. Do not round the path across the kerb or
// overshoot its checked endpoints. Adjacent turns are under two degrees.
function locate(d){
  let i=0,j=points.length-1
  while(j-i>1){
    const mid=(i+j)>>1
    if(chain[mid]<=d)i=mid
    else j=mid
  }
  const a=points[i],b=points[j],u=(d-chain[i])/delta[i]
  const neighbour=u<.5?i-1:j
  let yaw=heading[i],grade=slope[i]
  if(neighbour>=0&&neighbour<delta.length){
    const blend=Math.abs(.5-u),angle=heading[neighbour]-yaw
    yaw+=Math.atan2(Math.sin(angle),Math.cos(angle))*blend
    grade+=(slope[neighbour]-grade)*blend
  }
  return {x:a[0]+(b[0]-a[0])*u,y:a[2]+(b[2]-a[2])*u+.014,z:-(a[1]+(b[1]-a[1])*u),yaw,grade}
}

// The signal controller is already green when the boarding interval
// finishes. Advance the same local clock for the playback view and vehicle.
const startClock=signalState(0,signal.junction,signal.phase).nextGreen+2
const duration=84
export function sampleReturnBus(hour){
  if(!Number.isFinite(hour))return null
  const time=Math.round((hour*60-(18*60+13))*12*1e6)/1e6
  if(time< -12||time>duration+12)return null
  const t=Math.max(0,Math.min(1,time/duration))
  const travel=chain.at(-1)*(t*t*(3-2*t))
  const speed=chain.at(-1)*6*t*(1-t)/duration
  const phase=t===0?'boarding':t===1?'alighting':'ride'
  const pose=locate(travel)
  const {x,y,z,yaw,grade}=pose
  const sin=Math.sin(yaw),cos=Math.cos(yaw)
  const door=t===0?stops[0].door:t===1?stops[1].door:
    [x+3.8*sin-1.22*cos,-z-3.8*cos-1.22*sin,y-.014+3.8*grade]
  return {...pose,id:data.id,busId:data.id,routeNo:data.routeNo,from:stops[0].id,to:stops[1].id,
    door,travel,speed,phase,braking:t>=.75||t===0?1:0,signalTime:time+startClock,
    stopped:speed===0,wait:phase!=='ride'?'busStop':null}
}
