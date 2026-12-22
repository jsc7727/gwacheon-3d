import {MathUtils, Spherical, Vector3} from 'three'

const moving=new Set(['KeyW','KeyA','KeyS','KeyD','ArrowUp','ArrowDown','ArrowLeft','ArrowRight',
  'KeyQ','KeyE','KeyR','KeyF','Equal','NumpadAdd','Minus','NumpadSubtract','KeyZ','KeyX'])
const commands=new Set(['Home','Digit0','Numpad0','KeyH','Slash','KeyM'])
const clamp=MathUtils.clamp

// Camera coordinates use -Z for north. Pan in the horizontal projection
// of the screen axes, independent of pitch, including the top-down view.
export function moveView(camera,controls,keys,seconds,fast,plan,anchor=null){
  const held=(...names)=>Number(names.some(k=>keys.has(k)))
  const right=held('KeyD','ArrowRight')-held('KeyA','ArrowLeft')
  const forward=held('KeyW','ArrowUp')-held('KeyS','ArrowDown')
  const yaw=held('KeyQ')-held('KeyE')
  const tilt=held('KeyF')-held('KeyR')
  const zoom=held('Equal','NumpadAdd','KeyZ')-held('Minus','NumpadSubtract','KeyX')
  const dt=Math.min(seconds,.085)*(fast?2.2:1)
  const offset=new Vector3().subVectors(camera.position,controls.target)
  const orbit=new Spherical().setFromVector3(offset)
  const before=camera.zoom
  camera.zoom=clamp(before*Math.exp(zoom*dt*1.64),controls.minZoom,controls.maxZoom)
  if(before!==camera.zoom)camera.updateProjectionMatrix()
  orbit.theta+=yaw*dt*1.53
  if(!plan&&tilt)orbit.phi=clamp(orbit.phi+tilt*dt*1.08,.012,controls.maxPolarAngle)
  const side=new Vector3(Math.cos(orbit.theta),0,-Math.sin(orbit.theta))
  const ahead=new Vector3(side.z,0,-side.x)
  if(anchor&&(zoom||yaw||tilt)){
    // The model inspector offsets its target to clear the information
    // sheet. Orbit about the building and retain its on-screen position.
    const local=controls.target.clone().sub(anchor).applyQuaternion(camera.quaternion.clone().invert())
    const vertical=ahead.clone().multiplyScalar(Math.cos(orbit.phi)).setY(Math.sin(orbit.phi))
    const back=new Vector3().setFromSpherical(orbit).normalize()
    controls.target.copy(anchor)
      .addScaledVector(side,local.x*before/camera.zoom)
      .addScaledVector(vertical,local.y*before/camera.zoom)
      .addScaledVector(back,local.z)
  }
  if(right||forward){
    const amount=dt*.45*(camera.top-camera.bottom)/(camera.zoom*Math.hypot(right,forward))
    controls.target.addScaledVector(side,amount*right).addScaledVector(ahead,amount*forward)
    if(!anchor){
      controls.target.x=clamp(controls.target.x,-870,870)
      controls.target.z=clamp(controls.target.z,-770,820)
    }
  }
  camera.position.copy(controls.target).add(offset.setFromSpherical(orbit))
  controls.update()
}

export function installMapKeys({camera,controls,enabled,isPlan,anchor,restore,topDown,help,escape,redraw,keyState,zoomed,helpAvailable=enabled}){
  const keys=new Set()
  let fast=false,frame=0,previous=0
  function stop(){
    for(const code of keys)keyState?.(code,false)
    keys.clear()
    fast=false
    cancelAnimationFrame(frame)
    frame=0
    previous=0
  }
  function move(seconds){
    const before=camera.zoom
    moveView(camera,controls,keys,seconds,fast,isPlan(),anchor())
    const atLimit=camera.zoom===controls.maxZoom&&
      (keys.has('KeyZ')||keys.has('Equal')||keys.has('NumpadAdd'))&&!keys.has('KeyX')&&!keys.has('Minus')&&!keys.has('NumpadSubtract')
    if(camera.zoom>before||atLimit)zoomed?.()
    redraw()
  }
  function tick(time){
    frame=0
    if(!enabled()||!keys.size)return stop()
    move(Math.max(0,time-previous)/1000)
    previous=time
    frame=requestAnimationFrame(tick)
  }
  function editable(el){
    return el?.isContentEditable||el?.matches?.('input,textarea,select,[role=textbox]')
  }
  window.addEventListener('keydown',e=>{
    if(e.defaultPrevented||e.isComposing)return
    if(e.ctrlKey||e.metaKey||e.altKey){stop();return}
    const code=e.code
    const guide=code==='KeyH'||code==='Slash'
    if(!(guide||code==='Escape'?helpAvailable():enabled()))return
    if(code==='Escape'){if(!e.repeat)escape();return}
    if(editable(e.target))return
    fast=e.shiftKey
    if(commands.has(code)){
      e.preventDefault()
      if(e.repeat)return
      stop()
      if(guide)help()
      else if(code==='KeyM')topDown()
      else restore()
      return
    }
    if(!moving.has(code))return
    e.preventDefault()
    if(e.repeat||keys.has(code))return
    keys.add(code)
    keyState?.(code,true)
    if(!frame){
      previous=performance.now()
      // A short tap can finish before the first animation frame.
      move(1/30)
      frame=requestAnimationFrame(tick)
    }
  })
  window.addEventListener('keyup',e=>{
    if(keys.delete(e.code))keyState?.(e.code,false)
    fast=e.shiftKey
    if(!keys.size)stop()
  })
  window.addEventListener('blur',stop)
  window.addEventListener('pagehide',stop)
  document.addEventListener('visibilitychange',stop)
  document.addEventListener('focusin',e=>{if(editable(e.target))stop()})
  return stop
}
