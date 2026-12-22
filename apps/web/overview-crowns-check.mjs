// Decode just the Canopy meshopt views in the current city GLB.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {openSync,readSync,closeSync} from 'node:fs'
import * as T from 'three'
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js'
import {crownModel,overviewCrowns} from './overview-crowns.js'

await MeshoptDecoder.ready
function forest(){
  const fd=openSync(new URL('../../packages/assets/dist/city.glb',import.meta.url),'r')
  try{
    function read(offset,n){
      const b=Buffer.alloc(n)
      assert.equal(readSync(fd,b,0,n,offset),n)
      return b
    }
    const header=read(0,20),size=header.readUInt32LE(12)
    assert.equal(header.toString('ascii',0,4),'glTF')
    const doc=JSON.parse(read(20,size)),blocks=new Map(),objects=new Map()
    function attr(id){
      const a=doc.accessors[id],view=doc.bufferViews[a.bufferView]
      const ext=view.extensions.EXT_meshopt_compression
      if(!blocks.has(view)){
        const bytes=new Uint8Array(ext.count*ext.byteStride)
        MeshoptDecoder.decodeGltfBuffer(bytes,ext.count,ext.byteStride,
          read(28+size+ext.byteOffset,ext.byteLength),ext.mode,ext.filter)
        blocks.set(view,bytes.buffer)
      }
      const Type={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType]
      const width={SCALAR:1,VEC3:3}[a.type]
      assert.equal(ext.byteStride,width*Type.BYTES_PER_ELEMENT)
      return new T.BufferAttribute(new Type(blocks.get(view),a.byteOffset??0,a.count*width),width)
    }
    for(const node of doc.nodes.filter(n=>n.extras?.layer==='Canopy')){
      assert(!node.matrix&&!node.rotation&&!node.scale&&!node.translation)
      const [p]=doc.meshes[node.mesh].primitives
      const mesh=new T.Mesh(new T.BufferGeometry().setIndex(attr(p.indices)).setAttribute('position',attr(p.attributes.POSITION)))
      mesh.name=node.name
      mesh.userData=node.extras
      objects.set(node.name,mesh)
    }
    return objects
  }finally{closeSync(fd)}
}
const objects=forest()
function digest(){
  const hash=createHash('sha256')
  for(const {geometry:g} of objects.values())hash.update(g.index.array).update(g.attributes.position.array)
  return hash.digest('hex')
}
const before=digest()
assert.equal(overviewCrowns(new Map()),null)
const start=performance.now()
const {originals,group}=overviewCrowns(objects)
const elapsed=performance.now()-start
assert.equal(before,digest())
assert.equal(originals.length,objects.size)
assert(originals.every(m=>m.visible&&!m.parent&&objects.get(m.name)===m))
const [core,spray]=group.children
assert.equal(group.children.length,2)
const count=originals.reduce((n,m)=>n+m.geometry.index.count/60,0)
assert.equal(core.count,count)
assert.equal(spray.count,count*10)
const triangles=group.children.reduce((n,o)=>n+o.count*o.geometry.index.count/3,0)
assert(triangles<=800000)
const matrix=new T.Matrix4()
const point=(attr,i)=>new T.Vector3().fromBufferAttribute(attr,i)
let tree=0,maxError=0
for(const {geometry:g} of originals){
  for(let i=0;i<g.index.count;i+=60){
    const unique=new Map()
    for(let j=i;j<i+60;j++){
      const v=point(g.attributes.position,g.index.getX(j))
      unique.set(v.toArray().join(),v)
    }
    const points=[...unique.values()].sort((a,b)=>a.y-b.y)
    assert.equal(points.length,12)
    const root=points[0],apex=points.at(-1)
    const radius=Math.max(...points.map(v=>Math.hypot(v.x-root.x,v.z-root.z)))
    const samples=[]
    function project(mesh,index){
      mesh.getMatrixAt(index,matrix)
      assert(matrix.determinant()>0)
      const p=mesh.geometry.attributes.position
      for(let k=0;k<p.count;k++){
        const v=point(p,k).applyMatrix4(matrix)
        assert(v.y>=root.y-.0002&&v.y<=apex.y+.0002,'Outside source heights')
        assert(Math.hypot(v.x-root.x,v.z-root.z)<=radius+.0002,'Crown expanded')
        samples.push(v)
      }
    }
    project(core,tree)
    for(let k=0;k<10;k++)project(spray,tree*10+k)
    // All original GLB points, including the shifted apex and the ten ring
    // samples, must still be represented in the new world-space surface.
    for(const p of points){
      let distance=Infinity
      for(const v of samples)distance=Math.min(distance,p.distanceTo(v))
      maxError=Math.max(maxError,distance)
    }
    tree++
  }
}
assert(maxError<.0002,'Missing source points, maximum gap '+maxError)
const {geometry,material}=crownModel()
geometry.computeBoundingBox()
assert.equal(geometry.boundingBox.min.y,0)
assert.equal(geometry.boundingBox.max.y,1)
assert.equal(geometry.index.count/3,triangles/count)
const shader={...T.ShaderLib.lambert}
material.onBeforeCompile(shader)
assert(shader.vertexShader.includes('instanceMatrix*treeLocal')&&shader.fragmentShader.includes('leafGrain(pt'))
for(const mesh of group.children){
  assert(mesh.isInstancedMesh&&mesh.castShadow&&mesh.receiveShadow)
  const hits=[]
  mesh.raycast(new T.Raycaster(),hits)
  assert.deepEqual(hits,[])
}
objects.get('Canopy_Leaf0').geometry.index.array[0]=objects.get('Canopy_Leaf0').geometry.index.array[1]
assert.equal(overviewCrowns(objects),null,'Broken source ordering should retain original batches')
console.log('Overview crowns:',{count,triangles,maxGapM:maxError,createMs:Math.round(elapsed)})
