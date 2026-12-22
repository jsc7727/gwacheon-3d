import {Vector3,MathUtils,Raycaster} from 'three'
import {residentIdentity} from './identity.js'
import {timeline,featuredPeople,sceneAt} from './day-player.js'
import {clock} from '../climate.js'
import './tracker.css'

const $=id=>document.getElementById(id)
const setText=(el,t)=>{if(el.textContent!==t)el.textContent=t}
const acts={walk:'걷는 중',bus:'버스 대기',board:'승차 중',alight:'하차 중',rest:'잠시 쉬는 중',wait:'신호 대기',visit:'건물 앞 방문',sitBench:'벤치에서 휴식'}
const areas={sidewalk:'보도',apron:'광장과 보행로',stream:'하천 산책로',garden:'단지 산책로'}
function walkingToward(person){
  if(person.destination)return person.destination
  const {route,reverse}=person
  if(route.path.crossing)return '횡단보도 건너편'
  const dest=reverse?route.nodes[0]:route.nodes.at(-1)
  const metres=Math.round(Math.hypot(dest[0]-person.x,dest[1]+person.z))
  return (areas[route.path.kind]??'보행로')+' 끝까지 약 '+metres+'m'
}

function createCard(){
  const panel=document.createElement('section')
  panel.id='citizenCard'
  panel.className='card'
  panel.hidden=true
  panel.setAttribute('aria-label','시민 관찰')
  panel.innerHTML=`
    <div class="lifeHead"><b id="lifeMode"></b><button id="lifeClose" title="따라가기 종료 (Esc)" aria-label="시민 관찰 종료">×</button></div>
    <div class="lifeWho"><span class="identity" aria-hidden="true"></span><div><strong id="lifeName"></strong><span id="lifeJob"></span></div>
      <select id="lifeCast" aria-label="다른 시민 선택"></select></div>
    <div class="lifeStatus"><time id="lifeTime"></time><b id="lifeState" role="status"></b></div>
    <div id="lifeDest"></div>
    <div id="lifeReplay">
      <input type="range" min="0" step=".01" value="0" id="lifeSeek" aria-label="일과 탐색">
      <div id="lifeChapters"></div>
      <div class="lifeControls"><button id="lifePlay"></button><button id="lifeSpeed" aria-label="재생 속도 변경">1×</button></div>
    </div>
    <div id="lifeLive" class="lifeControls"><button id="lifeStart">이 시민의 하루 보기</button><button id="lifeMove">재생</button></div>
    <details id="lifeDetails"><summary>생활 동선</summary><dl></dl></details>
    <small id="lifeNote"></small>`
  const marker=document.createElement('div')
  marker.id='lifeMarker'
  marker.hidden=true
  marker.setAttribute('aria-hidden','true')
  document.body.append(panel,marker)
  return {panel,marker}
}

export function citizenTracker({camera,controls,canvas,motion,climate,objects,draw,prepare,canFollow,enableLayers}){
  const {panel,marker}=createCard()
  const cast=$('lifeCast'),seek=$('lifeSeek'),play=$('lifePlay'),open=$('citizenOpen')
  const options=()=>featuredPeople.map(p=>new Option(p.name,p.id))
  const reduced=matchMedia('(prefers-reduced-motion: reduce)')
  const blockers=[...objects.values()].filter(o=>o.userData.kind==='Building')
  const sight=new Raycaster(),origin=new Vector3(),ray=new Vector3()
  let lastCheck=new Vector3(),occluded=false,fallback=0,arrived=false
  function clearance(state,dir,dt){
    if(lastCheck.distanceToSquared(origin.set(state.x,state.y+1.3,state.z))>1.4){
      lastCheck.copy(origin)
      sight.set(origin,ray.copy(dir).normalize())
      sight.near=.1
      sight.far=180
      occluded=sight.intersectObjects(blockers,false).length>0
    }
    fallback=occluded?1:MathUtils.damp(fallback,0,6,dt)
    return fallback
  }
  let person,day,look,active=false,example=false,saved,sourceId,run=false
  let raf=0,prev=0,elapsed=0,speed=1,model,holder,blend,priorZoom,initial,priorHour=-1
  const focus=new Vector3(),offset=new Vector3(),point=new Vector3()
  function stop(){
    if(!active)return
    active=false
    cancelAnimationFrame(raf)
    raf=prev=0
    motion.watch(false)
    Object.assign(controls,holder)
    if(saved)climate.restore(saved)
    saved=null
    example=run=false
    document.body.classList.remove('observing')
    panel.hidden=marker.hidden=true
    open.setAttribute('aria-pressed','false')
    $('lifeDetails').open=false
    draw()
  }
  function center(state,dt){
    let width=(camera.right-camera.left)/camera.zoom
    const goal=example?(state.bus?48:state.visible?24:65):24
    const from=initial
    if(blend<1){
      blend=Math.min(1,blend+dt/.63)
      const t=reduced.matches?1:MathUtils.smoothstep(blend,0,1)
      width=from.span*(goal/from.span)**t
      offset.copy(from.offset).lerp(from.final,t)
      focus.set(state.x,state.y+1,state.z).lerp(from.target,1-t)
    }else{
      offset.subVectors(camera.position,controls.target)
      focus.set(state.x,state.y+1,state.z)
      if(priorZoom&&Math.abs(camera.zoom-priorZoom)<.0001)width=dt===0?goal:MathUtils.damp(width,goal,3.6,dt)
      else priorZoom=null
    }
    const w=camera.right-camera.left
    if(priorZoom!==null&&blend===1){
      const f=clearance(state,initial.final,dt)
      offset.copy(initial.final)
      const height=offset.length()
      offset.x*=1-f*.984
      offset.z*=1-f*.984
      offset.setLength(height)
    }
    const half=width*innerHeight/innerWidth
    if(innerWidth<=690&&innerHeight>590)focus.addScaledVector(point.set(0,1,0).applyQuaternion(camera.quaternion),-half*.16)
    else if(innerWidth<870)focus.addScaledVector(point.set(1,0,0).applyQuaternion(camera.quaternion),-width*.14)
    camera.zoom=MathUtils.clamp(w/width,controls.minZoom,controls.maxZoom)
    if(priorZoom!==null)priorZoom=camera.zoom
    camera.updateProjectionMatrix()
    controls.target.copy(focus)
    camera.position.copy(focus).add(offset)
    controls.update()
    camera.updateMatrixWorld()
    point.set(state.x,state.y+(state.bus?3.45:2.14),state.z).project(camera)
    marker.style.left=((point.x+1)*.5*innerWidth)+'px'
    marker.style.top=((1-point.y)*.5*innerHeight)+'px'
    marker.hidden=blend<.82||Math.abs(point.x)>.95||Math.abs(point.y)>.98
  }
  function meta(){
    delete $('lifeState').dataset.light
    const info=$('lifeDetails').querySelector('dl')
    info.replaceChildren()
    for(const [key,v] of [['집',day.home.name],['직장',day.office.name],['점심',day.lunch.name],...[day.bus,day.returnBus].flatMap((route,i)=>route?[[i?'귀가':'출근',route.name+' · '+route.from+' → '+route.to]]:[])]){
      info.append(Object.assign(document.createElement('dt'),{textContent:key}),Object.assign(document.createElement('dd'),{textContent:v}))
    }
    $('lifeName').textContent=person.name
    $('lifeJob').textContent=person.job
    const icon=panel.querySelector('.identity')
    icon.style.backgroundColor='#'+look.jacket.getHexString()
    icon.textContent=person.name.slice(-2)
    cast.replaceChildren(...(sourceId?[new Option(person.name,sourceId)]:[]),...options())
    cast.value=person.id
    $('lifeReplay').hidden=!example
    $('lifeMove').hidden=false
    $('lifeLive').hidden=example
    $('lifeMode').textContent=example?'시민의 하루':'시민 따라가기'
    $('lifeNote').textContent=example?'가상 일과 · 이동과 실내 체류 시간을 압축해 재생합니다.':'가상 시민 · 생활 동선은 주변 지역을 바탕으로 한 예시입니다.'
  }
  function replay(){
    example=true
    saved??={...climate.state}
    model=timeline(day)
    elapsed=model.seek(day.demoHour)
    run=!reduced.matches
    speed=1
    $('lifeSpeed').textContent='1×'
    priorHour=-1
    seek.max=String(model.duration)
    const row=$('lifeChapters')
    row.replaceChildren()
    for(const c of model.chapters){
      const b=document.createElement('button')
      b.type='button'
      b.textContent=c.title
      b.append(Object.assign(document.createElement('small'),{textContent:c.stamp}))
      b.onclick=()=>jump(c.at)
      row.append(b)
    }
    meta()
    reframe()
    refresh(0)
  }
  function reframe(){
    const savedOffset=camera.position.clone().sub(controls.target)
    const length=savedOffset.length()
    const h=Math.atan2(savedOffset.x,savedOffset.z)
    initial={span:(camera.right-camera.left)/camera.zoom,offset:savedOffset,target:controls.target.clone(),
      final:new Vector3(.51*Math.sin(h),.86,.51*Math.cos(h)).setLength(length)}
    blend=reduced.matches?1:0
    lastCheck.set(Infinity,0,0)
    fallback=0
    priorZoom=camera.zoom
  }
  function jump(t){
    elapsed=MathUtils.clamp(t,0,model.duration)
    priorZoom=camera.zoom
    lastCheck.set(Infinity,0,0)
    blend=1
    priorHour=-1
    refresh(0)
  }
  function refresh(dt){
    let state,h
    if(example){
      if(run)elapsed=Math.min(model.duration,elapsed+dt*speed)
      if(elapsed>=model.duration)run=false
      h=model.at(elapsed)
      state=sceneAt(day,h,look,sourceId)
      const m=Math.floor(h*60)
      if(m!==priorHour){
        climate.preview(h)
        priorHour=m
      }
      motion.watch(true,state)
      seek.value=String(elapsed)
      seek.setAttribute('aria-valuetext',clock(h)+' '+state.status)
      setText(play,run?'일시정지':elapsed>=model.duration?'다시 보기':'재생')
      const chapter=model.chapters.findLastIndex(c=>elapsed+.001>=c.at)
      Array.from($('lifeChapters').children).forEach((b,i)=>b.setAttribute('aria-pressed',String(i===Math.max(0,chapter))))
      setText($('lifeState'),state.status)
      const crossing=state.protectedCrossing
      const signal=state.crossingLight==='red'?'대기':state.crossingLight==='flash'?'점멸':'횡단'
      $('lifeState').dataset.light=state.crossingLight??''
      const stop=state.ride&&(state.activity==='wait'||state.bus?.phase==='boarding'?state.ride.fromArs:state.ride.toArs)
      const destination=state.bus?.phase==='boarding'?state.ride.from:state.destination
      setText($('lifeDest'),crossing?destination+' · '+signal+' '+state.crossingRemaining+'초':stop?destination+' ('+stop+')':destination)
      setText(marker,state.bus&&state.fade<.4?'6번 버스':person.name)
      setText($('lifeNote'),crossing?(state.junction==='J07'?'모의 신호 · 등록 횡단보도 기준이며 현재 개방 여부는 미확인입니다.':'모의 신호 · 거리 사진과 방문 안내를 바탕으로 추정한 횡단 위치입니다.'):
        state.ride?(state.ride===day.returnBus?(state.bus?.phase==='ride'?'6번 귀가 · 모의 운행 중 고가교 아래가 보이도록 표시합니다.':
          '6번 귀가 · 모의 운행입니다. 승차 대기점은 등록 위치에서 약 13m 옮겼습니다.'):'6번 출근 · 경기버스정보 정류장 순서에 맞춘 모의 운행입니다.'):
        '가상 일과 · 이동과 실내 체류 시간을 압축해 재생합니다.')
    }else{
      if(arrived)return
      state=motion.citizen(sourceId)
      if(!state||state.fade<.03){
        arrived=true
        if(!model){
          $('lifeMove').hidden=true
          setText($('lifeState'),'구간 도착')
          setText($('lifeDest'),'이 시민의 하루를 이어서 살펴보세요.')
          marker.hidden=true
        }
        return
      }
      h=climate.state.hour
      setText($('lifeMove'),motion.playing?'정지':'재생')
      setText($('lifeState'),motion.playing?acts[state.activity]??'이동 중':'일시정지')
      setText($('lifeDest'),walkingToward(state))
      setText(marker,person.name)
    }
    setText($('lifeTime'),clock(h))
    center(state,dt)
    draw()
  }
  function tick(now){
    if(!active)return
    if(!canFollow())return stop()
    const dt=prev?Math.min((now-prev)/1000,.15):.016
    prev=now
    if(!document.hidden&&((!example&&!arrived&&motion.playing)||run||blend<1))refresh(dt)
    raf=requestAnimationFrame(tick)
  }
  function begin(target,live){
    stop()
    prepare()
    if(!canFollow())return
    enableLayers()
    motion.prepareCitizens()
    active=true
    model=null
    arrived=false
    sourceId=live?.id??null
    person=target
    day=target.day??target
    look=live?.look??target.look
    holder={enablePan:controls.enablePan,zoomToCursor:controls.zoomToCursor}
    controls.enablePan=controls.zoomToCursor=false
    document.body.classList.add('observing')
    panel.hidden=false
    open.setAttribute('aria-pressed','true')
    motion.watch(true)
    if(live){meta();reframe();refresh(0)}
    else replay()
    raf=requestAnimationFrame(tick)
  }
  function start(id){
    const live=motion.citizen(id)
    if(!live)return false
    begin(residentIdentity(live.route,live.slot,live.look,live.destination?live:null),live)
    return true
  }
  function show(id,hour){
    const target=featuredPeople.find(p=>p.id===id)??featuredPeople[0]
    begin(target)
    if(active&&Number.isFinite(hour))jump(model.seek(hour))
  }
  open.onclick=()=>active?stop():show()
  $('lifeMove').onclick=()=>{$('moveToggle').click();refresh(0)}
  $('lifeStart').onclick=replay
  $('lifeClose').onclick=stop
  cast.onchange=()=>show(cast.value)
  play.onclick=()=>{
    if(elapsed>=model.duration)elapsed=model.chapters[0].at
    run=!run
    prev=0
    refresh(0)
  }
  $('lifeSpeed').onclick=()=>{
    speed=speed===1?2:speed===2?4:1
    $('lifeSpeed').textContent=speed+'×'
  }
  seek.oninput=()=>{run=false;jump(seek.valueAsNumber)}
  const pick=(e,verify=true,occluded=null)=>motion.pickCitizen(e.clientX,e.clientY,canvas,verify,occluded)
  canvas.addEventListener('pointermove',e=>{
    if(e.pointerType==='touch'||e.buttons||active||!canFollow())return canvas.classList.remove('citizenHit')
    canvas.classList.toggle('citizenHit',!!pick(e,false))
  })
  controls.addEventListener('start',()=>{if(active){priorZoom=null;blend=1}})
  controls.addEventListener('change',()=>{
    if(!active||blend<1||run)return
    const s=example?sceneAt(day,model.at(elapsed),look,sourceId):motion.citizen(sourceId)
    if(!s)return
    point.set(s.x,s.y+(s.bus?3.45:2.14),s.z).project(camera)
    marker.style.left=((point.x+1)*.5*innerWidth)+'px'
    marker.style.top=((1-point.y)*.5*innerHeight)+'px'
  })
  return {stop,start,show,pick,get active(){return active},get example(){return example}}
}
