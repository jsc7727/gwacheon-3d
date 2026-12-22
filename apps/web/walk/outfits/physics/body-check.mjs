// Numerical checks against the production pivots, garments and motion.
// No renderer. Keep the source Walker and the citizens' mesh batches intact.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {outfit as denim} from '../denim.js'
import {outfit as cardigan} from '../cardigan.js'
import {outfit as rugby} from '../rugby.js'
import {citizenGait} from '../../../citizens/gait.js'
import {createBody} from './body.js'

const src=readFileSync(new URL('../../../../../packages/assets/Walker.glb',import.meta.url))
const {scene}=await new GLTFLoader().parseAsync(src.buffer.slice(src.byteOffset,src.byteOffset+src.byteLength),'')
const digest=root=>{
  const hash=createHash('sha256')
  root.traverse(o=>{
    if(o.userData.wear==='body')return
    hash.update(JSON.stringify([o.name,o.parent?.name,o.visible,o.position,o.quaternion,o.scale]))
    if(!o.isMesh)return
    for(const a of Object.values(o.geometry.attributes))hash.update(a.array)
    if(o.geometry.index)hash.update(o.geometry.index.array)
  })
  return hash.digest('hex')
}
const original=digest(scene)
const vector=new T.Vector3(),direction=new T.Vector3()
const line=new T.Raycaster()
const bothSides=new T.MeshBasicMaterial({side:T.DoubleSide})

// Probe outward through the outer garment. Use the complete silhouette
// because neighbouring hip and elbow panels overlap at moving joints.
function coverage(group,meshes,angleOffset){
  const clothes=[]
  group.traverseVisible(o=>{
    if(!o.isMesh||o.userData.wear==='body')return
    const probe=new T.Mesh(o.geometry,bothSides)
    probe.matrixWorld.copy(o.matrixWorld)
    clothes.push(probe)
  })
  const missing={}
  let count=0
  for(const mesh of meshes){
    const pos=mesh.geometry.attributes.position
    for(let i=0;i<pos.count-2;i++){
      vector.fromBufferAttribute(pos,i).applyMatrix4(mesh.matrixWorld)
      // Avoid casting exactly along the 0/2pi UV seam.
      const angle=(i%16)*Math.PI/8+angleOffset
      direction.set(Math.cos(angle),0,Math.sin(angle)).transformDirection(mesh.matrixWorld)
      line.set(vector,direction)
      line.far=.14
      if(!line.intersectObjects(clothes,false).length){
        const key=mesh.parent.name
        missing[key]=(missing[key]??0)+1
      }
      count++
    }
  }
  return {count,missing}
}
const ordered=[]
for(const [style,dress,label] of [['E',denim,'Denim'],['F',cardigan,'Cardigan'],['G',rugby,'Rugby']]){
  const root=new T.Group(),group=scene.clone(true)
  root.add(group)
  group.traverse(o=>{if(o.isMesh)o.visible=false})
  // Match the player fitting. The crowd's legacy tuck and hem deformation
  // are not used when separate body and cloth layers are present.
  dress(group,true)
  if(style==='F')group.scale.setScalar(.947)
  root.updateMatrixWorld(true)
  const before=digest(group)
  const {update,capsules,meshes}=createBody(group,style)
  assert.equal(before,digest(group),'Changed source garment or joint')
  root.updateMatrixWorld(true)
  assert.equal(update(),capsules)
  assert.equal(meshes.length,10)
  assert.equal(capsules.length,19)
  const order=capsules.map(c=>c.part)
  if(ordered.length)assert.deepEqual(order,ordered)
  else ordered.push(...order)
  assert.deepEqual(new Set(order),new Set(meshes.map(m=>m.parent.name)))
  let triangles=0
  for(const mesh of meshes){
    const {geometry:g,material:m}=mesh
    assert.equal(mesh.userData.wear,'body')
    assert.equal(mesh.parent.name,mesh.userData.part)
    assert(mesh.name.startsWith(label+'_'))
    assert(m.isMeshStandardMaterial&&m.vertexColors&&!m.transparent&&m.opacity===1)
    assert(mesh.castShadow&&mesh.receiveShadow&&mesh.visible)
    const {position,color,normal}=g.attributes
    for(const attr of [position,color,normal]){
      assert.equal(attr.count,position.count)
      assert(attr.array.every(Number.isFinite))
    }
    const centre=new T.Vector3()
    for(let i=0;i<position.count;i++){
      assert(Math.abs(vector.fromBufferAttribute(normal,i).length()-1)<1e-5)
      centre.add(vector.fromBufferAttribute(position,i))
    }
    centre.divideScalar(position.count)
    assert(g.index.array.every(i=>i<position.count))
    for(let i=0;i<g.index.count;i+=3){
      const tri=new T.Triangle().setFromAttributeAndIndices(position,g.index.getX(i),g.index.getX(i+1),g.index.getX(i+2))
      assert(tri.getArea()>1e-9)
      assert(tri.getMidpoint(vector).sub(centre).dot(tri.getNormal(direction))>0)
    }
    triangles+=g.index.count/3
  }
  const samples=coverage(group,meshes,.0001)
  assert.deepEqual(samples.missing,{},style+' exposed at rest')
  const expected=capsules.map(c=>{
    const joint=group.getObjectByName(c.part)
    const matrix=new T.Matrix4().copy(joint.matrixWorld).invert().multiply(group.matrixWorld)
    return {c,joint,a:c.a,b:c.b,r:c.radius,bindA:c.a.clone().applyMatrix4(matrix),bindB:c.b.clone().applyMatrix4(matrix)}
  })
  const pose=citizenGait(group),frames=100
  const phases=['E','F','G'].indexOf(style)
  for(let i=0;i<frames;i++){
    root.position.set(350,-23,140)
    root.rotation.y=i*.02
    group.position.set(-111+i*.13,5,120)
    group.rotation.y=-i*.15
    pose(i*Math.PI/15,phases,.59,1,i<81?'walk':i<91?'wait':'sit')
    root.updateMatrixWorld(true)
    assert.equal(update(),capsules)
    if(i===12){
      const moving=coverage(group,meshes,-.0001)
      assert.deepEqual(moving.missing,{},style+' exposed while walking')
      samples.count+=moving.count
    }
    for(const [k,{c,joint,a,b,r,bindA,bindB}] of expected.entries()){
      assert.equal(capsules[k],c)
      assert.equal(c.a,a)
      assert.equal(c.b,b)
      assert(c.radius===r&&r>.01&&r<.11)
      assert(Math.abs(a.distanceTo(b)-bindA.distanceTo(bindB))<1e-10)
      const toRoot=new T.Matrix4()
      for(let p=joint;p!==group;p=p.parent)toRoot.premultiply(p.matrix)
      assert(vector.copy(bindA).applyMatrix4(toRoot).distanceTo(a)<1e-10)
      assert(vector.copy(bindB).applyMatrix4(toRoot).distanceTo(b)<1e-10)
    }
  }
  console.log(style,{frames,triangles,capsules:capsules.length,probes:samples.count,missing:samples.missing})
}
assert.equal(original,digest(scene))
