// Head-local geometry checks only; no renderer or edits to the shared actor.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import * as T from 'three'
import {hair,hairCount,citizenHair} from '../walk/outfits/hair.js'
import {face} from '../walk/outfits/face.js'

assert.equal(hairCount,9)
for(const bad of [-1,hairCount,1.5,NaN,'0'])assert.throws(()=>citizenHair(bad),RangeError)
const refs=[...'EFG'].map(style=>{
  const head=new T.Group()
  head.name='Head'
  const eyes=face(head,style).getObjectByName('Face_Eyes')
  const original=hair(head,style)
  return {eyes,original}
})
const hashes=new Set(),stats=[]
const ray=new T.Raycaster(),target=new T.Vector3()
const triangle=new T.Triangle()
for(let i=0;i<hairCount;i++){
  const one=citizenHair(i),second=citizenHair(i)
  assert(one.isGroup&&one!==second&&!one.parent)
  assert.equal(one.children.length,[2,7].includes(i)?2:1)
  const digest=createHash('sha256')
  let count=0
  const bounds=new T.Box3()
  for(const [j,m] of one.children.entries()){
    const twin=second.children[j],g=m.geometry
    assert(m.isMesh&&m.material.isMeshStandardMaterial)
    assert(m.material.vertexColors&&m.material.side===T.DoubleSide)
    assert.equal(/Cap|Hat/.test(m.name),j===1)
    assert.notEqual(m,twin)
    assert.equal(m.material,twin.material)
    assert.equal(g,twin.geometry)
    if(i<3){
      const player=refs[i].original.children[j]
      assert.equal(m.name,player.name)
      assert.equal(g,player.geometry)
      assert.equal(m.material,player.material)
    }
    assert.equal(g.index.count%3,0)
    count+=g.index.count/3
    const {position:p,color:c,normal:n}=g.attributes
    for(const attribute of [p,c,n]){
      assert.equal(attribute.itemSize,3)
      assert.equal(attribute.count,p.count)
      assert(attribute.array.every(Number.isFinite))
      digest.update(attribute.array)
    }
    assert(c.array.every(v=>v>=0&&v<=1))
    for(let k=0;k<p.count;k++){
      assert(Math.abs(target.fromBufferAttribute(n,k).length()-1)<.0001,m.name+' normal')
    }
    for(let k=0;k<g.index.count;k+=3){
      triangle.a.fromBufferAttribute(p,g.index.getX(k))
      triangle.b.fromBufferAttribute(p,g.index.getX(k+1))
      triangle.c.fromBufferAttribute(p,g.index.getX(k+2))
      assert(triangle.getArea()>1e-12,m.name+' collapsed triangle')
    }
    bounds.union(g.boundingBox)
  }
  const hash=digest.digest('hex')
  assert(!hashes.has(hash),'Repeated hairstyle')
  hashes.add(hash)
  assert(count<=(i<3?40000:22000))
  assert(bounds.min.x<-.14&&bounds.max.x>.14&&bounds.min.x>-.23&&bounds.max.x<.23)
  assert(bounds.max.y>=.29&&bounds.max.y<.37&&bounds.min.y>-.16)
  assert(bounds.min.z>-.30&&bounds.max.z<.29)
  if(i===4)assert(bounds.max.z>.24&&bounds.min.y<-.11,'Ponytail clearance')
  if(i===6)assert(bounds.max.y>.34,'High knot profile')
  if(i===7)assert(bounds.max.z<.21,'Beanie should have no baseball visor')
  // A citizen's hairstyle can be paired with any of the three faces. Probe
  // each eye centre and flanks against the actual front eye triangles.
  one.updateMatrixWorld()
  for(const {eyes} of refs){
    for(const x of [-.066,-.053,-.04,.04,.053,.066]){
      ray.set(new T.Vector3(x,.109,-1),new T.Vector3(0,0,1))
      const eye=ray.intersectObject(eyes,false)[0]
      assert(eye,'Missing eye reference')
      const strand=ray.intersectObject(one,true)[0]
      assert(!strand||strand.distance>eye.distance,one.name+' obscured eye')
    }
  }
  stats.push([one.name,count])
}
console.log('Citizen hair: shared buffers, unique shapes, unobstructed eyes, fit and normals',stats)
