import {streetWind} from './wind.js'
import {MathUtils,Matrix4,Vector3} from 'three'
import {clothSolver} from './solver.js'
import {createBody} from './body.js'
import {createBags} from './bags.js'
import {cut,panel} from './pattern.js'
import {wardrobe} from './fabric.js'
import {bindFabric} from './surface.js'

const h=1/60
const {smoothstep,clamp}=MathUtils
// Work in the walker frame (Y up, -Z forward). Include actual acceleration
// of the gait and the post's offset from the root when the wearer turns.
function inertialLoad(group){
  const last=new Vector3(),velocity=new Vector3(),load=new Vector3()
  const current=new Vector3(),speed=new Vector3(),delta=new Vector3()
  function sample(local,dt,reset){
    current.copy(local).applyMatrix4(group.matrix)
    if(reset){
      velocity.set(0,0,0)
      load.set(0,-9.81,0)
    }else if(dt>.00001){
      speed.subVectors(current,last).multiplyScalar(1/dt)
      delta.subVectors(velocity,speed).multiplyScalar(1/dt)
      const yaw=group.rotation.y
      delta.applyAxisAngle(up,-yaw).clampLength(0,27)
      delta.y-=9.81
      load.lerp(delta,1-Math.exp(-21*dt))
      velocity.copy(speed)
    }
    last.copy(current)
    return load
  }
  return sample
}
const up=new Vector3(0,1,0),zero=new Vector3()
const distance=(v,i,j)=>Math.sqrt((v[i]-v[j])**2+(v[i+1]-v[j+1])**2+(v[i+2]-v[j+2])**2)

function garment(group,style,kind,side,inverse,body,bags){
  const spec=cut(style,kind,side),cage=panel(spec,group)
  const {base,end,n,triangles,pins,targets}=cage
  const top=kind==='top',trousers=kind==='pants'
  const material=wardrobe[style][trousers?'pants':'top']
  const skins=[]
  for(const bone of [base,end])if(bone)for(const mesh of bone.children){
    if(mesh.isMesh&&mesh.userData.wear===kind)skins.push(bindFabric(mesh,cage))
  }
  if(!skins.length)throw Error('Missing garment '+base.name)
  cage.update(inverse)
  const rest=targets.slice()
  const solver=clothSolver({positions:rest.slice(),triangles,pins,material,spacing:top?.062:.055})
  const field=new Float32Array(rest.length),compression=new Float32Array(pins.length)
  const baseline=new Float32Array(rest.length)
  const force=inertialLoad(group)
  const legs=['ThighL','ThighR'].map(name=>group.getObjectByName(name))
  const load=new Vector3()
  const edge=new Vector3()
  const local=new Matrix4()
  // Leave apertures for arms sewn into the yoke. The torso contacts
  // the moving arm below the armpit, not its own sewn shoulder.
  const arms=[]
  const moving=body.capsules.filter(c=>trousers?/^(Thigh|Shin|Hips)/.test(c.part):
    top?!c.part.startsWith('Shin'):!c.part.startsWith('Shin')&&!c.part.startsWith('Thigh'))
  const contacts=moving.map(c=>{
    if(!top||!c.part.startsWith('Upper'))return c
    const under={...c,a:new Vector3()}
    arms.push({under,c})
    return under
  }).concat(bags.capsules)
  const {positions,stats}=solver
  const longitudinal=new Float32Array(pins.length)
  for(let k=0;k<pins.length;k++){
    longitudinal[k]=1/distance(rest,k*3,(k<n?k+n:k-n)*3)
  }
  function update(dt,reset){
    cage.update(inverse)
    baseline.set(targets)
    if(top){
      // Budget extra fabric over the moving thigh before solving. An
      // otherwise pinned waist would trap the thigh inside the shirt.
      for(const {under,c} of arms)under.a.lerpVectors(c.a,c.b,.55)
      local.multiplyMatrices(inverse,base.matrixWorld)
      for(let k=0;k<targets.length;k+=3){
        const x=cage.local[k],y=cage.local[k+1],z=cage.local[k+2]
        if(y>=.116)continue
        const near=smoothstep(Math.abs(z),.025,.125),q=z<0?1:-1
        const mix=smoothstep(x,-.09,.09)
        const raise=smoothstep(q*legs[0].rotation.x,.025,1.15)*(1-mix)+smoothstep(q*legs[1].rotation.x,.025,1.15)*mix
        const t=raise*smoothstep(.116-y,0,.226)*(.32+.68*near)
        edge.set(x*.07*t,.107*t,-q*.068*t)
        const e=local.elements
        targets[k]+=e[0]*edge.x+e[4]*edge.y+e[8]*edge.z
        targets[k+1]+=e[1]*edge.x+e[5]*edge.y+e[9]*edge.z
        targets[k+2]+=e[2]*edge.x+e[6]*edge.y+e[10]*edge.z
      }
    }
    load.copy(force(cage.center,dt,reset))
    if(reset)solver.reset(targets)
  }
  const aero=new Vector3()
  const drag=(top?.42:trousers?.15:.31)/material.density
  function step(wind){
    aero.copy(load).addScaledVector(wind,drag)
    solver.step(h,targets,contacts,aero)
  }
  function render(){
    for(let i=0;i<field.length;i++)field[i]=positions[i]-baseline[i]
    for(let k=0;k<pins.length;k++){
      const i=k*3,j=(k<n?k+n:k-n)*3
      // In-plane shortening and changing curvature both cause buckling.
      const shrink=1-distance(positions,i,j)*longitudinal[k]
      const shear=distance(field,i,j)*longitudinal[k]
      compression[k]=(1-pins[k])*Math.min(.0042,.021*Math.max(0,shrink)+.008*shear)
    }
    for(const skin of skins)skin.deform(group.matrixWorld,field,compression)
  }
  function clear(){for(const skin of skins)skin.reset()}
  return {kind,side,material,update,step,render,clear,stats,positions,targets,compression,skins,contacts,pins,triangles}
}

export function dressPhysics(group,style){
  group.updateMatrixWorld(true)
  const body=createBody(group,style)
  const bags=createBags(group,style)
  const inverse=new Matrix4().copy(group.matrixWorld).invert()
  const panels=[['top'],['pants','L'],['pants','R'],['sleeve','L'],['sleeve','R']].map(
    ([kind,side])=>garment(group,style,kind,side,inverse,body,bags))
  const load=inertialLoad(group),previous=new Vector3()
  const wind=streetWind(group),packLoad=new Vector3()
  const liners=panels.filter(p=>p.kind==='top'||p.kind==='sleeve'&&p.side==='R')
  let accumulator=0,sinceSample=0,fresh=true,enabled=true
  function reset(){
    fresh=true
    accumulator=sinceSample=0
    bags.reset()
    for(const item of panels)item.clear()
  }
  function pose(dt){
    if(!enabled)return
    const restart=fresh||!Number.isFinite(dt)||dt<0||dt>.18||group.position.distanceToSquared(previous)>.81
    // A 120 Hz display can present a new skeleton transform without a new
    // solver step. Keep its elapsed time for the next acceleration sample.
    if(restart){
      accumulator=h
      sinceSample=0
      fresh=false
      wind.reset()
    }else{
      accumulator+=clamp(dt,0,h*4)
      sinceSample+=dt
      if(accumulator<h-1e-9)return
    }
    previous.copy(group.position)
    group.updateMatrixWorld(true)
    inverse.copy(group.matrixWorld).invert()
    body.update()
    if(restart)bags.reset()
    const acceleration=load(zero,sinceSample,restart)
    for(const p of panels)p.update(sinceSample,restart)
    sinceSample=0
    while(accumulator>=h-1e-9){
      const pressure=wind.advance(h)
      packLoad.copy(acceleration).addScaledVector(pressure,style==='F'?.105:.042)
      bags.step(h,packLoad,body.capsules,liners)
      for(const p of panels)p.step(pressure)
      accumulator-=h
    }
    for(const p of panels)p.render()
  }
  return {panels,body,bags,pose,reset,setWeather:wind.setWeather,get enabled(){return enabled},
    set enabled(value){if(enabled!==!!value){enabled=!!value;reset()}}}
}
