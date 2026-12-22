import {Plane,Vector3} from 'three'
import {bridgeEnds} from './bridge-ground.js'

// A longitudinal viewing cut 3.25 m above the r1 roadway. The thin opaque
// girders above the panels share materials with rails lower in the mesh.
// Clip them in the map pass only, leaving all source triangles untouched.
const [a,b]=bridgeEnds
const east=b[0]-a[0],south=a[1]-b[1]
const slope=(12.7603132361-7.1767131449)/(east*east+south*south)
const axis=new Vector3(east*slope,-1,south*slope).normalize()
const clip=[new Plane().setFromNormalAndCoplanarPoint(axis,new Vector3(a[0],7.1767131449+3.25,-a[1]))]

export function cutaway(){
  const copies=new WeakMap(),restore=[]
  return {
    open(group,renderer){
      if(!group?.visible)return
      const prev=renderer.localClippingEnabled
      renderer.localClippingEnabled=true
      restore.push(()=>{renderer.localClippingEnabled=prev})
      group.traverseVisible(mesh=>{
        if(!mesh.isMesh||mesh.material.transparent)return
        const kind=mesh.userData.category
        if(kind==='canopy'&&/_(Arch|Stringer|Eave)_/.test(mesh.name)){
          mesh.visible=false
          restore.push(()=>{mesh.visible=true})
        }
        if(kind!=='Deck'&&kind!=='Approach')return
        const source=mesh.material
        if(!copies.has(source)){
          const copy=source.clone()
          copy.clippingPlanes=clip
          copy.clipShadows=true
          copies.set(source,copy)
        }
        mesh.material=copies.get(source)
        restore.push(()=>{mesh.material=source})
      })
    },
    close(){
      for(const undo of restore)undo()
      restore.length=0
    }
  }
}
