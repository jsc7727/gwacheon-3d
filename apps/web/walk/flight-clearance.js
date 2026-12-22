import {MathUtils,Ray,Vector3} from 'three'

const rise=155
const up=new Vector3(0,1,0)
const margins=[[0,0],[-.20,0],[.20,0],[0,-.20],[0,.20]]

// A flight has a static pedestrian endpoint. Find an open vertical shaft,
// then move along a short, checked corridor below the overhang. Cache the
// solution so reversing the transition retraces it exactly.
export function clearancePath(cast){
  const last=new Vector3(Infinity,0,0),lastFoot=new Vector3()
  const entry=new Vector3(),trial=new Vector3(),next=new Vector3()
  const eye=new Vector3(),shoulder=new Vector3(),side=new Vector3(),dir=new Vector3()
  const ray=new Ray(),tip=new Vector3()
  let under=0
  function column(p,margin){
    let height=rise
    for(let i=0;i<(margin?margins.length:1);i++){
      const [x,z]=margins[i]
      ray.origin.set(p.x+x,p.y,p.z+z)
      ray.direction.copy(up)
      tip.copy(ray.origin).addScaledVector(up,rise)
      height=cast(ray,tip,height)
      if(height<.32)return 0
    }
    return height
  }
  function clear(a,b){
    ray.origin.copy(a)
    ray.direction.subVectors(b,a)
    const length=ray.direction.length()
    if(length<1e-5)return true
    ray.direction.multiplyScalar(1/length)
    return cast(ray,b,length)>=length
  }
  function route(){
    if(column(trial,true)<rise)return false
    // Limit the height at which the lens may slide beneath the soffit.
    // A horizontal sweep at the bottom and the top of the corridor keeps
    // even very narrow pillars between height samples from being skipped.
    const n=Math.max(1,Math.ceil(eye.distanceTo(trial)/.30))
    let space=10
    for(let i=0;i<n;i++){
      next.lerpVectors(eye,trial,i/n)
      space=Math.min(space,column(next,false)-.27)
      if(space<.08)return false
    }
    if(!clear(eye,trial))return false
    next.copy(trial).addScaledVector(up,space)
    tip.copy(eye).addScaledVector(up,space)
    if(!clear(next,tip))return false
    entry.copy(trial)
    under=space
    return true
  }
  function plan(walk,foot){
    last.copy(walk.position)
    lastFoot.copy(foot)
    eye.copy(last)
    entry.copy(eye)
    under=0
    if(column(eye,true)>=rise)return
    shoulder.set(foot.x,eye.y,foot.z)
    const count=Math.ceil(shoulder.distanceTo(eye)/.36)
    for(let i=1;i<=count;i++){
      trial.lerpVectors(eye,shoulder,i/count)
      if(route())return
    }
    // A canopy may cover both the shoulder and the camera. Try lateral
    // clearances before the more distant edge of a bridge deck.
    side.set(1,0,0).applyQuaternion(walk.quaternion)
    dir.crossVectors(up,side)
    for(const r of [.45,.9,1.55,2.4,3.5,5,7.5,10,14,18,23,29]){
      for(const theta of [0,Math.PI,Math.PI/2,-Math.PI/2,.785,-.785,2.356,-2.356]){
        trial.copy(eye).addScaledVector(side,r*Math.cos(theta)).addScaledVector(dir,r*Math.sin(theta))
        if(route())return
      }
    }
  }
  return function guide(walk,foot,position,lift,retreat){
    if(last.distanceToSquared(walk.position)>.0004||lastFoot.distanceToSquared(foot)>.0004)plan(walk,foot)
    if(!under)return
    const weight=(1-retreat)*MathUtils.smoothstep(lift,0,under)
    position.x+=(entry.x-eye.x)*weight
    position.z+=(entry.z-eye.z)*weight
  }
}
