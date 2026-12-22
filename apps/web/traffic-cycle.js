import signals from './traffic-signals.json' with {type:'json'}

// Simulation seconds. These are illustrative splits, not a controller feed.
// Each group clears before the next. All vehicles stop for the pedestrian stage.
const yellow=4, clearance=2, entry=7
const plans=new Map(signals.junctions.map(({id,phases,crossingM},i)=>{
  const green=phases===1?32:24
  const slot=green+yellow+clearance
  const walkAt=phases*slot
  const cross=crossingM?entry+Math.ceil(crossingM):0
  const fixed=cross?cross-Math.ceil(crossingM/1.3):0
  const cycle=walkAt+(cross?cross+clearance:0)
  return [id,{green,slot,walkAt,cross,fixed,cycle,offset:id==='J22'?68:(i*19)%cycle,phases}]
}))

export function signalState(time,id,phase){
  const plan=plans.get(id)
  if(!plan||phase===-2) return {light:'red',walk:'red',remaining:Infinity,nextGreen:Infinity,cycle:0,flashOn:false}
  const {green,slot,walkAt,cross,fixed,cycle,offset,phases}=plan
  const t=((time+offset)%cycle+cycle)%cycle
  const dt=t-walkAt
  const walk=dt<0||dt>=cross?'red':dt<fixed?'green':'flash'
  const flashOn=walk==='flash'&&(dt-fixed)%1<.5
  const valid=phase>=0&&phase<phases
  const u=valid?(t-phase*slot+cycle)%cycle:cycle
  const light=u<green?'green':u<green+yellow?'yellow':'red'
  const remaining=valid?(light==='green'?green:light==='yellow'?green+yellow:cycle)-u:
    walk==='green'?fixed-dt:walk==='flash'?cross-dt:dt<0?-dt:cycle-dt
  const nextGreen=valid?(light==='green'?0:cycle-u):!cross?Infinity:walk==='red'?remaining:walk==='flash'?cycle-dt:0
  return {light,remaining,nextGreen,cycle,walk,flashOn}
}
