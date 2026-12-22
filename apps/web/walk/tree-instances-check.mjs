// Check the actual transforms against the prior full sort. Synthetic points
// here stress dense woodland and do not enter the map or its inventory.
import assert from 'node:assert/strict'
import * as T from 'three'
import {treeInstances} from './tree-instances.js'

const sites=Array.from({length:6085},(_,i)=>({
  x:850*Math.sin(i*9.47),y:761*Math.cos(i*.38),z:i*.006,scale:1+.35*Math.sin(i*.67)
}))
const batch=n=>new T.InstancedMesh(new T.PlaneGeometry(),new T.MeshBasicMaterial(),n)
const meshes=[batch(32),batch(320),batch(sites.length)]
const place=treeInstances(sites,...meshes)
const pose=new T.Object3D(),tint=new T.Color()
function reference(x,y){
  const count=[0,0,0]
  const active=sites.filter(p=>(p.d=Math.hypot(x-p.x,y-p.y))<850).sort((a,b)=>a.d-b.d)
  for(const p of active){
    const k=p.d<52&&count[0]<32?0:p.d<132&&count[1]<320?1:2
    pose.position.set(p.x,p.z,-p.y)
    pose.rotation.y=k===2?Math.atan2(x-p.x,p.y-y):p.x+p.y
    pose.scale.setScalar(p.scale)
    if(k===2)pose.scale.x*=1.05+.17*Math.sin(p.y+p.x)
    pose.updateMatrix()
    const v=.12*Math.sin(p.x*.34+p.y)
    tint.setRGB(1+v,.96+v*.28,.86-v)
    if(k===2)tint.multiplyScalar(1.48+v*1.4)
    const m=meshes[k]
    m.setMatrixAt(count[k],pose.matrix)
    m.setColorAt(count[k]++,tint)
  }
  return count
}
const points=Array.from({length:24},(_,i)=>[Math.sin(i*.3)*466,Math.cos(i*.7)*370])
const expected=points.map(([x,y])=>{
  const counts=reference(x,y)
  return meshes.map((m,k)=>{
    const rows=new Map()
    for(let i=0;i<counts[k];i++){
      const a=m.instanceMatrix.array.slice(16*i,16*i+16)
      rows.set(a[13],[...a,...m.instanceColor.array.slice(3*i,3*i+3)])
    }
    return rows
  })
})
let upload=0
for(const [i,[x,y]] of points.entries()){
  place(x,y)
  for(const [k,m] of meshes.entries()){
    const rows=expected[i][k]
    assert.equal(m.count,rows.size)
    for(let j=0;j<m.count;j++){
      const a=m.instanceMatrix.array.slice(16*j,16*j+16)
      const data=[...a,...m.instanceColor.array.slice(3*j,3*j+3)]
      const row=rows.get(a[13])
      assert(data.every((v,h)=>Math.abs(row[h]-v)<.00001))
      rows.delete(a[13])
    }
    assert.equal(rows.size,0)
    upload+=m.count*76
  }
  const versions=meshes.map(m=>m.instanceColor.version)
  assert.equal(place(x,y),false)
  assert.deepEqual(meshes.map(m=>m.instanceColor.version),versions)
}
const full=points.length*76*(sites.length+352)
console.log('Walk trees: LOD, matrices, tints and stable shadow casters passed',{samples:points.length,full,upload})
if(process.argv.includes('--timing')){
  for(const fn of [reference,place]){
    const start=performance.now()
    for(const [x,y] of points)fn(x,y)
    console.log(fn.name,'ms per update',(performance.now()-start)/points.length)
  }
}
