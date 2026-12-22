// Check the camera numerically, without a renderer or DOM.
import assert from 'node:assert/strict'
import * as T from 'three'
import {flightCamera} from './street-flight.js'

const up=new T.Vector3(0,1,0),out=new T.PerspectiveCamera()
const close=(a,b,e=1e-6)=>assert(Math.abs(a-b)<e,a+' vs '+b)
const data=c=>[...c.position.toArray(),...c.quaternion.toArray(),...c.projectionMatrix.elements,
  ...c.projectionMatrixInverse.elements,...c.matrixWorldInverse.elements]
let samples=0
function check(aspect,width,position,heading,tilt,distance){
  const foot=new T.Vector3(-437.45,position.y>2000?38.8:-11.2,392.41)
  const map=new T.OrthographicCamera(-1060,1060,1060/aspect,-1060/aspect,1,9000)
  const walk=new T.PerspectiveCamera(67,aspect,.095,1650)
  map.zoom=(map.right-map.left)/width
  map.position.copy(foot).add(position)
  map.lookAt(foot)
  map.updateProjectionMatrix()
  map.updateMatrixWorld()
  const ahead=new T.Vector3(Math.sin(heading),0,-Math.cos(heading))
  const high=distance?Math.max(.42,1.86-distance*Math.sin(tilt)):1.64
  walk.position.copy(foot).addScaledVector(ahead,-distance*Math.cos(tilt)).addScaledVector(up,high)
  walk.lookAt(foot.clone().addScaledVector(ahead,9).addScaledVector(up,(distance?1.52:1.64)+9*Math.tan(tilt)))
  walk.updateMatrixWorld()

  const before=[data(map),data(walk),foot.toArray()]
  const render=t=>flightCamera(map,walk,foot,t,out)
  for(const [t,reference] of [[0,map],[-1,map],[1,walk],[1.2,walk]]){
    assert.equal(render(t),out)
    data(reference).forEach((v,i)=>close(v,data(out)[i]))
  }
  // Test both ends of the blended matrix rather than just the exact endpoints.
  for(const [t,reference] of [[1e-7,map],[1-1e-7,walk]]){
    render(t)
    reference.projectionMatrix.elements.forEach((v,i)=>close(v,out.projectionMatrix.elements[i],1e-6))
    close(out.position.distanceTo(reference.position),0)
  }
  let previous
  const frames=[]
  const direction=walk.getWorldDirection(new T.Vector3())
  const reach=Math.max(1.4,distance*Math.cos(tilt)/Math.hypot(direction.x,direction.z))
  const last=walk.position.clone().addScaledVector(direction,reach)
  const probe=new T.Vector3()
  for(let i=0;i<=102;i++){
    const t=i/102
    render(t)
    const frame=data(out)
    frames.push(frame)
    assert(frame.every(Number.isFinite))
    assert(out.near>0&&out.far>920&&out.position.y>=foot.y+.41999)
    close(new T.Vector3(1,0,0).applyQuaternion(out.quaternion).y,0)
    if(previous)assert(previous.angleTo(out.quaternion)<.061)
    previous=out.quaternion.clone()
    if(out.position.y-foot.y<110){
      close(walk.position.x,out.position.x)
      close(walk.position.z,out.position.z)
    }
    const proj=out.projectionMatrix
    close(probe.set(0,0,-out.near).applyMatrix4(proj).z,-1)
    close(probe.set(0,0,-out.far).applyMatrix4(proj).z,1)
    const pivot=foot.clone().lerp(last,T.MathUtils.smoothstep(t,0,1))
    probe.copy(pivot).project(out)
    close(probe.x,0)
    close(probe.y,0)
    assert(probe.z>=-1&&probe.z<=1)
    close(probe.unproject(out).distanceTo(pivot),0)
    samples++
  }
  for(let i=102;i>=0;i--)assert.deepEqual(data(render(i/102)),frames[i])
  assert.deepEqual([data(map),data(walk),foot.toArray()],before)
}

for(const [aspect,width,offset] of [
  [16/9,52,[-485,1520,1900]],
  [9/19.5,40,[-195,2180,1120]],
  [1,65,[0,2400,.01]],
  [2,60,[0,238,2400]],
]){
  for(const [heading,tilt,distance] of [
    [0,.05,4.55],[.43,.05,1.13],[0,.05,0],[Math.PI-.025,.05,4.55],
    [.11,1.18,4.55],[.11,1.18,0],[-1.56,-.86,3.2],
  ])check(aspect,width,new T.Vector3(...offset),heading,tilt,distance)
}
console.log('Street camera:',samples,'forward and reverse samples; map framing, short clearance, first person, skyline depth and endpoints passed')
