import data from './paths.json' with {type:'json'}

// A single protected movement on a separate illustration clock. These
// durations and speeds are display choices, never observations or advice.
const labels={
  approach:'교차로 접근',wait:'적신호 대기',clearance:'전 방향 정지',
  start:'출발',turn:'회전 중',exit:'교차로 진출',reset:'다시 준비 중'
}
const halfLength=2.30,clearance=2,hold=1.8,reaction=.36
const ease=u=>u<=0?0:u>=1?1:u*u*(3-2*u)
const wrap=a=>Math.atan2(Math.sin(a),Math.cos(a))

// Linear stationing preserves every inspected XY segment, including a short
// segment at a tangent. Only the heading and front lamp grade use secants.
function centreline(path){
  const points=path.points
  const stations=new Float64Array(points.length)
  for(let j=1;j<points.length;j++){
    const a=points[j-1],b=points[j]
    const step=Math.hypot(b[0]-a[0],b[1]-a[1])
    if(!(step>0))throw Error('Zero-length turn segment '+path.id)
    stations[j]=stations[j-1]+step
  }
  const length=stations.at(-1)
  function point(s){
    s=Math.min(length,Math.max(0,s))
    let i=0,j=stations.length-1
    while(j-i>1){
      const k=(i+j)>>1
      if(stations[k]<=s)i=k
      else j=k
    }
    const u=(s-stations[i])/(stations[j]-stations[i]),a=points[i],b=points[j]
    return [a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u,a[2]+(b[2]-a[2])*u]
  }
  const initial=(180-path.entryBearing)*Math.PI/180
  function yaw(s){
    const a=point(s-.55),b=point(s+.55)
    const angle=Math.atan2(b[0]-a[0],a[1]-b[1])
    return initial+wrap(angle-initial)
  }
  function location(s){
    const [x,n,y]=point(s),a=point(s-1.38),b=point(s+1.38)
    return {x,y:y+.014,z:-n,yaw:yaw(s),
      grade:(b[2]-a[2])/(Math.min(length,s+1.38)-Math.max(0,s-1.38)),crossfall:0}
  }
  // Bound the corner speed using the tightest turn over one wheelbase.
  let curvature=0
  for(let s=path.turnStart;s<=path.turnEnd;s+=.35){
    curvature=Math.max(curvature,Math.abs(wrap(yaw(s+1.38)-yaw(s-1.38)))/2.76)
  }
  return {length,location,curvature}
}

// Cubic speed, integrated analytically. Distance and speed are continuous at
// every join and the accelerations reach zero at rest, on entry and on exit.
function movement(path){
  const {length,location,curvature}=centreline(path)
  const {stop,turnStart,turnEnd,turn,id}=path
  if(!(stop>0&&stop<turnStart&&turnStart<turnEnd&&turnEnd+halfLength<length))
    throw Error('Invalid turn stations '+id)
  const direction=turn==='left'?1:-1
  const accelerate=2.1,brake=2.85
  const cruise=Math.min(8.3,Math.sqrt(stop*.90*brake/.75))
  const corner=Math.min(direction===1?5.3:4.3,Math.sqrt(2.15/curvature),
    Math.sqrt((turnEnd-stop)*accelerate/.75),cruise*.84)
  const timeline=[]
  let time=0,s=0,speed=cruise
  function append(duration,endSpeed){
    if(duration<=1e-9)return
    const d=s+.5*(speed+endSpeed)*duration
    timeline.push({time,duration,s,d,speed,delta:endSpeed-speed})
    time+=duration
    s=d
    speed=endSpeed
  }
  function coast(to){append((to-s)/speed,speed)}
  function ramp(to,rate){append(1.5*Math.abs(to-speed)/rate,to)}
  coast(stop-.75*cruise*cruise/brake)
  ramp(0,brake)
  // Pin the body centre to the precomputed stop, not the painted line.
  s=stop
  const arrivalAt=time,greenAt=time+hold+clearance,launchAt=greenAt+reaction
  append(launchAt-time,0)
  // If there is enough straight road after the stop, ease off before
  // steering. Short approaches accelerate directly to the lower corner speed.
  const peak=Math.min(cruise,Math.sqrt(((turnStart-stop)/.75+corner**2/brake)/(1/accelerate+1/brake)))
  if(peak>corner+.3){
    ramp(peak,accelerate)
    coast(turnStart-.75*(peak*peak-corner*corner)/brake)
    ramp(corner,brake)
  }else ramp(corner,accelerate)
  coast(turnEnd)
  const exitAt=time
  ramp(Math.min(8.3,Math.sqrt(corner**2+(length-turnEnd)*.8*accelerate/.75)),accelerate)
  coast(length)
  const resetAt=time
  function travelAt(t){
    if(t>=resetAt)return {travel:length,speed:0,braking:0}
    const segment=timeline.find(p=>t<p.time+p.duration)
    const u=(t-segment.time)/segment.duration
    const travel=segment.s+segment.duration*u*(segment.speed+segment.delta*u*u*(1-.5*u))
    const speed=segment.speed+segment.delta*ease(u)
    const braking=t>=arrivalAt&&t<launchAt?1:segment.delta<0?ease(u*7):0
    return {travel,speed,braking}
  }
  function atDistance(d){
    let start=launchAt,end=resetAt
    for(let i=0;i<32;i++){
      const t=(start+end)/2
      if(travelAt(t).travel<d)start=t
      else end=t
    }
    return end
  }
  const turnAt=atDistance(turnStart)
  // Hold the selected green until even the rear of the model clears.
  const yellowAt=atDistance(turnEnd+halfLength+.35)
  const redAt=yellowAt+2
  const cycle=Math.ceil(10*Math.max(redAt+.6,resetAt+.65))/10
  const {points,...summary}=path
  const meta=Object.freeze({...summary,lengthM:length,
    label:path.from+' → '+path.to+' · '+(direction===1?'좌회전':'우회전'),
    arrivalAt,greenAt,launchAt,turnAt,exitAt,yellowAt,redAt,resetAt,cycle})
  function sample(seconds){
    const t=seconds-Math.floor(seconds/cycle)*cycle
    const {travel,speed,braking}=travelAt(t)
    const stage=t<arrivalAt?'approach':t<greenAt-clearance?'wait':t<greenAt?'clearance':
      t<turnAt?'start':t<exitAt?'turn':t<resetAt?'exit':'reset'
    const light=t<greenAt?'red':t<yellowAt?'green':t<redAt?'yellow':'red'
    const remaining=(t<greenAt?greenAt:t<yellowAt?yellowAt:t<redAt?redAt:cycle+greenAt)-t
    const fade=ease(t/.68)*ease((resetAt-t)/Math.min(.75,(resetAt-exitAt)*.65))
    const indicator=t<exitAt&&travel>=stop-21&&t%.86<.45?direction:0
    return {...meta,...location(travel),travel,speed,braking,indicator,fade,
      stage,stageLabel:labels[stage],light,walk:'red',remaining,allRed:light==='red',time:t}
  }
  return {meta,sample}
}

const turns=new Map()
for(const path of data.paths){
  if(path.reviewOnly)continue
  if(turns.has(path.id)||!['left','right'].includes(path.turn))throw Error('Invalid turn '+path.id)
  turns.set(path.id,movement(path))
}
export const turnOptions=Object.freeze([...turns.values()].map(t=>t.meta))
export function sampleTurn(id,seconds){
  if(!Number.isFinite(seconds))throw TypeError('Expected finite turn time in seconds')
  const plan=turns.get(id)
  if(!plan)throw RangeError('Unknown observation route '+id)
  return plan.sample(seconds)
}
