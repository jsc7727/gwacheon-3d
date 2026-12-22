import assert from 'node:assert/strict'
import * as T from 'three'
import {createActors} from './overview-actors.js'

const night={value:0}
const {group,car,person,finish}=createActors(4,2,night)
const part=name=>group.getObjectByName(name)
const matrix=(mesh,index=0)=>{
  const m=new T.Matrix4()
  mesh.getMatrixAt(index,m)
  return m
}
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-5,a+' vs '+b)
const opacity=(mesh,index=0)=>mesh.geometry.attributes.visibility.getX(index)
const center=(mesh,index=0)=>new T.Vector3().setFromMatrixPosition(matrix(mesh,index))
assert.equal(group.children.length,8)
for(const mesh of group.children){
  assert.ok(mesh.isInstancedMesh && !mesh.visible && !mesh.castShadow)
  if(mesh.material.isShaderMaterial)continue
  const shader={...T.ShaderLib.standard,uniforms:{}}
  mesh.material.onBeforeCompile(shader)
  assert.ok(shader.vertexShader.includes('coverage=visibility;'))
  assert.ok(shader.fragmentShader.includes('gl_FragCoord.xy'))
  if(mesh.geometry.attributes.lamp){
    assert.equal(shader.uniforms.actorNight,night)
    assert.ok(shader.fragmentShader.includes('actorNight*lightTint'))
  }
}

// Out-of-order updates still compact by live slot and type.
car(3,-12,3,40,0,0,7,0)
car(2,12,4,-8,-Math.PI/2,2,1)
car(0,30,2,41,0,0,0,.4)
car(1,-9,-4,14,Math.PI/2,1,1,1,.07)
finish(4,0)
const saloon=part('Saloon'),suv=part('SUV'),bus=part('Bus'),shadow=part('Contact')
assert.deepEqual([saloon.count,suv.count,bus.count,shadow.count],[2,1,1,4])
assert.deepEqual(center(saloon,1).toArray(),[-12,3,40])
assert.notDeepEqual(saloon.instanceColor.array.slice(0,3),saloon.instanceColor.array.slice(3,6))
near(opacity(saloon),.4)
near(opacity(shadow),.4)
near(opacity(saloon,1),0)
near(opacity(bus),1)
for(const [mesh,dx,dz] of [[saloon,0,1],[suv,1,0],[bus,-1,0]]){
  const forward=new T.Vector3(0,0,1).transformDirection(matrix(mesh))
  near(forward.x,dx)
  near(forward.z,dz)
  near(matrix(mesh).determinant(),1)
  const {boundingBox:box,attributes:{position,normal,color}}=mesh.geometry
  const size=box.getSize(new T.Vector3())
  near(box.min.y,0)
  assert.ok(size.x<=(mesh===bus?2.45:1.86))
  assert.ok(size.z<=(mesh===bus?10.5:4.6))
  assert.ok(size.y>1.4 && size.y<3.5)
  assert.equal(color.itemSize,4)
  const lamp=mesh.geometry.attributes.lamp
  const ids=new Set(lamp.array)
  assert.equal(ids.has(3),mesh===bus)
  assert.ok(ids.has(1)&&ids.has(2))
  for(let j=0;j<lamp.count;j++){
    if(lamp.getX(j)===1)assert.ok(position.getZ(j)>box.max.z-.06)
    if(lamp.getX(j)===2)assert.ok(position.getZ(j)<box.min.z+.06)
  }
  const wheels=new Set()
  for(let i=0;i<position.count;i++){
    near(new T.Vector3().fromBufferAttribute(normal,i).length(),1)
    if(position.getY(i)===0)wheels.add(Math.sign(position.getX(i))+','+Math.sign(position.getZ(i)))
  }
  assert.equal(wheels.size,4)
}
assert.ok(suv.geometry.boundingBox.max.y>saloon.geometry.boundingBox.max.y)
const ray=new T.Raycaster(new T.Vector3(30,40,41),new T.Vector3(0,-1,0))
assert.deepEqual(ray.intersectObject(group,true),[])

// Lamps are co-located with the actual lens centres. No extra draw by day.
const lamps=part('VehicleLight')
assert.ok(!lamps.visible&&lamps.count===0)
assert.equal(lamps.material.uniforms.actorNight,night)
assert.ok(lamps.material.depthTest&&!lamps.material.depthWrite&&lamps.material.forceSinglePass)
assert.equal(lamps.material.blending,T.AdditiveBlending)
assert.equal(lamps.geometry.index.count,30)
const dayMatrix=matrix(suv).clone()
night.value=.45
finish(4,0)
assert.equal(lamps.count,4)
assert.equal(opacity(lamps,3),0)
near(opacity(lamps,0),.4)
assert.ok(matrix(lamps,1).equals(dayMatrix))
near(lamps.geometry.attributes.optics.getW(1),.07)
for(const [i,mesh] of [saloon,suv,bus].entries()){
  const optics=lamps.geometry.attributes.optics
  near(optics.getY(i),mesh.geometry.boundingBox.max.z)
  const {position,lamp}=mesh.geometry.attributes
  const centre=new T.Box3()
  for(let j=0;j<lamp.count;j++)if(lamp.getX(j)===1&&position.getX(j)>0){
    centre.expandByPoint(new T.Vector3().fromBufferAttribute(position,j))
  }
  const lens=centre.getCenter(new T.Vector3())
  near(lens.x,optics.getX(i)*.64)
  near(lens.y,optics.getZ(i))
}
night.value=0
finish(4,0)
assert.ok(!lamps.visible&&matrix(suv).equals(dayMatrix))

// At 0.63 m per step, the support shoe is planted in world coordinates.
// Each knee and elbow joins two rigid lengths throughout a complete stride.
const feet=part('Shoes'),limbs=part('Limbs'),body=part('Pedestrians')
// Far citizens are one rigid mesh. Verify the head landmarks obey the
// same 75% proportions and 15.5 mm pivot drop as their detailed partners.
const profile=body.geometry.attributes.position
function landmark(x,y,z){
  for(let i=0;i<profile.count;i++){
    if(Math.hypot(profile.getX(i)-x,profile.getY(i)-y,profile.getZ(i)-z)<1e-6)return
  }
  assert.fail('Missing pedestrian landmark '+[x,y,z].join(', '))
}
for(const [x,y,z] of [
  [0,.505,.127], // chin
  [0,.745,.104], // hair
  [.032,.614,.145],[-.032,.614,.145], // both eyes
  [.085,.584,.058],[-.085,.584,.058], // both ears
  [0,.586,.167],[0,.550,.147] // nose and lip
])landmark(.75*x,.567+.75*(y-.567)-.0155,.04+.75*(z-.04))
landmark(0,.461,.12) // unchanged shoulder line
near(body.geometry.boundingBox.max.y,.685)
const endpoint=(index,t)=>new T.Vector3(0,t,0).applyMatrix4(matrix(limbs,index))
for(let i=0;i<120;i++){
  const phase=Math.PI*i/60
  person(0,0,0,.63*i/60,0,phase,1,.65)
  person(1,11,7,-43,Math.PI/2,-phase,5)
  finish(0,2)
  const support=i<60?0:1
  const planted=center(feet,support)
  near(planted.y,.047)
  near(planted.z,.315+.63*support+.048)
  assert.ok(center(feet,1-support).y>=planted.y-1e-6)
  if(i%60===30)assert.ok(center(feet,1-support).y>planted.y+.1)
  for(const k of [0,5,10,15]){
    for(const j of [k,k+2,k+3])near(endpoint(j,.5).distanceTo(endpoint(j+1,-.5)),0)
    for(const j of [k,k+1])near(endpoint(j,.5).distanceTo(endpoint(j,-.5)),.447)
  }
  for(const m of [body,limbs,feet]){
    near(opacity(m),.65)
    assert.ok(m.instanceMatrix.array.every(Number.isFinite))
  }
}
assert.deepEqual(group.children.map(m=>m.count),[0,0,0,2,20,4,2,0])
assert.equal(bus.visible,false)
near(center(shadow,1).y,7.023)
finish(0,0)
assert.ok(group.children.every(m=>!m.count&&!m.visible))
assert.throws(()=>finish(5,0),RangeError)
console.log('Overview traffic: three vehicle envelopes, yaw, 120 gait poses, contacts, picking, fades and day/night lamps passed')

// Rounded profiles are shared by the same three pedestrian draw batches.
const triangles=m=>m.geometry.index.count/3
const perPerson=triangles(body)+10*triangles(limbs)+2*triangles(feet)
assert.ok(perPerson<=1200)
for(const mesh of [body,limbs,feet]){
  const {normal}=mesh.geometry.attributes
  for(let i=0;i<normal.count;i++)near(new T.Vector3().fromBufferAttribute(normal,i).length(),1)
  assert.ok(mesh.material.roughness>=.75)
}
const toe=new T.Vector3()
for(let frame=0;frame<120;frame++){
  person(0,12,0,15,.5,frame*Math.PI/60,1)
  finish(0,1)
  for(let i=0;i<2;i++){
    const m=matrix(feet,i),positions=feet.geometry.attributes.position
    for(let j=0;j<positions.count;j++)assert.ok(toe.fromBufferAttribute(positions,j).applyMatrix4(m).y>=-1e-6)
  }
}
finish(0,0)
console.log('Pedestrian profiles, cloth, planted soles and swing clearance passed',{perPerson})
