// Replay all six through paths without a browser or GPU. The mesh/terrain
// companion check lives in packages/gis/galhyeon_traffic.py --check.
import assert from 'node:assert/strict'
import * as T from 'three'
import {bridgeRoutes,routes,pose,createMotion} from './overview-motion.js'
import source from './galhyeon-car-paths.json' with {type:'json'}

const near=(a,b,eps=1e-6)=>assert.ok(Math.abs(a-b)<eps,a+' vs '+b)
const elevated=bridgeRoutes(),ground=routes()
const total=routes=>routes.reduce((n,r)=>n+r.count,0)
const count=total(elevated)
assert.equal(elevated.length,6)
assert.ok(ground.every(r=>!r.path.viaduct&&r.layer!=='ViaductTraffic'))
assert.deepEqual(elevated.map(r=>r.path),source.paths)
const carIndices=ground.filter(r=>r.car).concat(elevated).map(r=>r.index)
assert.equal(new Set(carIndices).size,carIndices.length)
let samples=0
for(const direction of ['Seongnam','Anyang']){
  const group=elevated.filter(r=>r.path.direction===direction)
  assert.deepEqual(group.map(r=>r.path.lane).sort(),[1,2,3])
  const sign=direction==='Seongnam'?1:-1
  for(const r of group){
    const {path,distance,nodes,speed,span,gap,offset,margin}=r
    assert.ok(r.car&&path.viaduct&&path.estimate&&!path.bus&&!path.width&&!r.stop)
    assert.equal(r.layer,'ViaductTraffic')
    assert.equal(path.roadID,1591)
    assert.equal(path.crossfall,.02)
    assert.equal(margin,4)
    assert.ok(distance.at(-1)>1300&&speed>0&&gap>30)
    near(distance.at(-1),path.lengthM,.00051)
    near(gap*r.count,span)
    // Query slot zero after one full pass. The endpoints remain open,
    // including when a vehicle reappears at the opposite clip plane.
    const at=(d,night=false)=>pose(r,(d-margin+span-offset)/speed,0,{},undefined,night)
    const start=margin,end=span+margin
    assert.ok(at(start+1e-4).fade<1e-5&&at(end-1e-4).fade<1e-5)
    assert.ok((at(end-1).x-at(start+1).x)*sign>1000)
    for(let i=1;i<nodes.length;i++){
      const lo=distance[i-1],hi=distance[i],mid=(lo+hi)/2
      if(mid<=start||mid>=end)continue
      const a=nodes[i-1],b=nodes[i]
      const p=at(mid)
      near(p.x,(a[0]+b[0])/2)
      near(-p.z,(a[1]+b[1])/2)
      near(p.y-.014,(a[2]+b[2])/2)
      near(p.grade,(b[2]-a[2])/(hi-lo))
      assert.ok(Math.abs(p.grade)<.13&&Math.sin(p.yaw)*sign>0)
      assert.deepEqual(p,at(mid,true))
      if(hi<end-.0001){
        const l=at(hi-.0001),u=at(hi+.0001)
        assert.ok(Math.hypot(l.x-u.x,l.y-u.y,l.z-u.z)<.00021)
        near(l.grade,u.grade,.0001)
      }
      samples++
    }
  }
}

// A mock scheduler verifies pause, fresh static frames, and the order of
// opaque depth restoration, actor submission and transparent panel drawing.
const events=new EventTarget(),frames=new Map()
let serial=0
globalThis.document=events
globalThis.matchMedia=()=>({matches:false})
globalThis.requestAnimationFrame=f=>{frames.set(++serial,f);return serial}
globalThis.cancelAnimationFrame=id=>frames.delete(id)
function tick(stamp){
  assert.equal(frames.size,1)
  const [[key,run]]=frames
  frames.delete(key)
  run(stamp)
}
const camera=new T.OrthographicCamera(-1100,1100,1100,-1100,1,5000)
camera.position.set(0,1500,0)
camera.up.set(0,0,-1)
camera.lookAt(0,0,0)
camera.updateMatrixWorld()
const depth=new T.DepthTexture(1,1),night={value:0}
const steps=[]
let target=null,scene=null
const renderer={
  autoClear:true,
  setRenderTarget(value){target=value},
  render(obj,view){
    assert.equal(target,null)
    if(obj.isMesh){
      assert.equal(obj.material.uniforms.cityZ.value,depth)
      assert.equal(obj.material.depthFunc,T.AlwaysDepth)
      steps.push('depth')
    }else{
      assert.equal(view,camera)
      assert.equal(renderer.autoClear,false)
      scene=obj
      steps.push('actors')
    }
  }
}
const backdrop={render(){steps.push('city')}}
const panels={render(gl,view){
  assert.equal(view,camera)
  assert.ok(gl.autoClear&&target===null)
  steps.push('panels')
}}
const motion=createMotion(renderer,camera,depth,false,{night},panels)
const bridge=['Vehicles','Detail','ViaductTraffic']
const city=['Vehicles','Detail','Road','Width','People','Garden','Water','GardenGround']
const part=name=>scene.getObjectByName(name)
function present(layers,nCars,nPeople){
  scene=null
  steps.length=0
  motion.present(backdrop,new Set(layers),1280,800)
  assert.equal(target,null)
  if(nCars+nPeople){
    assert.deepEqual(steps,['city','depth','actors','panels'])
    assert.equal(part('Saloon').count+part('SUV').count+part('Bus').count,nCars)
    assert.equal(part('Pedestrians').count,nPeople)
    assert.equal(part('Contact').count,nCars+nPeople)
  }else assert.equal(scene,null)
}
function matrix(mesh,i){
  const m=new T.Matrix4()
  mesh.getMatrixAt(i,m)
  return m
}
const localX=new T.Vector3(1,0,0),localZ=new T.Vector3(0,0,1)
const nGroundCars=total(ground.filter(r=>r.car)),nPeople=total(ground.filter(r=>!r.car))
present(city,nGroundCars,nPeople)
present([...city,'ViaductTraffic'],nGroundCars+count,nPeople)
present([...city,'ViaductTraffic','ViaductOnly'],count,0)
assert.equal(part('Bus').count,0)
assert.equal(part('VehicleLight').count,0)
motion.play(false)
assert.equal(frames.size,0)
const still=part('Saloon').instanceMatrix.array.slice()
night.value=1
present(bridge,count,0)
assert.equal(frames.size,0)
assert.equal(part('VehicleLight').count,count)
assert.deepEqual(part('Saloon').instanceMatrix.array,still)
let idx=0
const submitted={Saloon:0,SUV:0}
for(const route of elevated){
  for(let j=0;j<route.count;j++,idx++){
    const expected=pose(route,0,j,{})
    const type=(route.index*17+j*7)%3===0?'SUV':'Saloon'
    const m=matrix(part(type),submitted[type]++)
    near(m.determinant(),1)
    const point=new T.Vector3().setFromMatrixPosition(m)
    assert.ok(point.distanceTo(new T.Vector3(expected.x,expected.y,expected.z))<.0001)
    const forward=localZ.clone().transformDirection(m)
    const left=localX.clone().transformDirection(m)
    near(forward.y/Math.hypot(forward.x,forward.z),expected.grade)
    near(left.y,Math.cos(Math.atan(expected.grade))*Math.sin(Math.atan(route.path.crossfall)))
    assert.ok(m.equals(matrix(part('VehicleLight'),idx)))
    near(part('VehicleLight').geometry.attributes.optics.getW(idx),0)
    const contact=matrix(part('Contact'),idx)
    near(localZ.clone().transformDirection(contact).y,forward.y)
    near(localX.clone().transformDirection(contact).y,left.y)
  }
}
assert.equal(idx,count)
motion.play(true)
steps.length=0
tick(1000);tick(1050)
assert.deepEqual(steps,['depth','actors','panels','depth','actors','panels'])
assert.ok(!part('Saloon').instanceMatrix.array.every((v,i)=>v===still[i]))
present([...city,'ViaductOnly'],0,0)
present(['Detail','ViaductTraffic'],0,0)
assert.deepEqual(steps,['city','depth','panels'])
assert.equal(frames.size,0)
present(bridge,count,0)
motion.release()
assert.equal(frames.size,0)
console.log('Viaduct: 6 directed lanes,',count,'vehicle slots,',samples,
  'segments. Checked tilt, bank, headlamps, pause/resume, isolated layers and panel depth order.')
