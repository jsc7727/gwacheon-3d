import {buildingLabel as label,matchBuilding} from '@gc/assets/building-label.mjs'
import * as T from 'three'
import stops from '@gc/assets/stops.json'
import RouteWorker from './route-worker.js?worker'
import gridAsset from 'virtual:gc-walk-grid'
import {roadPieces} from './road-spans.js'

const $=s=>document.querySelector(s)
const distance=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1])
function guidanceMesh(scene,ground){
  const mat=new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide,transparent:true,opacity:.91,depthWrite:false,
    polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2})
  const mesh=new T.Mesh(new T.BufferGeometry(),mat)
  mesh.renderOrder=2
  mesh.visible=false
  scene.add(mesh)
  const blue=new T.Color(0x3c55f3),edge=new T.Color(0xc5e1ff),white=new T.Color(0xffffff)
  const road=new T.Color(0xee690f),roadEdge=new T.Color(0xffe9bd)
  return function draw(path,spans=[],offset=0){
    // Use one cross-section at each bend. Offsetting the two strips
    // independently leaves gaps at sharp corners on the 1 m grid.
    const xyz=[],rgb=[]
    const direction=(a,b)=>{
      const s=distance(a,b)
      return s>.001?[(b[0]-a[0])/s,(b[1]-a[1])/s]:null
    }
    const join=([u,v],other)=>{
      if(!other)return [-v,u]
      const [dx,dy]=other
      const f=Math.max(.6,1+u*dx+v*dy)
      return [-(dy+v)/f,(dx+u)/f]
    }
    let total=0,arrow=2.3,interval=0
    for(let i=1;i<path.length&&total<95;i++){
      const a=path[i-1],b=path[i],length=distance(a,b)
      if(length<.01)continue
      const u=(b[0]-a[0])/length,v=(b[1]-a[1])/length
      const left=join([u,v],i>1?direction(path[i-2],a):null)
      const right=join([u,v],i+1<path.length?direction(b,path[i+1]):null)
      function add(t,w,c,dy=.065){
        const f=t/length
        const x=a[0]+u*t+(left[0]+(right[0]-left[0])*f)*w
        const y=a[1]+v*t+(left[1]+(right[1]-left[1])*f)*w
        xyz.push(x,ground(x,y)+dy,-y);rgb.push(c.r,c.g,c.b)
      }
      // Split exactly at cost-cell boundaries so the colour ends at the
      // same point in the street view and overhead route.
      for(let s=0;s<length && total+s<95;){
        const at=offset+total+s
        while(interval<spans.length && spans[interval][1]<=at+1e-6)interval++
        const span=spans[interval]
        const driving=span && span[0]<=at+1e-6
        const until=span?span[driving?1:0]-at:Infinity
        const t=Math.min(length,s+.55,s+until)
        const border=driving?roadEdge:edge
        for(const [l,r,c] of [[-.26,-.2,border],[-.2,.2,driving?road:blue],[.2,.26,border]]){
          add(s,l,c);add(s,r,c);add(t,r,c);add(s,l,c);add(t,r,c);add(t,l,c)
        }
        s=t
      }
      for(;arrow<total+length;arrow+=3.15){
        const t=arrow-total
        add(t-.22,-.17,white,.098);add(t+.21,0,white,.098);add(t-.22,.17,white,.098)
      }
      total+=length
    }
    mesh.geometry.dispose()
    mesh.geometry=new T.BufferGeometry()
    mesh.geometry.setAttribute('position',new T.Float32BufferAttribute(xyz,3))
    mesh.geometry.setAttribute('color',new T.Float32BufferAttribute(rgb,3))
    mesh.visible=xyz.length>0
  }
}

export function directions({scene,state,map,buildings,ground,clearKeys,extraPoles=[]}){
  const paint=guidanceMesh(scene,ground)
  const panel=$('#routePicker'),query=$('#routeQuery'),results=$('#routeResults')
  const status=$('#guidance'),location=$('#routeName'),line=$('#routeLine')
  const roadNote=$('#roadNote')
  let roads=[],roadLines=[],totalLength=0
  function clearRoads(){
    roads=[];roadLines=[];totalLength=0;roadNote.hidden=true;roadNote.textContent=''
  }
  let guideAngle=null
  let worker,goal=null,id=0,points=[],remaining=[],lastRequest=0,origin=null,drawnAt=null
  const position=()=>[state.x,state.y]
  function search(){
    const q=query.value
    const matches=Object.keys(stops).filter(key=>{
      const b=buildings[key]
      return matchBuilding(b,key,q)
    }).sort((a,b)=>distance(position(),stops[a])-distance(position(),stops[b]))
    results.replaceChildren()
    for(const key of matches){
      const opt=document.createElement('button')
      const b=buildings[key]
      const desc=document.createElement('small')
      desc.textContent=b.address+' · 직선 '+Math.round(distance(position(),stops[key]))+'m'
      opt.textContent=label(b,key)
      opt.append(desc)
      opt.onclick=()=>start(key)
      results.append(opt)
    }
    if(!matches.length)results.textContent='검색 결과가 없습니다.'
    results.scrollTop=0
  }
  function close(){
    panel.hidden=true
    $('#routeOpen').setAttribute('aria-expanded','false')
    query.blur()
  }
  function reset(){
    close();id++;goal=null;points=[];remaining=[];drawnAt=null
    clearRoads()
    status.hidden=true
    guideAngle=null
    status.classList.remove('arrived')
    $('#routeArrow').style.transform=''
    paint([])
  }
  function request(){
    const ticket=++id
    clearRoads()
    lastRequest=performance.now()
    origin=position()
    line.textContent='가는 길을 찾고 있습니다'
    if(!worker){
      worker=new RouteWorker()
      worker.onmessage=e=>{
        if(e.data.id!==id||!goal)return
        points=e.data.points||[]
        if(!points.length){
          paint([]);remaining=[]
          line.textContent=e.data.error?'보행 지도를 불러오지 못했습니다':'경로를 찾지 못했습니다'
          return
        }
        roads=e.data.roads||[]
        totalLength=points.reduce((d,q,i)=>i?d+distance(points[i-1],q):d,0)
        drawnAt=null
        update()
      }
      worker.onerror=()=>{worker.terminate();worker=null;line.textContent='길 안내를 시작할 수 없습니다'}
    }
    worker.postMessage({id:ticket,start:position(),goal:stops[goal],bounds:map.bounds,gridAsset,extraPoles})
  }
  function start(key){
    reset()
    goal=key
    const url=new URL(window.location.href)
    url.searchParams.set('to',key)
    history.replaceState(null,'',url)
    location.textContent=label(buildings[key],key)
    status.hidden=false
    request()
  }
  function update(){
    if(!goal||!points.length)return
    const p=position()
    if(distance(p,stops[goal])<2.3){
      guideAngle=null
      status.classList.add('arrived')
      paint([]);remaining=[];points=[];id++
      clearRoads()
      line.textContent='목적지에 도착했습니다'
      return
    }
    let segment=1,gap=distance(p,points[0]),projection=points[0]
    for(let i=1;i<points.length;i++){
      const a=points[i-1],b=points[i]
      const u=b[0]-a[0],v=b[1]-a[1]
      const t=T.MathUtils.clamp(((p[0]-a[0])*u+(p[1]-a[1])*v)/(u*u+v*v),0,1)
      const q=[a[0]+t*u,a[1]+t*v],d=distance(p,q)
      if(d<gap){gap=d;segment=i;projection=q}
    }
    if(gap>3.8 && distance(p,origin)>2.5 && performance.now()-lastRequest>1100){
      points=[];remaining=[];paint([]);request();return
    }
    remaining=[projection,...points.slice(segment)]
    const ahead=remaining.find(q=>distance(p,q)>3.2)||stops[goal]
    guideAngle=Math.atan2(ahead[0]-p[0],ahead[1]-p[1])
    const h=guideAngle-state.heading
    const bearing=Math.atan2(Math.sin(h),Math.cos(h))
    const left=remaining.reduce((s,q,i)=>i?s+distance(remaining[i-1],q):s,0)
    const metres=left+gap,offset=Math.max(0,totalLength-left)
    const onRoad=roads.reduce((s,[a,b])=>s+Math.max(0,b-Math.max(offset,a)),0)
    roadNote.hidden=onRoad<.01
    if(!roadNote.hidden){
      const message='차도 구간 약 '+Math.max(1,Math.round(onRoad))+' m 포함'
      if(roadNote.textContent!==message)roadNote.textContent=message
    }
    const way=Math.abs(bearing)<.37?'직진':Math.abs(bearing)>2.55?'뒤로 돌아가기':bearing>0?'오른쪽으로':'왼쪽으로'
    const length=metres>=1000?(metres/1000).toFixed(2)+' km':Math.ceil(metres)+' m'
    line.textContent=way+' · '+length+' 남음'
    $('#routeArrow').style.transform='rotate('+bearing+'rad)'
    if(!drawnAt||distance(p,drawnAt)>.7){
      paint(remaining,roads,offset)
      roadLines=roadPieces(remaining,roads,offset)
      drawnAt=p
    }
  }
  $('#faceRoute').onclick=()=>{
    if(guideAngle!==null){
      state.heading=guideAngle
      state.facing=guideAngle
      state.tilt=-.14
    }
  }
  function drawMap(ctx,scale){
    if(!goal)return
    ctx.beginPath()
    for(const [x,y] of remaining)ctx.lineTo(x,y)
    ctx.lineWidth=5/scale
    ctx.lineCap='round'
    ctx.strokeStyle='#3857ef'
    ctx.stroke()
    if(roadLines.length){
      ctx.beginPath()
      for(const piece of roadLines){
        ctx.moveTo(...piece[0])
        for(let i=1;i<piece.length;i++)ctx.lineTo(...piece[i])
      }
      ctx.strokeStyle='#d7570b'
      ctx.stroke()
    }
    ctx.beginPath()
    ctx.arc(...stops[goal],8/scale,0,Math.PI*2)
    ctx.fillStyle='#ed4e33'
    ctx.fill()
    ctx.lineWidth=2.5/scale
    ctx.strokeStyle='#fff'
    ctx.stroke()
  }
  $('#routeOpen').onclick=()=>{
    if(!panel.hidden)return close()
    clearKeys()
    panel.hidden=false
    $('#routeOpen').setAttribute('aria-expanded','true')
    query.value=''
    search()
    query.focus()
  }
  $('#routeClose').onclick=close
  $('#routeStop').onclick=()=>{
    reset()
    const url=new URL(window.location.href)
    url.searchParams.delete('to')
    history.replaceState(null,'',url)
  }
  query.oninput=search
  query.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing)results.querySelector('button')?.click()}
  return {start,reset,close,update,drawMap,
    get target(){return goal},
    get route(){return remaining},
    get searching(){return !panel.hidden}}
}
