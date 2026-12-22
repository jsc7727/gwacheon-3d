// Exercise all approved outfits together on independent clones of the real
// Blender rig. No canvas, mock textures, browser or renderer is required.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {fit} from './outfits/casual.js'

const bytes=readFileSync(new URL('../../../packages/assets/Walker.glb',import.meta.url))
const {scene:template}=await new GLTFLoader().parseAsync(
  bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'')
const forms=[]
template.traverse(o=>{if(o.isMesh)forms.push(o)})
assert.equal(forms.length,13)
for(const mesh of forms){
  assert.equal(mesh.name,mesh.parent.name+'Form')
  assert(mesh.visible&&mesh.material.transparent&&mesh.material.opacity<1)
}

// Three clones normally share the source geometry and material. A change to
// either can affect other actors even when the clone looks fine in isolation.
function sourceDigest(){
  const hash=createHash('sha256')
  template.traverse(o=>{
    hash.update(JSON.stringify([o.name,o.parent?.name,o.visible,o.position,o.quaternion,o.scale]))
    if(!o.isMesh)return
    hash.update(JSON.stringify(o.material.toJSON()))
    for(const a of Object.values(o.geometry.attributes))hash.update(a.array)
    if(o.geometry.index)hash.update(o.geometry.index.array)
  })
  return hash.digest('hex')
}
const before=sourceDigest()
const wardrobe=new Set(),actors=[]
const v=new T.Vector3()
for(const [style,label,scale] of [['E','Denim',1],['F','Cardigan',.947],['G','Rugby',1]]){
  const group=template.clone(true)
  const joint=name=>group.getObjectByName(name)
  const original=forms.map(m=>joint(m.name))
  const pivots=original.map(o=>o.parent)
  // Match the walker's extra depth-only siblings. A residual prepass would
  // punch holes in the new outfit even if the mist itself were hidden.
  const depth=new T.MeshBasicMaterial({colorWrite:false,transparent:true})
  const occluders=original.map(m=>{
    const mesh=new T.Mesh(m.geometry,depth)
    m.parent.add(mesh)
    return mesh
  })
  let posed=0
  const actor={group,pose(){posed++}}
  fit(actor,style)
  assert.equal(actor.group,group)
  assert(group.scale.equals(new T.Vector3(scale,scale,scale)))
  for(const o of [...original,...occluders])assert(!o.visible,style+' visible Walker form or prepass')
  for(const [i,pivot] of pivots.entries()){
    const source=forms[i].parent
    assert.equal(joint(source.name),pivot)
    assert.equal(pivot.parent.name,source.parent.name)
    assert(pivot.position.equals(source.position)&&pivot.quaternion.equals(source.quaternion)&&
      pivot.scale.equals(source.scale),style+' changed '+source.name+' rest transform')
  }
  assert.equal(sourceDigest(),before)

  group.updateMatrixWorld(true)
  const used=new Set(),bounds=new T.Box3(),soles=[new T.Box3(),new T.Box3()]
  const spine=createHash('sha256')
  let meshes=0,triangles=0
  group.traverseVisible(o=>{
    if(!o.isMesh)return
    const g=o.geometry,m=o.material
    assert(m.isMeshStandardMaterial&&!m.transparent&&m.opacity===1&&m.colorWrite&&m.depthWrite,o.name)
    assert(o.castShadow&&o.receiveShadow,o.name)
    const {position,normal,color,uv}=g.attributes
    assert(position.count>=3&&position.itemSize===3&&normal.itemSize===3&&color.itemSize===3)
    for(const a of Object.values(g.attributes)){
      assert.equal(a.count,position.count,o.name)
      assert(a.array.every(Number.isFinite),o.name+' invalid vertex data')
    }
    if(m.map){
      const {width,height,data}=m.map.image
      assert(m.map.isDataTexture&&uv?.itemSize===2&&width>0&&height>0)
      assert.equal(data.length,width*height*4)
    }
    const count=g.index?.count??position.count
    assert(count>0&&count%3===0)
    if(g.index)assert(g.index.array.every(i=>i>=0&&i<position.count),o.name+' index overflow')
    let parent=o.parent
    while(parent&&!pivots.includes(parent))parent=parent.parent
    assert(parent,o.name+' detached from rig')
    used.add(parent)
    if(parent.name==='Spine'){
      assert(o.name.startsWith(label+'_'),style+' wrong garment')
      spine.update(position.array).update(color.array)
    }
    const foot=parent.name==='ShoeL'?soles[0]:parent.name==='ShoeR'?soles[1]:null
    for(let i=0;i<position.count;i++){
      assert(Math.abs(v.fromBufferAttribute(normal,i).length()-1)<.002,o.name+' invalid normal')
      v.fromBufferAttribute(position,i).applyMatrix4(o.matrixWorld)
      bounds.expandByPoint(v)
      if(foot)foot.expandByPoint(v)
    }
    meshes++
    triangles+=count/3
  })
  assert.equal(used.size,pivots.length,style+' missing limb')
  for(const name of ['Face_Skin','Face_Eyes','Face_Catchlights','Hair-'+style])assert(joint(name)?.visible,name)
  if(style==='G')assert(joint('Cap-G')?.visible)
  for(const id of ['Face_Skin','Face_Eyes','Face_Catchlights','HairStyle-'+style]){
    assert(joint(id).scale.equals(new T.Vector3(.75,.75,.75)))
    assert(Math.abs(joint(id).position.y+.0155)<1e-6)
  }
  wardrobe.add(spine.digest('hex'))
  // Measure only the visible footwear, never a hidden GLB proxy or a shadow.
  for(const [i,sole] of soles.entries()){
    assert(Math.abs(sole.min.y)<.001,style+' sole height '+sole.min.y)
    assert(sole.getSize(v).z>.18&&v.x>.075)
    assert(sole.getCenter(v).x*(i===0?-1:1)>0)
  }
  assert(bounds.min.y>-.001&&bounds.max.y>1.6&&bounds.max.y<2)
  actor.pose(0,0,0,0,0,0,0)
  assert.equal(posed,1,style+' must call the original pose once')
  actors.push(actor)
  console.log(style,label,{meshes,triangles,soleGapMm:soles.map(b=>+Math.abs(1000*b.min.y).toFixed(3))})
}
assert.equal(wardrobe.size,actors.length,'Outfits must have distinct torso geometry or colours')
for(const {group} of actors){
  group.updateMatrixWorld(true)
  group.traverseVisible(o=>{
    assert(o.matrixWorld.elements.every(Number.isFinite),o.name)
    if(o.isMesh)assert(o.geometry.attributes.position.array.every(Number.isFinite),o.name)
  })
}
assert.equal(sourceDigest(),before,'A fitting changed the shared Walker template')
console.log('Three simultaneous Walker clones: original pivots, opaque garments, textures and bilateral ground contact checked')
