// Node-only gait tests on the actual unmodified Walker clone.
import assert from 'node:assert/strict'
import {readFileSync,openSync,readSync,closeSync} from 'node:fs'
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {citizenGait} from './gait.js'
import {fit} from '../walk/outfits/casual.js'
import {seatedVisitor} from './seat.js'
import {citizenGeometry,joints as order} from './geometry.js'
import {footfall} from '../walk/surface.js'
import {dayPattern} from '../day-pattern.js'

const bytes=readFileSync(new URL('../../../packages/assets/Walker.glb',import.meta.url))
const {scene}=await new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'')
const rig=scene.clone(true),forms=[]
rig.traverse(o=>{if(o.isMesh)forms.push(o)})
const joints=forms.map(o=>o.parent)
assert.equal(new Set(joints).size,13)
for(const o of forms)o.removeFromParent()
const joint=name=>rig.getObjectByName(name)
const rest=joints.map(o=>o.position.clone())
const feet=[joint('ShoeL'),joint('ShoeR')]
const root=joint('Hips')
const close=(a,b)=>assert(Math.abs(a-b)<1e-6,a+' vs '+b)
const pose=citizenGait(rig)
const sample=()=>joints.flatMap(o=>[...o.position.toArray(),...o.quaternion.toArray()])
const v=new T.Vector3(),up=new T.Vector3(0,1,0)
let maxSlip=0,maxStep=0,poses=0
const count=120
for(let style=0;style<6;style++)for(const seed of [0,.5,1]){
  let last
  for(let j=0;j<=count*2;j++){
    const phase=j*Math.PI/count
    pose(phase,style,seed)
    rig.updateMatrixWorld(true)
    const active=Math.floor(j/count)%2
    for(let i=0;i<2;i++){
      const shoe=feet[i]
      const anchor=v.setFromMatrixPosition(shoe.matrixWorld)
      close(anchor.x,rest[joints.indexOf(joint(i?'ThighR':'ThighL'))].x)
      if(active===i){
        close(anchor.y,.093)
        const expected=.63*(j/count%1-.5)
        maxSlip=Math.max(maxSlip,Math.abs(anchor.z-expected))
        close(anchor.z,expected)
        close(shoe.getWorldQuaternion(new T.Quaternion()).angleTo(new T.Quaternion()),0)
        close(v.copy(up).applyQuaternion(shoe.getWorldQuaternion(new T.Quaternion())).y,1)
      }
      for(const toe of [-.21,.09]){
        const y=v.set(0,-.093,toe).applyMatrix4(shoe.matrixWorld).y
        assert(y>=-1e-6)
        if(active!==i&&j%count===count/2)assert(y>.08)
      }
    }
    if(style===1){
      const palm=v.set(0,-.321,-.013).applyMatrix4(joint('LowerR').matrixWorld)
      joint('Spine').worldToLocal(palm)
      close(palm.distanceTo(new T.Vector3(.125,.342,-.158)),0)
    }
    for(const [i,o] of joints.entries()){
      if(o!==root)assert(o.position.equals(rest[i]))
      close(o.quaternion.length(),1)
      assert(o.matrixWorld.elements.every(Number.isFinite))
      if(last)maxStep=Math.max(maxStep,last[i].angleTo(o.quaternion))
    }
    last=joints.map(o=>o.quaternion.clone())
    poses++
  }
  // Switching a pooled rig from another outfit cannot accumulate prior rotations.
  pose(-.4,style,seed)
  const first=sample()
  pose(3.2,(style+1)%6,1-seed)
  pose(-.4,style,seed)
  assert.deepEqual(sample(),first)
  pose(2*Math.PI-.4,style,seed)
  sample().forEach((x,i)=>close(x,first[i]))
}
assert(maxStep<.075,'Angular discontinuity '+maxStep)
// All stops plant both soles. A path beside a bench is not a verified seat.
const stops=['signal','bus','visit','wait','rest','board','alight','sit']
let still=0
for(let style=0;style<6;style++)for(const seed of [0,.5,1]){
  for(const activity of stops){
    for(const phase of [-1.7,0,.94,4.31]){
      pose(phase,style,seed,0,activity)
      rig.updateMatrixWorld(true)
      const seated=activity==='sit'
      assert(seated?root.position.y<.56:root.position.y>.9)
      for(const [i,shoe] of feet.entries()){
        const leg=joint(i?'ShinR':'ShinL').getWorldPosition(new T.Vector3())
        const ankle=shoe.getWorldPosition(new T.Vector3())
        for(const toe of [-.21,.09])close(v.set(0,-.093,toe).applyMatrix4(shoe.matrixWorld).y,0)
        if(seated){
          assert(Math.abs(root.position.y-leg.y)<.05&&leg.z<-.414,'Thigh should be nearly horizontal')
          assert(leg.y>ankle.y+.413&&ankle.z<-.44,'Feet should be below and slightly ahead of the knees')
        }else assert(Math.abs(ankle.z)<.06,'Idle stride not closed')
      }
      const expected=sample()
      pose(phase+.78,(style+1)%6,.26)
      pose(phase,style,seed,1,activity)
      assert.deepEqual(sample(),expected,'State leaked into '+activity)
      still++
    }
  }
  for(const phase of [.2,1.2,3.5,5.1]){
    let previous
    for(let k=0;k<=24;k++){
      pose(phase,style,seed,k/24)
      rig.updateMatrixWorld(true)
      const supported=feet[Math.floor(phase/Math.PI)]
      close(v.set(0,-.093,0).applyMatrix4(supported.matrixWorld).y,0)
      for(const [i,o] of joints.entries()){
        close(o.quaternion.length(),1)
        if(previous)assert(previous[i].angleTo(o.quaternion)<.12,'Start/stop rotation jumped')
      }
      previous=joints.map(o=>o.quaternion.clone())
    }
  }
}
const members=[]
rig.traverse(o=>members.push(o))
assert.equal(members.length,14)
assert(!members.some(o=>o.isMesh))
// Real outfit helpers may deform a hem in updateMatrixWorld. Retain the
// original draw topology and keep the actual footwear above the ground.
for(const [style,code] of ['E','F','G'].entries()){
  const group=scene.clone(true)
  forms.forEach(m=>group.getObjectByName(m.name).removeFromParent())
  fit({group,pose(){}},code)
  const animate=citizenGait(group),topology=new Map()
  group.traverse(o=>{
    if(o.isMesh)topology.set(o,o.geometry.index?.count??o.geometry.attributes.position.count)
  })
  for(let i=0;i<32+stops.length;i++){
    const activity=stops[i-32]
    animate(i*Math.PI/16,style,.4,activity?0:1,activity)
    group.updateMatrixWorld(true)
    let visible=0
    const soles={ShoeL:Infinity,ShoeR:Infinity}
    group.traverseVisible(o=>{
      if(!o.isMesh)return
      visible++
      const p=o.geometry.attributes.position
      assert.equal(topology.get(o),o.geometry.index?.count??p.count)
      const name=o.parent.name
      if(!(name in soles))return
      for(let k=0;k<p.count;k++){
        soles[name]=Math.min(soles[name],v.fromBufferAttribute(p,k).applyMatrix4(o.matrixWorld).y)
      }
    })
    assert.equal(visible,topology.size)
    assert(Math.abs(Math.min(soles.ShoeL,soles.ShoeR))<.001)
    assert(Math.abs(soles[i<16?'ShoeL':'ShoeR'])<.001)
    if(activity)assert(Math.abs(soles.ShoeL)<.001&&Math.abs(soles.ShoeR)<.001)
  }
}
rig.position.set(120,-.2,-23)
rig.rotation.y=.66
rig.scale.setScalar(.92)
const transform=[...rig.position.toArray(),...rig.quaternion.toArray(),...rig.scale.toArray()]
pose(.16,0,.7)
assert.deepEqual([...rig.position.toArray(),...rig.quaternion.toArray(),...rig.scale.toArray()],transform)
for(const m of forms)assert(scene.getObjectByName(m.name)?.visible)
console.log('Citizen gait: six outfits, 13 pivots, fixed contact, standing and sitting with no extra geometry',{poses,still,maxSlip,maxStep})

// Read just this bench and the plaza below the shoes from the master GLB.
function benchScene(){
  const file=openSync(new URL('../../../packages/assets/Gwacheon.glb',import.meta.url),'r')
  try{
    function read(at,size){
      const b=Buffer.alloc(size)
      assert.equal(readSync(file,b,0,size,at),size)
      return b
    }
    const len=read(12,4).readUInt32LE(),doc=JSON.parse(read(20,len))
    function attr(id){
      const a=doc.accessors[id],buffer=doc.bufferViews[a.bufferView]
      const Type={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType]
      const width={SCALAR:1,VEC3:3}[a.type],stride=width*Type.BYTES_PER_ELEMENT
      assert.equal(buffer.byteStride??stride,stride)
      const bytes=read(28+len+(buffer.byteOffset??0)+(a.byteOffset??0),stride*a.count)
      return new T.BufferAttribute(new Type(bytes.buffer,bytes.byteOffset,a.count*width),width)
    }
    return new Map(['B_13192_Detail_Bark','B_13192_Detail_Earth','Garden_Plaza'].map(name=>{
      const node=doc.nodes.find(o=>o.name===name)
      assert(!node.rotation&&!node.scale&&!node.matrix)
      const [p]=doc.meshes[node.mesh].primitives
      const mesh=new T.Mesh(new T.BufferGeometry().setIndex(attr(p.indices)).setAttribute('position',attr(p.attributes.POSITION)))
      mesh.position.fromArray(node.translation??[0,0,0])
      mesh.userData=node.extras
      return [name,mesh]
    }))
  }finally{closeSync(file)}
}
const scenery=benchScene(),slats=scenery.get('B_13192_Detail_Bark')
const seat=new T.Box3().setFromObject(slats),back=new T.Box3().setFromObject(scenery.get('B_13192_Detail_Earth'))
const ground=footfall(scenery,()=>NaN)
const body=citizenGeometry(rig,'body',0)
const {position,pivotDye}=body.attributes
const nodes=order.map(joint)
const triangle=new T.Triangle()
const point=(id,out)=>out.fromBufferAttribute(position,id).applyMatrix4(nodes[pivotDye.getX(id)].matrixWorld)
for(const hour of [3,8,18,21])assert.equal(seatedVisitor(0,dayPattern(hour)).fade,0)
let minSeat=Infinity,footGap=0
for(let i=0;i<10;i++){
  const a=seatedVisitor(i*7.9,dayPattern(i%2?12:13))
  assert.equal(a.fade,1)
  assert.equal(a.look.style,0)
  assert.equal(a.look.scale,1)
  assert.equal(a.activity,'sitBench')
  rig.position.set(a.x,a.y,a.z)
  rig.rotation.y=a.yaw+Math.PI
  rig.scale.setScalar(a.look.scale)
  pose(a.phase,a.look.style,a.look.seed,a.walkWeight,a.activity)
  rig.updateMatrixWorld(true)
  for(const shoe of feet){
    const p=shoe.getWorldPosition(v)
    footGap=Math.max(footGap,Math.abs(p.y-.093-ground(p.x,-p.z)))
    assert(p.x>seat.max.x&&p.x-seat.max.x<.2)
  }
  for(let k=0;k<body.index.count;k+=3){
    point(body.index.getX(k),triangle.a)
    point(body.index.getX(k+1),triangle.b)
    point(body.index.getX(k+2),triangle.c)
    assert(!seat.intersectsTriangle(triangle)&&!back.intersectsTriangle(triangle),'Bench intrusion')
    const p=triangle.a
    if(p.x>seat.min.x&&p.x<seat.max.x&&p.z>seat.min.z&&p.z<seat.max.z)minSeat=Math.min(minSeat,p.y-seat.max.y)
  }
}
assert(minSeat>=0&&minSeat<.001&&footGap<.001)
console.log('Innosphere bench: ten seated poses, model gaps in metres',{minSeat,footGap})
