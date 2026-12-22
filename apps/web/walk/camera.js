import {MathUtils,Ray,Vector3} from 'three'
import {clearancePath} from './flight-clearance.js'

// Rapier handles walls, poles, obstacles and the piers. These extra tests
// use 3D triangles for overhangs and foliage; they never change footfall.
const cover=new Set(['Trees','Grove','Canopy','Lamps','Entry','GardenParts'])
const overhang=new Set(['Facade','Glazing','Elevation','Roof','RoofStudy'])
const canopy=new Set(['Trees','Grove','Canopy'])
const cell=x=>Math.floor(x/8)
const key=(x,z)=>x*4096+z

function obstacles(){
  const bins=new Map()
  const a=new Vector3(),b=new Vector3(),c=new Vector3(),hit=new Vector3()
  function* insert(mesh){
    const g=mesh.geometry
    if(!g?.attributes?.position)return
    mesh.updateWorldMatrix(true,false)
    const p=g.attributes.position,idx=g.index
    const local=new Map()
    // Store the original attributes. Street LOD replaces geometry.index,
    // but the permanent camera index must never depend on the current crop.
    const roof=overhang.has(mesh.userData.layer)
    const mat=mesh.matrixWorld.elements
    const upright=mat[0]===1&&mat[10]===1&&!mat[4]&&!mat[8]&&!mat[2]&&!mat[6]
    const projected=(i,j,k)=>{
      const x=p.getX(i),z=p.getZ(i)
      return Math.abs((p.getX(j)-x)*(p.getZ(k)-z)-(p.getZ(j)-z)*(p.getX(k)-x))
    }
    const vertex=(v,i)=>v.fromBufferAttribute(p,idx?idx.getX(i):i).applyMatrix4(mesh.matrixWorld)
    for(let i=0,n=idx?.count??p.count;i<n;i+=3){
      if(i&&i%6144===0)yield
      // Vertical walls are already in Building. Index only projecting faces
      // of the high-detail batches, avoiding millions of glazing edges.
      if(roof&&upright&&(idx?projected(idx.getX(i),idx.getX(i+1),idx.getX(i+2)):projected(i,i+1,i+2))<.04)continue
      vertex(a,i);vertex(b,i+1);vertex(c,i+2)
      if(roof&&!upright&&Math.abs((b.x-a.x)*(c.z-a.z)-(b.z-a.z)*(c.x-a.x))<.04)continue
      const x1=cell(Math.max(a.x,b.x,c.x)),z1=cell(Math.max(a.z,b.z,c.z))
      for(let x=cell(Math.min(a.x,b.x,c.x));x<=x1;x++){
        for(let z=cell(Math.min(a.z,b.z,c.z));z<=z1;z++){
          const id=key(x,z)
          let chunk=local.get(id)
          if(!chunk){
            if(!bins.has(id))bins.set(id,[])
            chunk={mesh,vertex,list:[],lo:Infinity,hi:-Infinity}
            local.set(id,chunk)
            bins.get(id).push(chunk)
          }
          chunk.lo=Math.min(chunk.lo,a.y,b.y,c.y)
          chunk.hi=Math.max(chunk.hi,a.y,b.y,c.y)
          chunk.list.push(i)
        }
      }
    }
  }
  function cast(ray,tip,limit){
    const o=ray.origin
    const x1=cell(Math.max(o.x,tip.x)),z1=cell(Math.max(o.z,tip.z))
    for(let x=cell(Math.min(o.x,tip.x));x<=x1;x++)for(let z=cell(Math.min(o.z,tip.z));z<=z1;z++){
      const entries=bins.get(key(x,z))
      if(!entries)continue
      for(const {mesh,vertex,list,lo,hi} of entries){
        if(lo>Math.max(o.y,tip.y)||hi<Math.min(o.y,tip.y))continue
        // Ultra substitutes instanced trees for the original proxy meshes.
        if(!mesh.visible&&!canopy.has(mesh.userData.layer))continue
        for(const i of list){
          vertex(a,i);vertex(b,i+1);vertex(c,i+2)
          if(ray.intersectTriangle(a,b,c,false,hit))limit=Math.min(limit,o.distanceTo(hit))
        }
      }
    }
    return limit
  }
  return {insert,cast}
}

function* populate(city,objects){
  for(const obj of objects.values()){
    if(obj.userData.kind==='Building'||cover.has(obj.userData.layer)||overhang.has(obj.userData.layer)){
      yield*city.insert(obj)
      yield
    }
  }
}

// Keep the synchronous entry for numerical tests. On the map no single
// idle callback should build the entire city and all its overhangs.
export function streetCamera(sim,viewHeight,cam,objects,getBridge){
  const city=obstacles(),scan=populate(city,objects)
  while(!scan.next().done){}
  return rig(sim,viewHeight,cam,city,getBridge)
}
export async function prepareStreetCamera(sim,viewHeight,cam,objects,getBridge,pause){
  const city=obstacles(),scan=populate(city,objects)
  let deadline=performance.now()+4
  while(!scan.next().done){
    if(performance.now()<deadline)continue
    await pause()
    deadline=performance.now()+4
  }
  return rig(sim,viewHeight,cam,city,getBridge)
}

function rig(sim,viewHeight,cam,city,getBridge){
  const {state}=sim
  const target=new Vector3(),tip=new Vector3(),ray=new Ray()
  const result={hide:false,distance:0,back:0}
  let bridge,overpass,arm,ground,lastY,dx=0,dy=0
  let activeBridge=false

  function reset(){
    arm=ground=lastY=undefined
    result.hide=false
    dx=dy=0
  }
  function drag(x,y,touch=false){
    const gain=touch?.00365:.00315
    dx=MathUtils.clamp(dx-x*gain,-1.2,1.2)
    dy=MathUtils.clamp(dy+y*gain*.78,-.72,.72)
  }
  function turn(dt){
    const f=1-Math.exp(-24*dt)
    state.heading+=f*dx
    state.tilt=MathUtils.clamp(state.tilt+f*dy,-.86,1.18)
    dx*=1-f
    dy*=1-f
  }

  function prepareBridge(){
    const group=getBridge?.()?.group
    const shown=!!group?.visible
    if(activeBridge!==shown||shown&&group!==bridge)guide=clearancePath(cast)
    activeBridge=shown
    if(shown&&group!==bridge){
      bridge=group
      overpass=obstacles()
      // Never index the changing bolt/detail groups, transparent acoustic
      // sheets or overhead lattice. The permanent underside blocks the view.
      group.traverseVisible(m=>{
        if(!m.isMesh||m.userData.detail||m.material.transparent)return
        const k=m.userData.category
        if(k==='Deck'&&!/^Galhyeon_(7|64|88|118)$/.test(m.material.name))return
        if(k==='canopy'||k==='Bank')return
        const scan=overpass.insert(m)
        while(!scan.next().done){}
      })
    }
    return group
  }

  function cast(ray,tip,limit){
    const hit=city.cast(ray,tip,limit)
    return activeBridge?overpass.cast(ray,tip,hit):hit
  }
  let guide=clearancePath(cast)
  function flight(walk,foot,position,lift,retreat){
    guide(walk,foot,position,lift,retreat)
  }
  function update(dt,elapsed,first,immersive){
    const {x,y,z,rise,heading,tilt,speed}=state
    const ux=Math.sin(heading),uy=Math.cos(heading)
    const floor=z-rise
    const step=Math.max(0,Math.min(dt,.1))
    ground=ground===undefined||Math.abs(ground-floor)>.45?floor:MathUtils.damp(ground,floor,21,step)
    const base=ground+.71*rise
    prepareBridge()
    const max=immersive?3.95:4.55
    let limit=first?0:sim.cameraDistance(max)
    const cos=Math.cos(tilt),sin=Math.sin(tilt)
    // Probe the proposed lens position, including the path between the
    // shoulder and camera. Clamp short immediately, ease out only once clear.
    if(limit>0){
      const back=limit*cos
      const eye=Math.max(base+1.86-limit*sin,viewHeight(x-ux*back,y-uy*back)+.42)
      tip.set(x-ux*back,eye,-y+uy*back)
      ray.origin.set(x,base+1.86,-y)
      ray.direction.subVectors(tip,ray.origin)
      const length=ray.direction.length()
      ray.direction.normalize()
      let hit=cast(ray,tip,length)
      // Check the near plane, not just its centre line. The horizontal
      // aperture increases on a wide screen; protect both outer edges.
      const margin=MathUtils.clamp(.035+cam.near*Math.tan(cam.fov*Math.PI/360)*cam.aspect,.10,.27)
      for(const side of [-margin,margin]){
        ray.origin.set(x+uy*side,base+1.86,-y+ux*side)
        tip.copy(ray.origin).addScaledVector(ray.direction,length)
        hit=cast(ray,tip,hit)
      }
      if(hit<length)limit*=Math.max(0,hit-.22)/length
    }
    arm=arm===undefined||limit<arm?limit:MathUtils.damp(arm,limit,7.8,step)
    const hide=arm<(result.hide?1.27:1.13)
    const back=hide?0:arm*cos
    const bob=Math.sin(state.distance*9.2)*Math.min(speed*.005,.014)
    const yMin=viewHeight(x-ux*back,y-uy*back)+.42
    let lens=hide?base+1.64+bob:base+1.86-arm*sin
    // A rise in the ground between the avatar and the lens also matters.
    if(!hide)for(let i=1;i<6;i++){
      const t=i/6
      const h=viewHeight(x-ux*back*t,y-uy*back*t)+.22
      lens=Math.max(lens,base+1.59+(h-base-1.59)/t)
    }
    lens=Math.max(lens,yMin)
    if(lastY!==undefined&&!hide&&lens<lastY&&state.grounded&&arm>=max-.001){
      lens=Math.min(lens+.15,MathUtils.damp(lastY,lens,23,step))
    }
    lastY=lens
    cam.position.set(x-ux*back,lens,-y+uy*back)
    target.set(x+ux*9,base+(hide?1.64:1.52)+Math.tan(tilt)*9,-y-uy*9)
    cam.lookAt(target)
    result.hide=hide
    result.distance=arm
    result.back=back
    return result
  }
  return {update,reset,drag,turn,prepareBridge,flight}
}
