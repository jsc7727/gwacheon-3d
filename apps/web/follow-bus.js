import {MathUtils,Spherical,Vector3,Raycaster} from 'three'
import {BusFront,createElement} from 'lucide'
import './follow-bus.css'

const waits={busStop:'정류장 정차',terminal:'종점 대기',signal:'신호 대기',queue:'앞차 대기'}

const doorLabels={opening:'문 열림',exchange:'승하차 중',closing:'출발 준비'}

function makePanel(){
  const panel=document.createElement('section')
  panel.id='busTracker'
  panel.className='card'
  panel.hidden=true
  panel.setAttribute('aria-label','버스 따라가기')
  panel.innerHTML=`
    <div class="followHead"><strong>모의 운행</strong><span role="status"></span></div>
    <h2></h2><p class="followLeg"></p>
    <div class="followData"><span><b></b> km/h</span><span>남은 거리 <b></b> m</span></div>
    <div class="followActions"><button type="button">다른 버스</button>
      <button type="button" title="따라가기 종료 (Esc)">추적 종료</button></div>`
  const icon=createElement(BusFront)
  icon.setAttribute('aria-hidden','true')
  panel.querySelector('strong').prepend(icon)
  document.body.append(panel)
  const [next,end]=panel.querySelectorAll('button')
  const road=panel.querySelector('h2'),leg=panel.querySelector('p')
  const status=panel.querySelector('[role=status]')
  const [speed,left]=panel.querySelectorAll('b')
  function text(target,value){
    if(target.textContent!==value)target.textContent=value
  }
  function display(bus,playing){
    text(road,bus.road)
    text(leg,bus.direction)
    text(speed,String(playing?Math.round(bus.speed*3.6):0))
    text(left,Math.ceil(bus.remaining).toLocaleString('ko-KR'))
    const service=doorLabels[bus.stopStage]
    text(status,!playing?'일시정지':bus.transfer?'회차 중':service?service+' · '+Math.max(1,Math.ceil(bus.dwellRemaining))+'초':waits[bus.waitReason]||
      (bus.stopped?'정차 중':'운행 중'))
  }
  return {panel,next,end,display}
}

export function busTracker({camera,canvas,controls,motion,draw,canFollow,prepare,notify,objects}){
  const engine=typeof motion==='function'?motion:()=>motion
  const hud=makePanel()
  const button=document.getElementById('busFollow')
  const reduced=matchMedia('(prefers-reduced-motion: reduce)')
  const point=new Vector3(),offset=new Vector3(),orbit=new Spherical()
  let id=null,settings,transition,pose,frame=0,hoverFrame=0

  const buildings=objects?[...objects.values()].filter(obj=>obj.userData.kind==='Building'):[]
  const sight=new Raycaster(),test=new Vector3(),last=new Vector3()
  const direction=new Vector3(),safeOrbit=new Spherical()
  let autoAngle=false,avoid=false,basePhi=.34,lastAt=0
  function avoidRoof(destination){
    if(!autoAngle||!buildings.length)return
    const now=performance.now()
    safeOrbit.setFromVector3(offset)
    if(last.distanceToSquared(destination)>1.5){
      last.copy(destination)
      const phi=safeOrbit.phi
      safeOrbit.phi=basePhi
      direction.setFromSpherical(safeOrbit).normalize()
      safeOrbit.phi=phi
      sight.near=.05
      sight.far=180
      avoid=[0,4,-4].some(d=>{
        test.copy(destination)
        test.x+=d*Math.sin(pose.cameraYaw)
        test.z+=d*Math.cos(pose.cameraYaw)
        sight.set(test,direction)
        return sight.intersectObjects(buildings,false).length>0
      })
    }
    const dt=Math.min(.15,(now-lastAt)/1000)
    lastAt=now
    safeOrbit.phi=avoid?Math.min(basePhi,.045):MathUtils.damp(safeOrbit.phi,basePhi,3,dt)
    offset.setFromSpherical(safeOrbit)
  }
  function center(state){
    return point.set(state.cameraX,state.cameraY+state.height*.52,state.cameraZ)
  }
  function position(){
    if(!pose)return
    const destination=center(pose)
    offset.subVectors(camera.position,controls.target)
    if(transition){
      const from=transition
      const t=reduced.matches?1:MathUtils.smoothstep((performance.now()-from.start)/700,0,1)
      destination.lerpVectors(from.target,destination,t)
      const w=camera.right-camera.left
      // Pull back a little when switching across town. Keep the user's
      // azimuth, and climb to clear roofs on a shallow incoming view.
      const width=from.width*((innerWidth<650?50:69)/from.width)**t+from.travel*4*t*(1-t)
      camera.zoom=MathUtils.clamp(w/width,controls.minZoom,controls.maxZoom)
      camera.updateProjectionMatrix()
      orbit.copy(from.orbit)
      orbit.phi=MathUtils.lerp(from.orbit.phi,basePhi,t)
      offset.setFromSpherical(orbit)
      if(t===1)transition=null
    }else if(controls.target.distanceToSquared(destination)<1e-9)return
    if(!transition)avoidRoof(destination)
    controls.target.copy(destination)
    camera.position.copy(destination).add(offset)
    controls.update()
    draw()
  }
  function tween(){
    frame=0
    if(!transition)return
    position()
    if(transition)frame=requestAnimationFrame(tween)
  }
  function cancelTween(){
    cancelAnimationFrame(frame)
    frame=0
    transition=null
  }
  // Take over the zoom and orbit immediately if the user intervenes.
  controls.addEventListener('start',()=>{
    autoAngle=false
    if(transition){cancelTween();position()}
  })

  function stop(){
    if(id===null)return
    id=null
    pose=null
    cancelTween()
    engine()?.follow(null)
    Object.assign(controls,settings)
    hud.panel.hidden=true
    button?.setAttribute('aria-pressed','false')
    draw()
  }

  function update(state){
    if(id===null)return
    if(!state||!canFollow()){
      const ended=!state&&pose&&!pose.paired&&pose.remaining<1
      stop()
      if(ended)notify('버스가 모의 운행 구간의 끝에 도착했습니다.')
      return
    }
    if(state.id!==id)return
    pose=state
    hud.display(state,engine().playing)
    // The engine owns the simulation clock. Only the brief camera tween
    // has its own RAF, so it can also finish when the simulation is paused.
    if(!transition)position()
  }

  function start(key){
    const m=engine(),state=m?.bus(key)
    if(!canFollow()||!state)return false
    if(id===key)return true
    stop()
    prepare()
    id=key
    settings={enablePan:controls.enablePan,zoomToCursor:controls.zoomToCursor}
    controls.enablePan=false
    controls.zoomToCursor=false
    const target=controls.target.clone()
    const width=(camera.right-camera.left)/camera.zoom
    transition={target,width,start:performance.now(),
      orbit:new Spherical().setFromVector3(offset.subVectors(camera.position,target)),
      travel:Math.max(0,target.distanceTo(center(state))-.5*width)*.58}
    basePhi=Math.min(transition.orbit.phi,.30)
    autoAngle=true
    lastAt=performance.now()
    last.set(Infinity,0,0)
    if(!m.follow(key,update)||id===null){
      stop()
      return false
    }
    hud.panel.hidden=false
    button?.setAttribute('aria-pressed','true')
    tween()
    return true
  }

  function nearest(){
    if(!canFollow())return false
    const candidates=engine()?.buses().filter(bus=>bus.fade>=.06&&!bus.transfer)??[]
    const score=bus=>center(bus).distanceToSquared(controls.target)
    const available=candidates.filter(bus=>bus.id!==id)
    if(!available.length){
      notify(id===null?'따라갈 버스가 없습니다. 차량과 도로 레이어를 확인해 주세요.':'지금은 다른 버스가 없습니다.')
      return false
    }
    const visible=available.filter(bus=>bus.onScreen)
    const best=(visible.length?visible:available).reduce((a,b)=>score(a)<=score(b)?a:b)
    return start(best.id)
  }

  function pick(event,verify=true){
    if(!canFollow())return null
    return engine()?.pickBus(event.clientX,event.clientY,canvas,verify)??null
  }
  function clearHover(){
    cancelAnimationFrame(hoverFrame)
    hoverFrame=0
    canvas.classList.remove('busHit')
  }
  canvas.addEventListener('pointermove',event=>{
    if(event.buttons||event.pointerType==='touch'||!canFollow())return clearHover()
    if(hoverFrame)return
    hoverFrame=requestAnimationFrame(()=>{
      hoverFrame=0
      canvas.classList.toggle('busHit',pick(event,false)!==null)
    })
  })
  for(const type of ['pointerdown','pointerleave','pointercancel'])canvas.addEventListener(type,clearHover)
  document.getElementById('moveToggle')?.addEventListener('click',()=>{
    if(id!==null)queueMicrotask(()=>{if(id!==null)update(engine().bus(id))})
  })
  hud.end.onclick=stop
  hud.next.onclick=()=>{
    const choices=engine().buses().filter(bus=>bus.id===id||bus.fade>=.06&&!bus.transfer)
    if(choices.length<2)return nearest()
    start(choices[(choices.findIndex(bus=>bus.id===id)+1)%choices.length].id)
  }
  return {start,stop,nearest,pick,get active(){return id!==null}}
}
