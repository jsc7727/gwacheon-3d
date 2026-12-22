// Shared EPSG:5186 local metres. X east, Y north, heading clockwise from north.
import RAPIER from '@dimforge/rapier2d-compat'
import {columns,columnRadius} from './bridge-columns.js'

const clamp=(v,a,b)=>Math.min(b,Math.max(a,v))
let initialized

export function terrainHeight(map,x,y) {
  const u=clamp((x-map.origin[0])/map.step,0,map.zMM[0].length-1.000001)
  const v=clamp((y-map.origin[1])/map.step,0,map.zMM.length-1.000001)
  const i=Math.floor(u),j=Math.floor(v),a=u-i,b=v-j
  // Same southwest–northeast diagonal as the road and terrain triangles.
  return ((1-Math.max(a,b))*map.zMM[j][i]+Math.min(a,b)*map.zMM[j+1][i+1]+
    Math.max(a-b,0)*map.zMM[j][i+1]+Math.max(b-a,0)*map.zMM[j+1][i])*.001
}

export async function simulation(map,surface=(x,y)=>terrainHeight(map,x,y)) {
  // Share one initialization. A failed asset fetch must not poison the
  // next attempt to enter walking mode in the same page.
  await (initialized??=RAPIER.init().catch(error=>{
    initialized=undefined
    throw error
  }))
  const world=new RAPIER.World({x:0,y:0})
  for(const coords of map.walls){
    world.createCollider(RAPIER.ColliderDesc.polyline(new Float32Array(coords)))
  }
  for(const [x,y,r] of map.poles){
    world.createCollider(RAPIER.ColliderDesc.ball(r+.08).setTranslation(x,y))
  }
  const body=world.createRigidBody(RAPIER.RigidBodyDesc.kinematicPositionBased())
  const playerRadius=.33,offset=.025
  const player=world.createCollider(RAPIER.ColliderDesc.ball(playerRadius),body)
  const controller=world.createCharacterController(offset)
  controller.setSlideEnabled(true)
  const state={x:0,y:0,heading:0,facing:0,tilt:.02,distance:0,speed:0}
  // A bridge is loaded asynchronously, separately from the shared walking
  // grid. Keep the same 8 cm margin as other ground-level round fixtures.
  const radius=columnRadius+.08
  const clear=radius+playerRadius+offset+.001
  let supports,shown=false,deferred=null
  function showBridge(on){
    if(on===shown)return
    shown=on
    supports??=columns.map(([x,y])=>({x,y,
      collider:world.createCollider(RAPIER.ColliderDesc.ball(radius).setTranslation(x,y))}))
    deferred=null
    for(const p of supports){
      // The 24 footprints are disjoint. A delayed load can intersect at
      // most one player position. Allow exit without pushing or trapping.
      if(on&&Math.hypot(state.x-p.x,state.y-p.y)<clear)deferred=p
      p.collider.setEnabled(on&&p!==deferred)
    }
    world.step()
  }
  function finishExit(){
    if(deferred&&Math.hypot(state.x-deferred.x,state.y-deferred.y)>=clear){
      deferred.collider.setEnabled(true)
      deferred=null
    }
  }
  function place([x,y,degrees]){
    Object.assign(state,{x,y,heading:degrees*Math.PI/180,facing:degrees*Math.PI/180,tilt:.05,speed:0,distance:0,z:surface(x,y),rise:0,recoil:0,grounded:true,vy:0})
    body.setTranslation({x,y},true)
    body.setNextKinematicTranslation({x,y})
    finishExit()
    world.step()
  }
  function jump(){
    if(!state.grounded)return false
    state.vy=4.8
    state.grounded=false
    state.recoil=0
    return true
  }
  function move(dt,forward,side,running){
    const len=Math.max(1,Math.hypot(forward,side))
    const rate=(running?4.65:1.83)/len
    const h=state.heading
    const dx=rate*(forward*Math.sin(h)+side*Math.cos(h))
    const dy=rate*(forward*Math.cos(h)-side*Math.sin(h))
    const oldX=state.x,oldY=state.y
    if(dx||dy){
      // Bounded steps keep fast movement reliable across frame stalls.
      for(let left=dt;left>1e-6;left-=1/45){
        const step=Math.min(left,1/45)
        controller.computeColliderMovement(player,{x:dx*step,y:dy*step})
        const delta=controller.computedMovement()
        if(deferred){
          const x=state.x-deferred.x,y=state.y-deferred.y
          if(x*delta.x+y*delta.y<0)break
        }
        const [xmin,ymin,xmax,ymax]=map.bounds
        state.x=clamp(state.x+delta.x,xmin+.4,xmax-.4)
        state.y=clamp(state.y+delta.y,ymin+.4,ymax-.4)
        body.setNextKinematicTranslation({x:state.x,y:state.y})
        finishExit()
        world.step()
      }
      const turn=Math.atan2(dx,dy)-state.facing
      state.facing+=Math.atan2(Math.sin(turn),Math.cos(turn))*(1-Math.exp(-14*dt))
    }
    const distance=Math.hypot(state.x-oldX,state.y-oldY)
    const floor=surface(state.x,state.y)
    state.recoil=Math.max(0,state.recoil-dt*6)
    if(!state.grounded){
      state.z+=state.vy*dt-4.905*dt*dt
      state.vy-=9.81*dt
      if(state.z<=floor && state.vy<0){
        state.grounded=true
        state.recoil=1
        state.vy=0
      }
    }
    if(state.grounded)state.z=floor
    state.rise=Math.max(0,state.z-floor)
    state.distance+=distance
    state.speed+=((distance/Math.max(.001,dt))-state.speed)*(1-Math.exp(-18*dt))
  }
  function cameraDistance(max){
    const hit=world.castRay(new RAPIER.Ray({x:state.x,y:state.y},
      {x:-Math.sin(state.heading),y:-Math.cos(state.heading)}),max,true,undefined,undefined,player)
    return hit?Math.max(0,hit.timeOfImpact-.28):max
  }
  return {state,place,move,jump,cameraDistance,showBridge,free:()=>world.free()}
}
