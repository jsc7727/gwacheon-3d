// Read just the Ground primitive from the map export. No renderer or network.
import assert from 'node:assert/strict'
import {openSync,readSync,closeSync} from 'node:fs'
import {createHash} from 'node:crypto'
import * as T from 'three'
import {overviewBase} from './overview-base.js'
import {footfall} from './walk/surface.js'

function readGround(){
  const fd=openSync(new URL('../../packages/assets/Gwacheon.glb',import.meta.url),'r')
  function read(offset,size){
    const bytes=Buffer.alloc(size)
    assert.equal(readSync(fd,bytes,0,size,offset),size)
    return bytes
  }
  try{
    const header=read(0,20),size=header.readUInt32LE(12)
    assert.equal(header.toString('ascii',0,4),'glTF')
    const doc=JSON.parse(read(20,size))
    const node=doc.nodes.find(n=>n.name==='Ground')
    assert(!['matrix','translation','rotation','scale'].some(k=>k in node))
    const [primitive]=doc.meshes[node.mesh].primitives
    function attribute(id){
      const a=doc.accessors[id],v=doc.bufferViews[a.bufferView]
      const Type={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType]
      const width={SCALAR:1,VEC3:3}[a.type],stride=width*Type.BYTES_PER_ELEMENT
      assert.equal(v.byteStride??stride,stride)
      const bytes=read(28+size+(v.byteOffset??0)+(a.byteOffset??0),a.count*stride)
      return new T.BufferAttribute(new Type(bytes.buffer,bytes.byteOffset,a.count*width),width)
    }
    const geometry=new T.BufferGeometry()
    geometry.setAttribute('position',attribute(primitive.attributes.POSITION))
    geometry.setIndex(attribute(primitive.indices))
    const mesh=new T.Mesh(geometry)
    mesh.name=node.name
    return mesh
  }finally{closeSync(fd)}
}

const ground=readGround(),source=ground.geometry
const digest=()=>createHash('sha256').update(source.attributes.position.array).update(source.index.array).digest('hex')
const before=digest()
const {min,max}=new T.Box3().setFromBufferAttribute(source.attributes.position)
const center=min.clone().lerp(max,.5)
const point=(g,i)=>new T.Vector3().fromBufferAttribute(g.attributes.position,g.index.getX(i))
const edge=(a,b)=>[a.toArray().join(),b.toArray().join()].sort().join('|')

// Test against actual triangle edges, independent of the sorted-vertex builder.
// Weld only equal XYZ positions so that UV seams do not interfere.
const rim=new Map()
for(let i=0;i<source.index.count;i+=3){
  const tri=[point(source,i),point(source,i+1),point(source,i+2)]
  for(let j=0;j<3;j++){
    const a=tri[j],b=tri[(j+1)%3]
    if(!['x','z'].some(k=>a[k]===b[k]&&(a[k]===min[k]||a[k]===max[k])))continue
    const key=edge(a,b)
    assert(!rim.has(key),'Duplicate terrain boundary '+key)
    rim.set(key,a.clone().lerp(b,.5))
  }
}
assert(rim.size>0)
const base=overviewBase(ground)
assert.equal(ground.geometry,source)
assert.equal(digest(),before)
assert.equal(ground.parent,null)
assert.equal(ground.children.length,0)
assert.deepEqual(ground.position.toArray(),[0,0,0])
const [sides,shadow]=base.children
const wall=sides.geometry, bottom=shadow.position.y
assert(bottom<min.y)
assert.equal(wall.index.count,6*rim.size)
const lower=p=>p.clone().setY(bottom)
const upperEdges=new Set(rim.keys()),lowerEdges=new Set(),seams=new Map()
for(let i=0;i<wall.index.count;i+=3){
  const tri=[point(wall,i),point(wall,i+1),point(wall,i+2)]
  const normal=T.Triangle.getNormal(...tri,new T.Vector3())
  assert(Math.abs(normal.y)<1e-6 && normal.dot(tri[0].clone().sub(center))>0,'Side must face outward')
  for(let j=0;j<3;j++){
    const a=tri[j],b=tri[(j+1)%3],key=edge(a,b)
    if(a.y!==bottom&&b.y!==bottom){
      assert(upperEdges.delete(key),'Unexpected or duplicated upper edge '+key)
      lowerEdges.add(edge(lower(a),lower(b)))
    }else seams.set(key,(seams.get(key)??0)+1)
  }
}
assert.equal(upperEdges.size,0,'Missing terrain spans')
assert.equal(lowerEdges.size,rim.size)
for(const [key,count] of seams){
  assert.equal(count,lowerEdges.delete(key)?1:2,'Gap or overlap at '+key)
}
assert.equal(lowerEdges.size,0,'Missing bottom spans')

// Both the side and the shadow would be pickable with Three's default raycast.
base.updateMatrixWorld(true)
function noPick(mesh,origin,direction){
  const ray=new T.Raycaster(origin,direction)
  const control=new T.Mesh(mesh.geometry,mesh.material)
  control.matrixWorld.copy(mesh.matrixWorld)
  assert(ray.intersectObject(control).length>0)
  assert.equal(ray.intersectObject(base,true).length,0)
}
noPick(sides,new T.Vector3(max.x+10,(bottom+min.y)/2,center.z),new T.Vector3(-1,0,0))
noPick(shadow,new T.Vector3(max.x+1,max.y,center.z),new T.Vector3(0,-1,0))

// Even if all display meshes are traversed, neither should become walkable.
const objects=new Map([[ground.name,ground]])
base.traverse(o=>{if(o.isMesh)objects.set(o.name||o.uuid,o)})
const fallback=()=>-Infinity
const height=footfall(objects,fallback)
for(const p of rim.values()){
  assert(Math.abs(height(p.x,-p.z)-p.y)<1e-5,'Walking grade changed at '+p.toArray())
  const outside=p.clone().lerp(center,-.001)
  assert.equal(height(outside.x,-outside.z),fallback())
}
console.log('Overview base:',rim.size,'terrain spans,',wall.index.count/3,'side triangles; closed seams, original geometry, picking and walking checked')
