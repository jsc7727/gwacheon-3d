// Run without Vite or WebGL. Exercise the exact three batches per citizen
// and inspect their joint texture through the material's real compile hook.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {createCrowd} from './crowd.js'
import {appearance} from './appearance.js'
import {joints} from './geometry.js'
import {citizenGait} from './gait.js'

const bytes=readFileSync(new URL('../../../packages/assets/Walker.glb',import.meta.url))
const {scene:source}=await new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'')
const rig=source.clone(true)
const forms=[]
rig.traverse(o=>{if(o.isMesh&&o.name.endsWith('Form'))forms.push(o)})
assert.equal(forms.length,13)
assert.deepEqual(new Set(forms.map(o=>o.parent.name)),new Set(joints))
for(const o of forms)o.removeFromParent()
const reference=rig.clone(true),pose=citizenGait(reference)
const pivots=joints.map(n=>reference.getObjectByName(n))
const scene=new T.Scene(),capacity=14,crowd=createCrowd(scene,rig,capacity)
const close=(a,b,eps=1e-6)=>assert(Math.abs(a-b)<eps,a+' vs '+b)
const entries=Array.from({length:capacity},(_,i)=>({
  x:-350+13*i,y:6-.73*i,z:62.5+i,yaw:Math.PI*i/4,phase:i*.71-.4,
  look:appearance(0,i),fade:1-i/20,detail:i%2?.35:1
}))
// Two walkers can wear identical clothing but need distinct transforms.
entries.at(-1).look=entries[0].look
assert.equal(appearance(0,0),entries[0].look)
assert.equal(crowd.batches,0)
function submit(list){
  crowd.begin()
  assert.equal(crowd.count,0)
  assert.equal(crowd.add(entries[0],0),0)
  assert.equal(crowd.add({...entries[1],fade:0},1),0)
  for(const actor of list)assert.equal(crowd.add(actor,actor.detail),actor.detail)
  if(list.length===capacity)assert.equal(crowd.add(entries[0],1),0)
  crowd.end()
  assert.equal(crowd.count,list.length)
}
submit(entries)
assert.equal(crowd.batches,6+3+9)
assert.equal(scene.children.length,crowd.batches)
assert.equal(new Set(scene.children.map(m=>m.material)).size,1)
const shader={...T.ShaderLib.standard,uniforms:{}}
scene.children[0].material.onBeforeCompile(shader)
const texture=shader.uniforms.citizenPoses.value
assert(texture.isDataTexture&&texture.type===T.FloatType)
assert.equal(texture.magFilter,T.NearestFilter)
assert.equal(texture.minFilter,T.NearestFilter)
assert.equal(texture.flipY,false)
assert.equal(texture.image.width,59)
assert.equal(texture.image.height,capacity)
assert(shader.vertexShader.includes('jointPose(4*int(pivotDye.x))'))
assert(shader.vertexShader.includes('atPose(51+int(pivotDye.y))'))
assert(shader.vertexShader.includes('citizenFade=atPose(57).xy'))
assert(shader.fragmentShader.includes('pattern<citizenFade.x||pattern>=citizenFade.y'))
const table=texture.image.data
const size=texture.image.width*4
const geometryHashes=new Set(),matrix=new T.Matrix4(),v=new T.Vector3()
let total=0
for(const mesh of scene.children){
  const [,part,id]=mesh.name.split('-')
  const {position,normal,color,pivotDye:tag,citizenRow}=mesh.geometry.attributes
  const ix=mesh.geometry.index
  assert(mesh.isInstancedMesh&&mesh.visible&&!mesh.frustumCulled)
  assert(citizenRow.isInstancedBufferAttribute&&citizenRow.count===capacity)
  assert.equal(tag.itemSize,2)
  assert(!tag.normalized)
  assert.equal(tag.count,position.count)
  assert(ix.count>0&&ix.count%3===0&&ix.array.every(i=>i<position.count))
  const roles=new Set(),bones=new Set()
  for(let i=0;i<position.count;i++){
    const bone=tag.getX(i),role=tag.getY(i)
    assert(Number.isInteger(bone)&&bone>=0&&bone<13)
    assert(Number.isInteger(role)&&role>=0&&role<=5)
    bones.add(bone)
    roles.add(role)
    close(v.fromBufferAttribute(normal,i).length(),1,.002)
  }
  assert(position.array.every(Number.isFinite))
  assert(color.array.every(c=>c>=0&&c<=3.901))
  for(let i=0;i<ix.count;i+=3){
    const bone=tag.getX(ix.getX(i))
    assert(bone===tag.getX(ix.getX(i+1))&&bone===tag.getX(ix.getX(i+2)),'Triangle spans joints')
  }
  if(part==='body'){
    assert.deepEqual(roles,new Set([0,1,2,3,5]))
    assert.deepEqual(bones,new Set(joints.map((_,i)=>i).filter(i=>i!==2)))
  }else{
    assert.deepEqual(bones,new Set([2]))
    assert.deepEqual(roles,new Set(part==='face'?[0,5]:id==='2'?[0,3,4]:id==='7'?[3,4]:[4]))
  }
  geometryHashes.add(createHash('sha256').update(position.array).update(color.array).digest('hex'))
  total+=ix.count/3
}
assert.equal(geometryHashes.size,18,'Unexpected duplicate mesh')
function verify(list){
  const perRow=list.map(()=>new Set())
  for(const m of scene.children){
    assert.equal(m.visible,m.count>0)
    for(let i=0;i<m.count;i++){
      const j=m.geometry.attributes.citizenRow.getX(i)
      assert(Number.isInteger(j)&&j>=0&&j<list.length)
      const {look,x,y,z,yaw}=list[j]
      assert(!perRow[j].has(m.name))
      perRow[j].add(m.name)
      m.getMatrixAt(i,matrix)
      close(matrix.determinant(),look.scale**3)
      v.setFromMatrixPosition(matrix)
      close(v.x,x,.0001);close(v.y,y,.0001);close(v.z,z,.0001)
      v.set(0,0,-1).transformDirection(matrix)
      close(v.x,Math.sin(yaw));close(v.z,Math.cos(yaw));close(v.y,0)
    }
  }
  for(const [i,{look,phase,fade,detail}] of list.entries()){
    const off=i*size
    assert.deepEqual(perRow[i],new Set(['Citizen-body-'+look.style,'Citizen-face-'+look.face,'Citizen-hair-'+look.hair]))
    pose(phase,look.style,look.seed)
    reference.updateMatrixWorld(true)
    for(const [k,pivot] of pivots.entries()){
      matrix.fromArray(table,off+k*16)
      close(matrix.determinant(),1)
      pivot.matrixWorld.elements.forEach((v,a)=>close(matrix.elements[a],v))
    }
    for(const [slot,key] of ['jacket','trousers','detail','hairTint','hands'].entries()){
      look[key].toArray().forEach((c,a)=>{
        assert(c>=0&&c<=1)
        close(table[off+208+4*slot+a],c)
      })
    }
    close(table[off+228],fade*(1-detail))
    close(table[off+229],fade)
    close(table[off+232],pivots[3].rotation.x)
    close(table[off+233],pivots[4].rotation.x)
    assert.equal(table[off+234],look.style)
    const body=scene.getObjectByName('Citizen-body-'+look.style)
    const {position,pivotDye}=body.geometry.attributes
    const support=7+Math.floor(((phase/Math.PI)%2+2)%2)
    matrix.fromArray(table,off+16*support)
    let min=Infinity
    for(let k=0;k<position.count;k++)if(pivotDye.getX(k)===support){
      min=Math.min(min,v.fromBufferAttribute(position,k).applyMatrix4(matrix).y)
    }
    close(min,0,.001)
  }
}

verify(entries)
const paused=table.slice(),models=[...scene.children]
submit(entries)
assert.deepEqual(table,paused,'Stationary repeat drifted')
const reverse=[...entries].reverse()
submit(reverse)
verify(reverse)
for(let i=0;i<capacity;i++)assert.deepEqual(table.subarray(i*size,(i+1)*size),
  paused.subarray((capacity-i-1)*size,(capacity-i)*size))
for(const n of [8,1,0,capacity]){
  const subset=entries.slice(0,n)
  submit(subset)
  verify(subset)
  assert.equal(crowd.batches,models.length)
  assert(models.every((m,i)=>scene.children[i]===m))
}
assert(forms.every(m=>source.getObjectByName(m.name)?.visible))
// Recreate the mobile pool in a different order. Geometry is built lazily
// on first sight, potentially while its rig is posed quite differently.
const compactScene=new T.Scene(),compact=createCrowd(compactScene,reference,8)
for(const list of [reverse.slice(0,8),reverse.slice(8)]){
  compact.begin()
  for(const actor of list)assert.equal(compact.add(actor,actor.detail),actor.detail)
  if(list.length===8)assert.equal(compact.add(entries[0],1),0)
  compact.end()
  assert.equal(compact.count,list.length)
}
assert.equal(compact.batches,crowd.batches)
for(const m of compactScene.children){
  const other=scene.getObjectByName(m.name)
  assert.notEqual(m,other)
  for(const key of ['position','normal','color','pivotDye']){
    assert.deepEqual(m.geometry.attributes[key].array,other.geometry.attributes[key].array,m.name+' depends on order')
  }
}
console.log('Crowd: 6 outfits, 3 faces, 9 hairstyles, 13 pivots, dyes, fade, ground, heading and capacity checked',
  {distinctBatches:crowd.batches,uniqueTriangles:total})
