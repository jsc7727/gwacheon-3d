import {MathUtils,Vector3} from 'three'

// A wheel or a button changes the desired scale. Ease the remaining
// logarithmic distance so trackpad deltas accumulate without losing steps.
export function smoothZoom({camera,controls,canvas,available,onZoom,prepare,preview,draw}){
  const reduced=matchMedia('(prefers-reduced-motion: reduce)')
  const before=new Vector3(),after=new Vector3(),dir=new Vector3()
  let frame=0,goal=0,previous=0,u,v,adjusting=false,previewed=false
  // Cap a single submitted frame, not the total input. A delayed frame
  // after the first GPU upload must not skip an entire city block.
  const maxLogStep=Math.log(1.24)
  function cancel(){
    if(frame)cancelAnimationFrame(frame)
    frame=previous=0
    if(previewed)draw()
    previewed=false
  }
  function step(now){
    frame=0
    if(!available())return cancel()
    const dt=previous?Math.min(45,now-previous):16
    previous=now
    const delta=Math.log(goal/camera.zoom)
    const done=reduced.matches||Math.abs(delta)<.002
    const {left,top,width,height}=canvas.getBoundingClientRect()
    const x=(u-left)/width*2-1,y=1-(v-top)/height*2
    before.set(x,y,0).unproject(camera)
    const amount=MathUtils.clamp(delta*(1-Math.exp(-dt/48)),-maxLogStep,maxLogStep)
    camera.zoom=done?goal:camera.zoom*Math.exp(amount)
    camera.updateProjectionMatrix()
    const shift=before.sub(after.set(x,y,0).unproject(camera))
    // Keep the same map point under the pointer even on a slanted view,
    // and keep the orbit pivot on its original horizontal plane.
    camera.getWorldDirection(dir)
    if(Math.abs(dir.y)>.05)shift.addScaledVector(dir,-shift.y/dir.y)
    camera.position.add(shift)
    controls.target.add(shift)
    adjusting=true
    try{controls.update()}finally{adjusting=false}
    camera.updateMatrixWorld()
    previewed=!done&&preview()
    if(!previewed)draw()
    if(delta>0)onZoom(u,v)
    if(!done&&available())frame=requestAnimationFrame(step)
    else previous=0
  }
  function zoom(factor,x=innerWidth/2,y=innerHeight/2){
    if(!available())return false
    goal=MathUtils.clamp((frame?goal:camera.zoom)*factor,controls.minZoom,controls.maxZoom)
    u=x;v=y
    prepare(factor>1,goal)
    if(!frame){
      if(reduced.matches)step(performance.now())
      else frame=requestAnimationFrame(step)
    }
    return true
  }
  canvas.addEventListener('wheel',e=>{
    if(!e.deltaY||e.defaultPrevented||!available())return
    const unit=e.deltaMode===1?16:e.deltaMode===2?100:1
    const factor=.95**(e.deltaY*.01*unit*controls.zoomSpeed*(e.ctrlKey?10:1))
    if(zoom(factor,e.clientX,e.clientY)){
      e.preventDefault()
      e.stopImmediatePropagation()
    }
  },{capture:true,passive:false})
  controls.addEventListener('start',cancel)
  window.addEventListener('resize',cancel)
  window.addEventListener('keydown',cancel,true)
  window.addEventListener('pointerdown',e=>{
    if(!e.target.closest?.('#plus,#minus'))cancel()
  },true)
  return {zoom,cancel,get adjusting(){return adjusting}}
}
