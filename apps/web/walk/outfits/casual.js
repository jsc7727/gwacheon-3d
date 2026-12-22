// The three approved outfits share the original Walker pivots and gait.
import {outfit as denim} from './denim.js'
import {outfit as cardigan,holdStrap} from './cardigan.js'
import {outfit as rugby} from './rugby.js'
import {face} from './face.js'
import {dressPhysics} from './physics/motion.js'
import {headScale as approvedHeadScale} from '../../citizens/proportions.js'
import {hair} from './hair.js'
import {expression} from './expression.js'

const clothing={E:denim,F:cardigan,G:rugby}
export function fit(actor,style,headScale=approvedHeadScale){
  const {group,pose}=actor
  group.traverse(o=>{
    if(o.isMesh&&o.parent!==group)o.visible=false
  })
  clothing[style](group,true)
  face(group,style)
  const locks=hair(group,style)
  // Scale the visible head as a single unit about the neck seat. Keep
  // the original GLB joint transforms, controller and foot height intact.
  const head=group.getObjectByName('Head')
  for(const part of head.children){
    if(part!==locks&&!part.name.startsWith('Face_'))continue
    part.position.multiplyScalar(headScale)
    part.position.y-=.062*(1-headScale)
    part.scale.multiplyScalar(headScale)
  }
  group.traverse(o=>{
    if(!o.isMesh||!o.visible||o.parent===group)return
    o.castShadow=o.receiveShadow=true
  })
  if(style==='F')group.scale.setScalar(.947)
  const animate=expression(group,head,locks,style)
  actor.cloth=dressPhysics(group,style)
  const shoulders=['UpperL','UpperR'].map(n=>group.getObjectByName(n))
  actor.pose=(...args)=>{
    pose(...args)
    shoulders[0].rotation.z-=.058
    shoulders[1].rotation.z+=.058
    if(style==='F')holdStrap(group)
    animate(args[4]??0,args[5]??0,args[6]??0)
    actor.cloth.pose(args[5]??0)
  }
  return actor
}
