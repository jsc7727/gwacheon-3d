// Check the six shipping meshes, including their shared rotating wheels.
// Metres, Y up, front at +Z. Width allows the traffic model's mirror envelope.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import * as T from 'three'
import {detailedVehicle} from '../overview-actors.js'

const names=[['Grandeur','IONIQ 5'],['K5','Sorento'],['3 Series','X3']]
const eps=1e-6
const glass=new T.Color(0x365369)
const lampColours=[null,new T.Color(0xe6f4ff),new T.Color(0xb93332)]
const close=(a,b)=>Math.abs(a-b)<=eps
const inRange=(n,min,max)=>Number.isFinite(n)&&n>=min-eps&&n<=max+eps
const signatures=new Set()
const stats=[]

function inspect(kind,brand){
  const id=names[brand][kind]
  const geo=detailedVehicle(kind,brand)
  assert(geo?.isBufferGeometry,id+' missing geometry')
  const {position:p,normal:n,color:c,lamp,wheel}=geo.attributes
  for(const [name,size] of Object.entries({position:3,normal:3,color:4,lamp:1,wheel:1})){
    const a=geo.getAttribute(name)
    assert(a&&a.itemSize===size&&a.count===p.count,id+' invalid '+name)
  }
  const count=geo.index?.count??p.count
  assert(count>0&&count%3===0,id+' triangles')
  const halfWidth=kind?.90:.881,halfLength=kind?2.30:2.27,height=kind?1.69:1.45
  const radius=kind?.35:.318
  const bounds=new T.Box3().setFromBufferAttribute(p)
  for(const side of [-1,1]){
    const end=side===1?bounds.max:bounds.min
    assert(inRange(side*end.x,halfWidth,halfWidth+.03),id+' outside mirror width')
    assert(inRange(side*end.z,halfLength-.05,halfLength),id+' outside length')
  }
  assert(close(bounds.min.y,0)&&inRange(bounds.max.y,height-.05,height),id+' ground or height')
  const tyre=Array.from({length:4},()=>({points:0,contact:0,top:0,inside:Infinity,outside:0}))
  const body=createHash('sha256')
  const point=new T.Vector3(),normal=new T.Vector3(),pigment=new T.Color()
  const coords=Buffer.alloc(12)
  let paint=0,glassCount=0
  for(let i=0;i<p.count;i++){
    point.fromBufferAttribute(p,i)
    const {x,y,z}=point
    assert(inRange(Math.abs(x),0,halfWidth+.03)&&inRange(y,0,height)&&inRange(Math.abs(z),0,halfLength),id+' vertex '+i)
    assert(close(normal.fromBufferAttribute(n,i).length(),1),id+' non-unit normal '+i)
    pigment.fromBufferAttribute(c,i)
    assert([pigment.r,pigment.g,pigment.b].every(v=>inRange(v,0,1)),id+' colour')
    const phase=wheel.getX(i),lit=lamp.getX(i),tint=c.getW(i)
    assert((phase===0||phase===1)&&(tint===0||tint===1)&&[0,1,2].includes(lit),id+' invalid flag')
    if(phase){
      // The entire sidewall lies in the axle cylinder. Its swept envelope
      // therefore clears the road for every possible angle of rotation.
      const axisZ=Math.sign(z)*1.38
      assert(!lit&&!tint&&inRange(Math.abs(x),halfWidth-.24,halfWidth),id+' misplaced wheel')
      assert(Math.hypot(y-radius,z-axisZ)<=radius+eps,id+' wheel below road when rotating')
      const bin=tyre[(x>0?2:0)+(z>0?1:0)]
      bin.points++
      if(close(y,0)&&close(z,axisZ))bin.contact++
      bin.top=Math.max(bin.top,y)
      bin.inside=Math.min(bin.inside,Math.abs(x))
      bin.outside=Math.max(bin.outside,Math.abs(x))
    }else{
      // Compare only the body: distinct wheel styles or paint are insufficient.
      coords.writeFloatLE(x,0);coords.writeFloatLE(y,4);coords.writeFloatLE(z,8)
      body.update(coords)
      assert(y>.08,id+' body touching ground')
      if(Math.abs(x)>halfWidth+eps)assert(y>.8&&z>0,id+' excess width outside mirrors')
      if(tint)paint++
      if(!tint&&close(pigment.r,glass.r)&&close(pigment.g,glass.g)&&close(pigment.b,glass.b))glassCount++
      if(lit){
        const target=lampColours[lit]
        assert(!tint&&close(target.r,pigment.r)&&close(target.g,pigment.g)&&close(target.b,pigment.b),id+' light pigment')
        assert((lit===1?z:-z)>1.2,id+' light reversed')
      }
    }
  }
  assert(paint&&glassCount,id+' missing body palette or windows')
  for(const {points,contact,top,inside,outside} of tyre){
    assert(points>0&&contact>=2&&close(top,2*radius),id+' missing wheel or ground contact')
    assert(outside-inside>.18&&outside>=halfWidth-.01,id+' incomplete tyre')
  }

  const tri=new T.Triangle(),direction=new T.Vector3()
  const visible=[0,0,0,0]
  let minArea=Infinity
  for(let i=0;i<count;i+=3){
    const ids=geo.index?[geo.index.getX(i),geo.index.getX(i+1),geo.index.getX(i+2)]:[i,i+1,i+2]
    const mode=wheel.getX(ids[0]),type=lamp.getX(ids[0])
    for(const j of ids){
      assert(Number.isInteger(j)&&j>=0&&j<p.count,id+' invalid index')
      assert(wheel.getX(j)===mode&&lamp.getX(j)===type,id+' mixed flags in one triangle')
    }
    tri.setFromAttributeAndIndices(p,...ids)
    const area=tri.getArea()
    assert(area>1e-10,id+' degenerate triangle '+i/3)
    minArea=Math.min(area,minArea)
    tri.getNormal(direction)
    for(const j of ids)assert(direction.dot(normal.fromBufferAttribute(n,j))>0,id+' inverted normal')
    const x=(tri.a.x+tri.b.x+tri.c.x)/3
    if(type&&Math.abs(x)>.15&&(type===1?direction.z:-direction.z)>.5){
      visible[(type-1)*2+(x>0?1:0)]+=area
    }
  }
  assert(visible.every(area=>area>.0001),id+' missing outward-facing head or tail lights')
  const hash=body.digest('hex')
  assert(!signatures.has(hash),id+' duplicated body profile')
  signatures.add(hash)
  stats.push({id,triangles:count/3,tyres:tyre.length,minArea})
  geo.dispose()
}

for(const brand of [0,1,2])for(const kind of [0,1])inspect(kind,brand)
assert.equal(signatures.size,6)
console.log('Detailed vehicle envelopes, wheel contacts, lighting, normals and distinct bodies passed',stats)
