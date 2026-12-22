import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {gunzipSync} from 'fflate'
import {decode} from './codec.js'
import {chunkStation,shown,roadCamera,undersideCamera} from './approach-view.js'

const el=id=>document.getElementById(id)
const data=JSON.parse(el('config').textContent)
const overview=el('section').textContent
const V=(x,y,z)=>new T.Vector3(x,y,z)
const up=V(0,1,0)
const pressed=(b,flag)=>b.setAttribute('aria-pressed',String(flag))
const direction=([east,north])=>V(east,0,-north).normalize()
const piers=data.piers.map(p=>({
  ...p,origin:V(p.centre[0],p.crownZ,-p.centre[1]),
  right:direction(p.across),forward:direction(p.along),
  abutment:p.label==='A1'||p.label==='A2',lowY:p.groundZs?Math.min(...p.groundZs):null
}))
const reference=piers.findIndex(p=>p.label==='P6')

async function unpack(chunk){
  const tag=el('data-'+chunk.id)
  const text=atob(tag.textContent.trim())
  tag.remove()
  const encoded=new Uint8Array(text.length)
  for(let i=0;i<text.length;i++)encoded[i]=text.charCodeAt(i)
  const raw=gunzipSync(encoded,{out:new Uint8Array(chunk.bytes)})
  if(raw.length!==chunk.bytes)throw Error('데이터 길이 오류')
  if(globalThis.crypto?.subtle){
    const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',raw))
    if(Array.from(digest,n=>n.toString(16).padStart(2,'0')).join('')!==chunk.sha)
      throw Error('구간 무결성 오류 '+chunk.id)
  }
  return raw
}

async function start(){
  const renderer=new T.WebGLRenderer({antialias:true,alpha:true,powerPreference:'high-performance'})
  renderer.shadowMap.enabled=true
  renderer.shadowMap.type=T.PCFShadowMap
  renderer.shadowMap.autoUpdate=false
  const canvas=renderer.domElement
  el('stage').append(canvas)
  const scene=new T.Scene()
  scene.add(new T.HemisphereLight(0xf5faff,0xf4e5d1,1.76))
  const key=new T.DirectionalLight(0xfff9f1,2.05)
  key.castShadow=true
  key.shadow.mapSize.set(2048,2048)
  key.shadow.bias=-.00024
  key.shadow.normalBias=.04
  key.shadow.radius=3
  scene.add(key,key.target)
  const rim=new T.DirectionalLight(0xe0f3ff,1.08)
  rim.position.set(-26,11,-35)
  scene.add(rim)
  const materials=data.materials.map(({rgba,rough,metal})=>{
    const mat=new T.MeshStandardMaterial({
      color:new T.Color(...rgba.slice(0,3)),roughness:rough,metalness:metal,
      transparent:rgba[3]<1,depthWrite:rgba[3]===1,opacity:rgba[3],
      flatShading:true,side:T.DoubleSide,
    })
    mat.forceSinglePass=true
    return mat
  })
  const highlight=materials.map(m=>{
    const h=m.clone()
    h.emissive.setHex(0x502508)
    h.color.lerp(new T.Color(0xeb8e46),.22)
    return h
  })
  const groups=[]
  let triangleCount=0
  for(const [index,chunk] of data.chunks.entries()){
    el('status').textContent='3D 모형 불러오는 중　'+(index+1)+' / '+data.chunks.length
    const buffer=await unpack(chunk)
    const {ends,extension}=chunkStation(chunk.id,piers)
    const group=new T.Group()
    const details=[]
    let offset=0
    for(const [category,mat,fine,n,count,stride]of chunk.parts){
      const geo=new T.BufferGeometry()
      geo.setAttribute('position',new T.BufferAttribute(new Float32Array(decode(buffer,offset,n,4,3).buffer),3))
      offset+=n*12
      const indices=decode(buffer,offset,count,stride,1)
      geo.setIndex(new T.BufferAttribute(indices,1))
      offset=Math.ceil((offset+stride*count)/4)*4
      const mesh=new T.Mesh(geo,materials[mat])
      mesh.receiveShadow=!fine
      mesh.castShadow=!fine && !mesh.material.transparent
      mesh.userData={category,mat}
      group.add(mesh)
      if(fine)details.push(mesh)
      triangleCount+=count/3
    }
    if(offset!==chunk.bytes)throw Error('구간 데이터 끝점 오류')
    // Both abutment studies stop above the embankment. Use the displayed
    // geometry only and do not borrow a ground level from a nearby pier.
    if(!extension && ends.length===1 && piers[ends[0]].abutment){
      const end=piers[ends[0]]
      end.lowY=new T.Box3().setFromObject(group).min.y
      if(!Number.isFinite(end.lowY)||end.lowY>=end.crownZ)throw Error(end.label+' 교대 모형 범위 오류')
    }
    scene.add(group)
    const bounds=extension?new T.Box3().setFromObject(group):null
    const centre=bounds?bounds.getCenter(V()):piers[ends[0]].origin.clone().lerp(piers[ends.at(-1)].origin,.5)
    groups.push({ends,extension,bounds,centre,group,details})
    if(index%3===2)await new Promise(requestAnimationFrame)
  }
  if(triangleCount!==data.triangles)throw Error('삼각형 수 불일치')
  const scope=new T.Box3().setFromObject(scene)
  const pivot=scope.getCenter(V())
  const halfLength=scope.getSize(V()).length()/2
  const floor=new T.Mesh(new T.PlaneGeometry(halfLength*5,halfLength*5),
    new T.ShadowMaterial({color:0x5b7071,opacity:.22}))
  floor.rotation.x=-Math.PI/2
  floor.position.copy(pivot)
  floor.receiveShadow=true
  scene.add(floor)
  const line=new T.Line(new T.BufferGeometry(),new T.LineDashedMaterial({
    color:0x156d68,dashSize:1.85,gapSize:.95,transparent:true,opacity:.94
  }))
  scene.add(line)
  let selected=-1,mode='all',ortho=true,auto=false,allDetails=false,labels=true
  let bridgeOnly=false,banks=true,opposite=false
  let controls,cam,frame=0,dragging=false
  const pointButtons=[],pins=[]
  const focus=()=>selected===-1?piers:piers.filter((_,i)=>Math.abs(i-selected)<=1)
  function queue(){if(!frame)frame=requestAnimationFrame(draw)}
  function draw(){
    frame=0
    controls.update()
    cam.position.y=Math.max(floor.position.y+.1,cam.position.y)
    cam.lookAt(controls.target)
    const near=cam.position.distanceTo(controls.target)/cam.zoom
    for(const {centre,group,details}of groups){
      if(!group.visible)continue
      const show=allDetails||(!dragging && !auto && near<128 && centre.distanceTo(controls.target)<94)
      for(const m of details)m.visible=show
    }
    line.visible=labels && !['road','under'].includes(mode)
    renderer.render(scene,cam)
    const placed=[]
    const pinLimit=data.approaches?document.querySelector('nav').getBoundingClientRect().top-6:innerHeight-95
    const order=selected<0?[0,piers.length-1,...piers.slice(1,-1).map((_,i)=>i+1)]:[selected,selected-1,selected+1]
    pins.forEach(pin=>pin.hidden=true)
    for(const i of order){
      const p=piers[i]
      if(!p||!line.visible)continue
      const q=p.origin.clone().addScaledVector(up,8.6).project(cam)
      const x=(q.x+1)*innerWidth/2,y=(1-q.y)*innerHeight/2
      if(q.z< -1||q.z>1||x<25||y<55||x>innerWidth-25||y>pinLimit)continue
      if(placed.some(a=>Math.abs(a[0]-x)<43&&Math.abs(a[1]-y)<28))continue
      placed.push([x,y])
      const left=innerWidth<760 && innerHeight>innerWidth && selected<0 && x>85
      pins[i].classList.toggle('side',left)
      pins[i].style.transform=left?
        'translate('+(x-31)+'px,'+y+'px) translate(-100%,-50%)':
        'translate('+x+'px,'+(y-13)+'px) translate(-50%,-100%)'
      pins[i].hidden=false
    }
    if(auto)queue()
  }
  function spin(flag){
    auto=flag
    if(controls)controls.autoRotate=auto
    pressed(el('spin'),auto)
    queue()
  }
  function changeCamera(eye,target,fov){
    controls?.dispose()
    const aspect=innerWidth/innerHeight
    const v=eye.distanceTo(target)*Math.tan(T.MathUtils.degToRad(fov/2))
    cam=ortho?new T.OrthographicCamera(-v*aspect,v*aspect,v,-v,.06,8000):
      new T.PerspectiveCamera(fov,aspect,.06,8000)
    cam.position.copy(eye)
    controls=new OrbitControls(cam,canvas)
    controls.target.copy(target)
    controls.minDistance=.65
    controls.maxDistance=5000
    controls.minZoom=.32
    controls.maxZoom=100
    controls.autoRotateSpeed=.72
    controls.autoRotate=auto
    controls.enableDamping=false
    controls.addEventListener('change',queue)
    controls.addEventListener('start',()=>{dragging=true;spin(false)})
    controls.addEventListener('end',()=>{dragging=false;queue()})
    controls.update()
    pressed(el('projection'),ortho)
    el('projection').textContent=ortho?'투시 보기':'평행 투영'
    queue()
  }
  function select(next,i=selected){
    if(next==='all'||next==='top')ortho=true
    if(next==='oblique'&&mode!=='oblique')ortho=false
    mode=next
    selected=mode==='all'?-1:i<0&&mode!=='top'?reference:i
    spin(false)
    dragging=false
    const region=focus()
    const extraBox=new T.Box3()
    for(const item of groups){
      const {ends,group,extension,bounds}=item
      group.visible=shown(item,selected,bridgeOnly,banks)
      if(group.visible&&extension)extraBox.union(bounds)
      const active=!extension && ends.length===1 && ends[0]===selected
      for(const mesh of group.children)mesh.material=(active?highlight:materials)[mesh.userData.mat]
    }
    const p=piers[selected]||piers[reference]
    const endStudy=!bridgeOnly && p.abutment && data.approaches?.ends[p.label]
    for(const b of el('modes').querySelectorAll('[data-mode]'))pressed(b,b.dataset.mode===mode)
    pointButtons.forEach((b,index)=>{pressed(b,index===selected);pressed(pins[index],index===selected)})
    if(selected>=0)pointButtons[selected].scrollIntoView({block:'nearest',inline:'nearest'})
    const head=region[0].label+'–'+region.at(-1).label
    el('section').textContent=selected<0?overview:endStudy?p.label+' 접속부 25m · '+head:
      p.label+(p.abutment?' 교대 상부':' 강조')+'　/　'+head
    if(data.approaches){
      pressed(el('bridgeOnly'),bridgeOnly)
      pressed(el('banks'),!extraBox.isEmpty()&&banks)
      el('banks').disabled=bridgeOnly || (selected>=0&&!endStudy)
      el('opposite').disabled=!endStudy||mode==='top'
      pressed(el('opposite'),opposite&&!el('opposite').disabled)
      for(const b of el('approaches').querySelectorAll('[data-end]')){
        pressed(b,Boolean(endStudy)&&b.dataset.end===p.label)
      }
      if(selected<0)el('section').textContent=overview+(bridgeOnly?' · 교량만':' · 접속부 각 25m')
      el('facts').querySelector('b').textContent=extraBox.isEmpty()?'교량 단독 · 추정':
        (banks?'접속부·사면 추정':'접속부 추정 · 사면 숨김')
    }
    line.geometry.dispose()
    line.geometry=new T.BufferGeometry().setFromPoints(region.map(q=>q.origin.clone().addScaledVector(up,8.6)))
    line.computeLineDistances()
    const inside=mode==='under'||mode==='road'
    el('labels').disabled=inside
    pressed(el('labels'),labels&&!inside)
    const mid=region[0].origin.clone().lerp(region.at(-1).origin,.5)
    floor.position.y=selected<0?scope.min.y-.066:Math.min(...region.map(q=>q.lowY))-.45
    if(!extraBox.isEmpty())floor.position.y=Math.min(floor.position.y,extraBox.min.y-.45)
    if(endStudy)mid.lerp(extraBox.getCenter(V()),.57)
    const r=selected<0?halfLength*1.28:region[0].origin.distanceTo(region.at(-1).origin)*.72+32
    key.position.copy(mid).addScaledVector(V(.47,1,.29),r*1.85)
    key.target.position.copy(mid)
    Object.assign(key.shadow.camera,{left:-r,right:r,bottom:-r,top:r,near:.1,far:r*4})
    key.shadow.camera.updateProjectionMatrix()
    renderer.shadowMap.needsUpdate=true
    let eye,target,fov=39
    const sign=selected===piers.length-1?-1:1
    if(mode==='road'){
      ortho=false
      if(endStudy){
        ;[eye,target]=roadCamera(endStudy.sections,sign,opposite)
      }else{
        const q=piers[selected+sign]
        const offset=p.right.clone().multiplyScalar(6.9*sign).addScaledVector(up,1.56)
        eye=p.origin.clone().lerp(q.origin,.12).add(offset)
        target=p.origin.clone().lerp(q.origin,.52).add(offset).addScaledVector(up,.64)
      }
      fov=64
    }else if(mode==='under'){
      ortho=false
      if(endStudy){
        ;[eye,target]=undersideCamera(p,sign,opposite,floor.position.y+.45)
      }else if(p.abutment){
        // Look towards the abutment from its neighbouring span. Use the
        // P1 right side at A1, and the P12 left side at A2.
        eye=p.origin.clone().addScaledVector(p.right,17*sign).addScaledVector(p.forward,18*sign)
        eye.y=p.lowY-.6
        target=p.origin.clone().addScaledVector(p.right,7.5*sign).addScaledVector(p.forward,2.4*sign)
        target.y=(p.lowY+p.crownZ)/2-.8
      }else{
        eye=p.origin.clone().addScaledVector(p.right,20).addScaledVector(p.forward,15*sign)
        eye.y=p.lowY+1.7
        target=p.origin.clone().addScaledVector(up,-5.3)
      }
      fov=endStudy?62:52
    }else{
      const tall=innerHeight>innerWidth
      const side=p.abutment?sign*(endStudy&&opposite?-1:1):1
      const approach=p.abutment?sign:-1
      const dir=mode==='top'?p.right.clone().multiplyScalar(tall?.0001:.001).addScaledVector(up,1)
        :p.right.clone().multiplyScalar(side*(tall?.1:.89)).addScaledVector(p.forward,approach*(tall?1.23:.9)).addScaledVector(up,tall?.98:.62)
      target=selected<0?pivot.clone():p.origin.clone().lerp(mid,.43).addScaledVector(up,-3.5)
      const right=up.clone().cross(dir).normalize()
      const front=dir.normalize()
      const north=front.clone().cross(right)
      const tan=Math.tan(fov*Math.PI/360)
      // Fit against the actual controls on short portrait displays. Keep
      // room for the two end labels even when the controls wrap.
      const bottom=innerHeight-document.querySelector('nav').getBoundingClientRect().top
      const top=Math.max(...['header','#facts','footer'].map(
        selector=>document.querySelector(selector).getBoundingClientRect().bottom))
      const vertical=tall||data.approaches?
        T.MathUtils.clamp(1-2*(Math.max(top,bottom)+15)/innerHeight,.27,tall?.59:.65):.65
      let dist=0
      // Fit all support and deck corners with a margin for the two toolbars.
      function include(v){
        v.sub(target)
        dist=Math.max(dist,(ortho?0:v.dot(front))+Math.max(Math.abs(v.dot(right))*innerHeight/(innerWidth*(tall?.81:.75)),
          Math.abs(v.dot(north))/vertical)/tan)
      }
      for(const q of region)for(const x of [-19,19])for(const y of [q.lowY,q.crownZ+10]){
        const v=q.origin.clone().addScaledVector(q.right,x)
        v.y=y
        include(v)
      }
      for(const {bounds,group} of groups)if(bounds&&group.visible){
        for(const x of [bounds.min.x,bounds.max.x])for(const y of [bounds.min.y,bounds.max.y])
          for(const z of [bounds.min.z,bounds.max.z])include(V(x,y,z))
      }
      // In orthographic views the near plane must still clear the near end.
      eye=target.clone().addScaledVector(front,Math.max(dist,ortho?r:0))
    }
    changeCamera(eye,target,fov)
  }
  function zoom(ratio){
    spin(false)
    if(ortho){
      cam.zoom=T.MathUtils.clamp(cam.zoom/ratio,.32,100)
      cam.updateProjectionMatrix()
    }else cam.position.sub(controls.target).multiplyScalar(ratio).clampLength(.65,5000).add(controls.target)
    queue()
  }
  el('stations').classList.toggle('whole',piers[0].abutment)
  piers.forEach((p,i)=>{
    for(const [target,list]of [['stations',pointButtons],['pins',pins]]){
      const b=document.createElement('button')
      b.textContent=p.label+(p.abutment&&target==='stations'?' 교대':'')
      b.title=p.label+(p.abutment?(i===0?' 시작 교대 상부':' 말단 교대 상부'):' 주변 구간')
      b.setAttribute('aria-label',b.title)
      b.onclick=()=>select(mode==='all'?'oblique':mode,i)
      if(target==='pins'){b.className='pin';b.hidden=true}
      el(target).append(b)
      list.push(b)
    }
  })
  function reset(){
    bridgeOnly=false
    banks=true
    opposite=false
    select('all')
  }
  for(const btn of el('modes').querySelectorAll('[data-mode]')){
    btn.onclick=()=>btn.dataset.mode==='all'?reset():select(btn.dataset.mode)
  }
  if(data.approaches){
    el('bridgeOnly').onclick=()=>{bridgeOnly=!bridgeOnly;opposite=false;select(mode)}
    el('banks').onclick=()=>{banks=!banks;select(mode)}
    el('opposite').onclick=()=>{opposite=!opposite;select(mode)}
    for(const b of el('approaches').querySelectorAll('[data-end]')){
      b.onclick=()=>{
        bridgeOnly=false
        opposite=false
        select(mode==='all'?'oblique':mode,piers.findIndex(p=>p.label===b.dataset.end))
      }
    }
  }
  el('projection').onclick=()=>{
    spin(false)
    const eye=cam.position.clone(),target=controls.target.clone()
    if(ortho)eye.sub(target).divideScalar(cam.zoom).add(target)
    ortho=!ortho
    changeCamera(eye,target,cam.fov||39)
  }
  el('spin').onclick=()=>spin(!auto)
  el('labels').onclick=()=>{labels=!labels;pressed(el('labels'),labels);queue()}
  el('detail').onclick=()=>{allDetails=!allDetails;pressed(el('detail'),allDetails);queue()}
  el('plus').onclick=()=>zoom(.79)
  el('minus').onclick=()=>zoom(1/.79)
  addEventListener('keydown',e=>{
    if(e.key==='Escape')reset()
    if(e.key==='+'||e.key==='=')zoom(.79)
    if(e.key==='-')zoom(1/.79)
    if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
      e.preventDefault()
      const i=selected<0?reference:T.MathUtils.clamp(selected+(e.key==='ArrowRight'?1:-1),0,piers.length-1)
      select(mode==='all'?'oblique':mode,i)
    }
  })
  function resize(){
    renderer.setPixelRatio(Math.min(devicePixelRatio,1.45))
    renderer.setSize(innerWidth,innerHeight,false)
    select(mode)
  }
  addEventListener('resize',resize)
  resize()
  el('status').hidden=true
}

start().catch(error=>{
  console.error(error)
  el('status').textContent='WebGL 2 지원 브라우저에서 다시 열어 주세요. '+error.message
})
