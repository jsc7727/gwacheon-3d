import {service,sampleBus} from './service.js'
import {queueVisitors} from './queue.js'
import {signalState} from '../traffic-cycle.js'

// Begin on the same J07 phase as the lane controller. Spacing is two
// complete simulated cycles; the real headway isn't known. Only retire the
// trip at a stop. A clock jump must not remove a passenger bus mid-lane.
export function localService(){
  const cycle=signalState(0,service.signal.junction,0).cycle
  const span=cycle*2
  let last=-1,depart=false
  return function sample(time,hour){
    const trip=Math.floor((time+cycle-34)/span)
    const seconds=time+cycle-trip*span
    if(last!==trip){
      last=trip
      depart=hour>=5&&hour<23
    }
    if(!depart||seconds>178)return null
    const h=(493+(seconds-70)/12)/60
    const state=sampleBus(h)
    if(state){
      state.trip=trip
      state.fade=Math.max(0,Math.min(1,seconds-58,166-seconds))
    }
    return {bus:state,queue:queueVisitors(h)}
  }
}
export function serviceInfo(state,playing){
  if(!state||!state.fade)return null
  const [origin,destination]=service.stops
  return {...state,road:service.routeNo+'번 · 과천대로',origin:origin.name,destination:destination.name,
    direction:origin.name+' → '+destination.name,remaining:Math.max(0,destination.at-state.travel),
    speed:playing?state.speed:0,stopped:state.speed<.1,waitReason:state.wait,transfer:false,paired:false,
    cameraX:state.x,cameraY:state.y,cameraZ:state.z,cameraYaw:state.yaw,
    stopId:state.phase==='boarding'?origin.id:state.phase==='alighting'?destination.id:null}
}
