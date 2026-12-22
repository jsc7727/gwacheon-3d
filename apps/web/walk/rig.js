import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import model from '@gc/assets/Walker.glb?url'
import {loadMesh} from '../mesh-loader.js'

let pending
// One cached rest pose for the player and passersby. A failed request can be
// retried without ever changing a rig currently being rendered.
export function loadRig(){
  if(!pending)pending=loadMesh(new GLTFLoader(),model).then(({scene})=>{
    const forms=[]
    scene.traverse(o=>{if(o.isMesh&&o.name.endsWith('Form'))forms.push(o)})
    for(const form of forms)form.removeFromParent()
    return scene
  }).catch(err=>{pending=null;throw err})
  return pending
}
