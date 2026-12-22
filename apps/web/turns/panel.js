import {Box3,MathUtils,Vector3} from 'three'
import {turnOptions,sampleTurn} from './player.js'
import {guidePoints} from './guide.js'
import './panel.css'

const $=id=>document.getElementById(id)
function label(el,text){if(el.textContent!==text)el.textContent=text}
export function turnPanel({camera,controls,motion,draw,prepare,canFollow,enableLayers}){
  const open=$('turnOpen'),panel=document.createElement('section')
  panel.id='turnPanel'
  panel.className='card'
  panel.hidden=true
  panel.setAttribute('aria-label','지상 교차로 회전')
  panel.innerHTML=`
    <div class="turnHead"><strong>지상 교차로</strong><span id="turnType"></span>
      <button id="turnClose" aria-label="회전 보기 종료" title="닫기 (Esc)">×</button></div>
    <select id="turnPath" aria-label="회전 경로 선택"></select>
    <div class="turnStatus"><span id="turnSignal" aria-hidden="true"></span>
      <b id="turnStage" role="status"></b><span id="turnLeft"></span><output id="turnSpeed"></output></div>
    <input id="turnSeek" type="range" min="0" step=".01" aria-label="회전 장면 탐색">
    <div class="turnActions"><button id="turnPlay">일시정지</button><button id="turnWait">정지선</button><button id="turnBend">회전 구간</button></div>
    <small>모의 주행 · 차로와 신호 순서는 실제와 다를 수 있습니다.</small>`
  document.body.append(panel)
  const path=$('turnPath'),seek=$('turnSeek'),play=$('turnPlay'),signal=$('turnSignal')
  const reduced=matchMedia('(prefers-reduced-motion: reduce)')
  for(const opt of turnOptions)path.add(new Option(opt.label,opt.id))
  let route=null,running=false,prev=0,frame=0,elapsed=0
  function fit(){
    if(!route)return
    // Fit the projected lane to the free space beside or above the controls.
    // The south-east apartment blocks the eastbound exit when viewed
    // from the south. Watch those two routes from the junction instead.
    const offset=new Vector3(-.22,1,route.id==='J27-R'||route.id==='J27-L'?-.41:.52).setLength(2400)
    const side=new Vector3().crossVectors(camera.up,offset).normalize()
    const up=new Vector3().crossVectors(offset,side).normalize()
    const bounds=new Box3()
    for(const [x,n,y] of guidePoints(route.id)){
      const p=new Vector3(x,y,-n)
      bounds.expandByPoint(new Vector3(side.dot(p),up.dot(p),0))
    }
    const centre=bounds.getCenter(new Vector3()),span=bounds.getSize(new Vector3())
    const portrait=innerWidth<=690&&innerHeight>570
    const left=portrait?0:panel.offsetWidth+28,bottom=portrait?panel.offsetHeight+16:0
    const width=Math.max(145,innerWidth-left-102),height=Math.max(125,innerHeight-bottom-105)
    const unit=Math.max((span.x+16)/width,(span.y+16)/height)
    const target=controls.target
    target.set(route.center[0],sampleTurn(route.id,route.turnAt).y,-route.center[1])
    target.addScaledVector(side,centre.x-target.dot(side)-(left-50)*unit*.5)
    target.addScaledVector(up,centre.y-target.dot(up)-(bottom-55)*unit*.5)
    camera.position.copy(target).add(offset)
    camera.zoom=MathUtils.clamp((camera.right-camera.left)/innerWidth/unit,controls.minZoom,controls.maxZoom)
    camera.updateProjectionMatrix()
    controls.update()
    draw()
  }
  function update(){
    const state=sampleTurn(route.id,elapsed)
    motion.watch(true,{turn:state})
    const light=state.light==='green'?'녹색':state.light==='yellow'?'황색':'적색'
    signal.dataset.light=state.light
    label(signal,state.light==='green'?(state.turn==='left'?'←':'→'):'')
    label($('turnStage'),state.stageLabel)
    label($('turnLeft'),light+' '+Math.ceil(state.remaining)+'초')
    label($('turnSpeed'),Math.round(state.speed*3.6)+' km/h')
    label(play,running?'일시정지':'재생')
    seek.value=String(elapsed)
    seek.setAttribute('aria-valuetext',state.stageLabel+' · '+light)
  }
  function tick(now){
    frame=0
    if(!canFollow())return stop()
    if(prev&&!document.hidden)elapsed=(elapsed+Math.min(.15,(now-prev)/1000))%route.cycle
    prev=now
    update()
    if(running)frame=requestAnimationFrame(tick)
  }
  function jump(to,run){
    cancelAnimationFrame(frame)
    running=run
    prev=0
    elapsed=to
    update()
    if(running)frame=requestAnimationFrame(tick)
  }
  function stop(){
    if(!route)return
    cancelAnimationFrame(frame)
    route=null
    running=false
    motion.watch(false)
    panel.hidden=true
    document.body.classList.remove('turning')
    open.setAttribute('aria-pressed','false')
    const url=new URL(location.href)
    url.searchParams.delete('turn')
    history.replaceState(null,'',url)
    draw()
  }
  function show(id){
    const next=turnOptions.find(p=>p.id===id)
    if(!next)return
    if(!route){
      prepare()
      if(!canFollow())return
      enableLayers()
      document.body.classList.add('turning')
      open.setAttribute('aria-pressed','true')
      panel.hidden=false
    }
    route=next
    path.value=id
    seek.max=String(route.cycle-.01)
    label($('turnType'),route.turn==='left'?'좌회전':'우회전')
    const url=new URL(location.href)
    url.searchParams.set('turn',id)
    history.replaceState(null,'',url)
    jump(reduced.matches?route.arrivalAt+.1:.8,!reduced.matches)
    fit()
  }
  addEventListener('resize',fit)
  open.onclick=()=>show(turnOptions[0].id)
  path.onchange=()=>show(path.value)
  $('turnClose').onclick=stop
  $('turnWait').onclick=()=>jump(route.arrivalAt+.1,running)
  $('turnBend').onclick=()=>jump((route.turnAt+route.exitAt)/2,running)
  play.onclick=()=>jump(elapsed,!running)
  seek.oninput=()=>jump(seek.valueAsNumber,false)
  return {show,stop,has:id=>turnOptions.some(p=>p.id===id),get active(){return !!route}}
}
